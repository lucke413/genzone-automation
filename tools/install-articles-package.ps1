# GENZONE - Safe local installation of article audio/video/image/source features.
$ErrorActionPreference = "Stop"
$package = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$desktop = [Environment]::GetFolderPath("Desktop")
$default = Join-Path $desktop "SITO NUOVO NON TOCCARE\genzone-automation-main"

Write-Host ""
Write-Host "GENZONE - MULTIMEDIA + ARTICOLI CORRELATI + TEST LOCALWP" -ForegroundColor Cyan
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
        "scripts\article_recommendations.py",
        "scripts\localwp_demo.py",
        "scripts\localwp_publish.py",
        "scripts\localwp_polish_drafts.py",
        "scripts\source_mentions.py",
        "tools\localwp-polish.ps1",
        "tools\localwp-demo.ps1",
        "AGGIORNA-GRAFICA-BOZZE.cmd",
        "TEST-MULTIMEDIA-LOCALWP.cmd"
    )
    $assetDir = Join-Path $package "demo_assets"
    $assetNames = @(
        "genzone-demo-cover.png", "genzone-demo-photo1.png", "genzone-demo-photo2.png",
        "genzone-demo-video.mp4", "genzone-demo-reel.mp4", "genzone-demo-audio.wav"
    )
    foreach ($asset in $assetNames) {
        if (-not (Test-Path (Join-Path $assetDir $asset) -PathType Leaf)) {
            throw ("Pacchetto demo incompleto: " + $asset + ". Nessuna modifica.")
        }
    }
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
    $localDemo = Join-Path $target "demo_assets"
    if (-not (Test-Path $localDemo)) {
        New-Item -ItemType Directory -Path $localDemo -Force | Out-Null
    }
    foreach ($asset in $assetNames) {
        $src = Join-Path $assetDir $asset
        $dst = Join-Path $localDemo $asset
        if (Test-Path $dst -PathType Leaf) {
            Copy-Item -LiteralPath $dst -Destination ($dst + ".backup-media-" + $stamp) -ErrorAction Stop
        }
        Copy-Item -LiteralPath $src -Destination $dst -Force -ErrorAction Stop
    }
    Write-Host "Asset dimostrativi originali installati localmente." -ForegroundColor Green
    Write-Host ""
    Write-Host "INSTALLAZIONE RIUSCITA. Nessuna bozza WordPress modificata." -ForegroundColor Green
    Write-Host "Potrai rivedere le 7 bozze senza pubblicare nulla."
    Write-Host "Per PROVARE davvero foto, video, reel e audio apri TEST-MULTIMEDIA-LOCALWP.cmd."
    $choice = Read-Host "Vuoi applicare ora i riferimenti alle fonti e aggiornare le bozze? [s/N]"
    if ($choice -in @("s", "S", "si", "Si", "SI")) {
        Write-Host "LocalWP e il sito genzone-test.local devono essere avviati."
        & (Join-Path $target "AGGIORNA-GRAFICA-BOZZE.cmd")
    } else {
        Write-Host ("Per aggiornare piu tardi apri: " + (Join-Path $target "AGGIORNA-GRAFICA-BOZZE.cmd"))
    }
    Write-Host ("Test multimediale: " + (Join-Path $target "TEST-MULTIMEDIA-LOCALWP.cmd"))
} catch {
    Write-Host ("ERRORE: " + $_.Exception.Message) -ForegroundColor Red
    Write-Host "I backup .backup-media non sono stati eliminati."
}
