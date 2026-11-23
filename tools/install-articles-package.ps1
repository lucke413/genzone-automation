# GENZONE - Safe local installation of article audio/video/image/source features.
$ErrorActionPreference = "Stop"
$package = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$desktop = [Environment]::GetFolderPath("Desktop")
$default = Join-Path $desktop "SITO NUOVO NON TOCCARE\genzone-automation-main"

Write-Host ""
Write-Host "GENZONE - INSTALLA MULTIMEDIA ARTICOLI (SOLO LOCALWP)" -ForegroundColor Cyan
Write-Host ("Cartella progetto: " + $default)
$target = Read-Host "Percorso progetto [Invio = quello sopra]"
if ([string]::IsNullOrWhiteSpace($target)) { $target = $default }
$target = $target.Trim('"')

try {
    if (-not (Test-Path (Join-Path $target "config\editions.json") -PathType Leaf) -or
        -not (Test-Path (Join-Path $target "scripts\localwp_publish.py") -PathType Leaf)) {
        throw "Cartella non valida: nessun file modificato."
    }
    $files = @(
        "scripts\daily_issue.py",
        "scripts\article_media.py",
        "scripts\localwp_publish.py",
        "scripts\localwp_polish_drafts.py",
        "scripts\source_mentions.py",
        "tools\localwp-polish.ps1",
        "AGGIORNA-GRAFICA-BOZZE.cmd"
    )
    foreach ($rel in $files) {
        if (-not (Test-Path (Join-Path (Join-Path $package "files") $rel) -PathType Leaf)) {
            throw ("Pacchetto incompleto: " + $rel + ". Nessuna modifica.")
        }
    }
    $stamp = Get-Date -Format "yyyyMMdd-HHmmss-ffffff"
    foreach ($rel in $files) {
        $src = Join-Path (Join-Path $package "files") $rel
        $dst = Join-Path $target $rel
        $parent = Split-Path $dst -Parent
        if (-not (Test-Path $parent)) {
            New-Item -ItemType Directory -Path $parent -Force | Out-Null
        }
        if (Test-Path $dst -PathType Leaf) {
            $bak = $dst + ".backup-media-" + $stamp
            Copy-Item -LiteralPath $dst -Destination $bak -ErrorAction Stop
            Write-Host ("Backup: " + $bak)
        }
        Copy-Item -LiteralPath $src -Destination $dst -Force -ErrorAction Stop
        Write-Host ("Aggiornato: " + $rel) -ForegroundColor Green
    }
    Write-Host ""
    Write-Host "INSTALLAZIONE RIUSCITA. Nessuna bozza WordPress modificata." -ForegroundColor Green
    Write-Host "Potrai rivedere le 7 bozze senza pubblicare nulla."
    Write-Host "Interviste/audio/foto/video appariranno SOLO se esistono media autorizzati nel Media Library."
    $choice = Read-Host "Vuoi applicare ora i riferimenti alle fonti e aggiornare le bozze? [s/N]"
    if ($choice -in @("s", "S", "si", "Si", "SI")) {
        Write-Host "LocalWP e il sito genzone-test.local devono essere avviati."
        & (Join-Path $target "AGGIORNA-GRAFICA-BOZZE.cmd")
    } else {
        Write-Host ("Per aggiornare piu tardi apri: " + (Join-Path $target "AGGIORNA-GRAFICA-BOZZE.cmd"))
    }
} catch {
    Write-Host ("ERRORE: " + $_.Exception.Message) -ForegroundColor Red
    Write-Host "I backup .backup-media non sono stati eliminati."
}
