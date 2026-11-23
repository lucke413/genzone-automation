# Install only the supported GENZONE LocalWP styling patch. Local files are backed up.
$ErrorActionPreference = "Stop"
$package = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$desktop = [Environment]::GetFolderPath("Desktop")
$default = Join-Path $desktop "SITO NUOVO NON TOCCARE\genzone-automation-main"
Write-Host ""
Write-Host "GENZONE - INSTALLAZIONE STILE BOZZE, SOLO LOCALWP" -ForegroundColor Cyan
Write-Host ("Cartella progetto proposta: " + $default)
$target = Read-Host "Percorso progetto [INVIO = quello sopra]"
if ([string]::IsNullOrWhiteSpace($target)) { $target = $default }
$target = $target.Trim('"')

try {
    if (-not (Test-Path (Join-Path $target "config\editions.json") -PathType Leaf) -or
        -not (Test-Path (Join-Path $target "scripts\localwp_publish.py") -PathType Leaf)) {
        throw "La cartella non sembra il progetto GENZONE: nessun file modificato."
    }
    $files = @(
        "scripts\localwp_publish.py",
        "scripts\localwp_polish_drafts.py",
        "tools\localwp-polish.ps1",
        "AGGIORNA-GRAFICA-BOZZE.cmd"
    )
    foreach ($rel in $files) {
        $src = Join-Path (Join-Path $package "files") $rel
        if (-not (Test-Path $src -PathType Leaf)) {
            throw ("Pacchetto incompleto: manca " + $rel + ". Nessun file modificato.")
        }
    }
    $stamp = Get-Date -Format "yyyyMMdd-HHmmss-ffffff"
    foreach ($rel in $files) {
        $src = Join-Path (Join-Path $package "files") $rel
        $dst = Join-Path $target $rel
        $parent = Split-Path $dst -Parent
        if (-not (Test-Path $parent)) { New-Item -ItemType Directory -Path $parent | Out-Null }
        if (Test-Path $dst -PathType Leaf) {
            $backup = $dst + ".backup-stile-" + $stamp
            Copy-Item -LiteralPath $dst -Destination $backup -ErrorAction Stop
            Write-Host ("Backup creato: " + $backup)
        }
        Copy-Item -LiteralPath $src -Destination $dst -Force -ErrorAction Stop
        Write-Host ("Aggiornato: " + $rel) -ForegroundColor Green
    }
    Write-Host ""
    Write-Host "Installazione completata. Nessuna bozza WordPress modificata durante l'installazione." -ForegroundColor Green
    $choice = Read-Host "Vuoi aggiornare le bozze esistenti adesso? [s/N]"
    if ($choice -in @("s", "S", "si", "Si", "SI")) {
        Write-Host "Ricorda: LocalWP deve essere acceso."
        & (Join-Path $target "AGGIORNA-GRAFICA-BOZZE.cmd")
    } else {
        Write-Host ("Potrai farlo in seguito da: " + (Join-Path $target "AGGIORNA-GRAFICA-BOZZE.cmd"))
    }
} catch {
    Write-Host ("ERRORE: " + $_.Exception.Message) -ForegroundColor Red
    Write-Host "La copia locale originale rimane disponibile nei backup creati."
}
