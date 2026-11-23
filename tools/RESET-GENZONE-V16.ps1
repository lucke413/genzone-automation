# GENZONE V16 - cancellazione totale editoriale SOLO su LocalWP, con backup obbligatorio.
# Eseguire dalla "Open Site Shell" di LocalWP con wp-cli disponibile.
param(
  [string]$WpPath = "$env:USERPROFILE\Local Sites\genzone-test\app\public",
  [switch]$Execute,
  [string]$Confirmation = ""
)
$ErrorActionPreference = 'Stop'
function Fail([string]$message) { throw "GENZONE RESET BLOCCATO: $message" }
# PowerShell is case-insensitive: a function named WP shadows the wp executable.
# Resolve an external application explicitly before any query or deletion.
function Invoke-GzWpCli([string[]]$CliArguments) {
    if (-not $script:WpCliExecutable) { Fail "WP-CLI executable non individuato." }
    $output = & $script:WpCliExecutable "--path=$WpPath" @CliArguments 2>&1
    if ($LASTEXITCODE -ne 0) {
        Fail ("WP-CLI " + ($CliArguments -join ' ') + ": " + ($output -join ' '))
    }
    return @($output)
}
try {
  $WpPath=[IO.Path]::GetFullPath($WpPath)
  if ($WpPath -notmatch '(?i)[\\/]genzone-test[\\/]app[\\/]public$') { Fail "Percorso non appartenente a genzone-test di LocalWP" }
  if (-not (Test-Path (Join-Path $WpPath "wp-config.php") -PathType Leaf)) { Fail "wp-config.php assente" }
  $wpCommand = Get-Command -Name 'wp', 'wp.cmd', 'wp.bat', 'wp.exe' -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
  if (-not $wpCommand -or -not $wpCommand.Source) {
    Fail "Eseguibile WP-CLI non trovato. Aprire 'Open Site Shell' di LocalWP."
  }
  $script:WpCliExecutable = $wpCommand.Source
  Write-Host ("WP-CLI esterno: " + $script:WpCliExecutable)
  $url=((Invoke-GzWpCli -CliArguments @('option','get','siteurl')) -join '').TrimEnd('/')
  if ($url -notin @('http://genzone-test.local','https://genzone-test.local')) { Fail "Sito inaspettato: $url" }
  $type=((Invoke-GzWpCli -CliArguments @('option','get','blogname')) -join '').Trim()
  $postIDs=@((Invoke-GzWpCli -CliArguments @('post','list','--post_type=post','--post_status=publish,future,draft,pending,private,trash,auto-draft,inherit','--format=ids')) -join ' ' -split '\s+' | Where-Object {$_ -match '^\d+$'} | Sort-Object -Unique)
  $mediaIDs=@((Invoke-GzWpCli -CliArguments @('post','list','--post_type=attachment','--post_status=inherit,private,trash,publish,future,draft,pending','--format=ids')) -join ' ' -split '\s+' | Where-Object {$_ -match '^\d+$'} | Sort-Object -Unique)
  Write-Host "Sito confermato: $url ($type)" -ForegroundColor Cyan
  Write-Host ("Articoli da eliminare definitivamente: " + $postIDs.Count)
  Write-Host ("Allegati Libreria Media da eliminare definitivamente: " + $mediaIDs.Count)
  Write-Host "Pagine, menu, tema, plugin, opzioni e voti NON sono selezionati."
  Write-Warning "Anche loghi o favicon archiviati nella Libreria Media potrebbero sparire."
  if (-not $Execute) {
    Write-Host "ANTEPRIMA: nessun dato eliminato. Per procedere usare -Execute e -Confirmation 'CANCELLA TUTTO GENZONE'." -ForegroundColor Yellow
    exit 0
  }
  if ($Confirmation -cne 'CANCELLA TUTTO GENZONE') { Fail "Frase di conferma errata" }
  $stamp=Get-Date -Format 'yyyyMMdd-HHmmss'
  $documents=[Environment]::GetFolderPath('MyDocuments')
  if (-not $documents -or -not (Test-Path $documents -PathType Container)) {
    Fail "Cartella Documenti Windows non disponibile. Nessuna cancellazione."
  }
  $backupBase=Join-Path $documents ("genzone-backup-PRIMA-RESET-"+$stamp)
  New-Item -Path $backupBase -ItemType Directory -Force | Out-Null
  $dbBackup=Join-Path $backupBase 'database-completo.sql'
  Write-Host "Salvo il DATABASE COMPLETO fuori dalla Libreria Media..."
  Invoke-GzWpCli -CliArguments @('db','export',$dbBackup) | Out-Null
  if (-not (Test-Path $dbBackup -PathType Leaf) -or (Get-Item $dbBackup).Length -lt 1024) {
     Fail "Backup database mancante o sospetto. Nessuna cancellazione."
  }
  $uploads=Join-Path $WpPath 'wp-content\uploads'
  $uploadZip=Join-Path $backupBase 'uploads-originali.zip'
  if (-not (Test-Path $uploads -PathType Container)) { Fail "Cartella uploads non trovata. Nessuna cancellazione." }
  Add-Type -AssemblyName System.IO.Compression.FileSystem
  [System.IO.Compression.ZipFile]::CreateFromDirectory($uploads,$uploadZip,[System.IO.Compression.CompressionLevel]::Optimal,$true)
  $zip=[System.IO.Compression.ZipFile]::OpenRead($uploadZip)
  try { $count=$zip.Entries.Count; if ($count -lt 1 -and $mediaIDs.Count -gt 0) { Fail "ZIP allegati vuoto" } }
  finally { $zip.Dispose() }
  $manifest=[ordered]@{
    site=$url; created=$stamp; posts=$postIDs; attachments=$mediaIDs;
    database_backup=$dbBackup; uploads_backup=$uploadZip;
    expected_removal='Articoli e tutti gli allegati WordPress';
    retained='Pagine, tema, plugin, categorie, voti e opzioni WordPress'
  }
  $manifest | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $backupBase 'manifest-reset.json') -Encoding UTF8
  $dbHash=(Get-FileHash $dbBackup -Algorithm SHA256).Hash
  $zipHash=(Get-FileHash $uploadZip -Algorithm SHA256).Hash
  @("database-completo.sql $dbHash","uploads-originali.zip $zipHash") |
     Set-Content -LiteralPath (Join-Path $backupBase 'hash-sha256.txt') -Encoding UTF8
  Write-Host "BACKUP VERIFICATI: $backupBase" -ForegroundColor Green
  Write-Host "Elimino i soli post_type=post e post_type=attachment selezionati..."
  foreach ($id in $postIDs) { Invoke-GzWpCli -CliArguments @('post','delete',$id,'--force') | Out-Null }
  foreach ($id in $mediaIDs) { Invoke-GzWpCli -CliArguments @('post','delete',$id,'--force') | Out-Null }
  $remainingPosts=@((Invoke-GzWpCli -CliArguments @('post','list','--post_type=post','--post_status=publish,future,draft,pending,private,trash,auto-draft,inherit','--format=ids')) -join ' ' -split '\s+' | Where-Object {$_ -match '^\d+$'})
  $remainingMedia=@((Invoke-GzWpCli -CliArguments @('post','list','--post_type=attachment','--post_status=inherit,private,trash,publish,future,draft,pending','--format=ids')) -join ' ' -split '\s+' | Where-Object {$_ -match '^\d+$'})
  if ($remainingPosts.Count -gt 0 -or $remainingMedia.Count -gt 0) {
      Fail ("Rimangono " + $remainingPosts.Count + " articoli e " + $remainingMedia.Count + " allegati. Backup disponibile: " + $backupBase)
  }
  Write-Host "PULIZIA COMPLETATA. 0 articoli e 0 allegati WordPress." -ForegroundColor Green
  Write-Host "BACKUP DI RIPRISTINO: $backupBase"
  Write-Host "Attenzione: file non registrati nella Libreria Media possono ancora esistere in uploads."
} catch {
  Write-Host $_ -ForegroundColor Red
  Write-Host "Se la cancellazione era iniziata, NON ripetere senza controllare il backup e lo stato WordPress."
  exit 1
}
