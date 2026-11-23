# GENZONE v9 — safe LocalWP-only installation, with backups.
$ErrorActionPreference = "Stop"
$package = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$default = Join-Path ([Environment]::GetFolderPath("Desktop")) "SITO NUOVO NON TOCCARE\genzone-automation-main"
Write-Host ""
Write-Host "GENZONE V9 - ARTICOLI, SOTTOCATEGORIE, SONDAGGI, INSTAGRAM E TIKTOK" -ForegroundColor Cyan
Write-Host "Installa nel progetto e nel SOLO WordPress LocalWP, senza toccare il sito online."
$target = Read-Host ("Cartella progetto [Invio = " + $default + "]")
if ([string]::IsNullOrWhiteSpace($target)) { $target = $default }
$target = $target.Trim('"')
try {
    if (-not (Test-Path (Join-Path $target "config\editions.json") -PathType Leaf) -or
        -not (Test-Path (Join-Path $target "scripts\localwp_demo.py") -PathType Leaf) -or
        -not (Test-Path (Join-Path $target "scripts\localwp_publish.py") -PathType Leaf)) {
        throw "Non ho trovato il progetto GENZONE LocalWP. Nessun file modificato."
    }
    $files = @(
       "scripts\localwp_v9_apply.py",
       "scripts\localwp_live_showcase.py",
       "scripts\article_media.py",
       "scripts\localwp_publish.py",
       "content\drafts\samurai-jay-isobel-amici-coppia-maria-2026.json",
       "content\drafts\the-body-top10-netflix-novembre-2026.json",
       "content\drafts\playlist-concerto-preparazione.json",
       "content\localwp_showcase_additions\tiktok-family-pairing-novembre-2026.json",
       "content\localwp_showcase_additions\game-awards-2026-candidature-voto.json",
       "content\localwp_showcase_additions\beauty-pinterest-tendenze-inverno-2026.json",
       "config\localwp_real_media_2026-11-23.json",
       "config\media_policy.json",
       "tools\localwp-v9.ps1",
       "ATTIVA-GENZONE-V9-LOCALWP.cmd"
    )
    foreach ($rel in $files) {
        if (-not (Test-Path (Join-Path (Join-Path $package "files") $rel) -PathType Leaf)) {
            throw ("Pacchetto v9 incompleto: " + $rel + ". Nessun file modificato.")
        }
    }
    $siteDefault = Join-Path $env:USERPROFILE "Local Sites\genzone-test\app\public"
    $site = Read-Host ("Cartella WordPress LocalWP [Invio = " + $siteDefault + "]")
    if ([string]::IsNullOrWhiteSpace($site)) { $site = $siteDefault }
    $site = $site.Trim('"')
    $siteFull = [IO.Path]::GetFullPath($site)
    if ($siteFull -notmatch '(?i)genzone-test' -or
        -not (Test-Path (Join-Path $siteFull "wp-includes\version.php") -PathType Leaf) -or
        -not (Test-Path (Join-Path $siteFull "wp-content") -PathType Container)) {
        throw "Cartella non riconosciuta come WordPress genzone-test LocalWP. Nessuna modifica."
    }
    $pluginSrc = Join-Path $package "wordpress\mu-plugins\genzone-local-interactions.php"
    if (-not (Test-Path $pluginSrc -PathType Leaf)) {
        throw "Plugin sondaggi non trovato nel pacchetto. Nessuna modifica."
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
            $backup = $dst + ".backup-v9-" + $stamp
            Copy-Item -LiteralPath $dst -Destination $backup -ErrorAction Stop
            Write-Host ("Backup: " + $backup)
        }
        Copy-Item -LiteralPath $src -Destination $dst -Force -ErrorAction Stop
        Write-Host ("Aggiornato: " + $rel) -ForegroundColor Green
    }
    $mu = Join-Path $siteFull "wp-content\mu-plugins"
    if (-not (Test-Path $mu)) {
        New-Item -ItemType Directory -Path $mu -Force | Out-Null
    }
    $pluginDest = Join-Path $mu "genzone-local-interactions.php"
    if (Test-Path $pluginDest -PathType Leaf) {
        Copy-Item $pluginDest ($pluginDest + ".backup-v9-" + $stamp) -ErrorAction Stop
    }
    Copy-Item -LiteralPath $pluginSrc -Destination $pluginDest -Force -ErrorAction Stop
    Write-Host "Widget Instagram/TikTok e sondaggi installati come MU-plugin di test LocalWP." -ForegroundColor Green
    Write-Host ""
    Write-Host "INSTALLAZIONE COMPLETATA. Non sono stati modificati articoli WordPress." -ForegroundColor Green
    Write-Host "Ora puoi aggiornare 7 articoli e creare 3 nuove notizie; tutto SOLO in LocalWP."
    $reply = Read-Host "Vuoi eseguire ora l'aggiornamento di prova sul sito locale? [s/N]"
    if ($reply -in @("s", "S", "si", "Si", "SI")) {
        & (Join-Path $target "ATTIVA-GENZONE-V9-LOCALWP.cmd")
    } else {
        Write-Host ("Per farlo dopo, avvia " + (Join-Path $target "ATTIVA-GENZONE-V9-LOCALWP.cmd"))
    }
} catch {
    Write-Host ("ERRORE: " + $_.Exception.Message) -ForegroundColor Red
    Write-Host "I backup eventualmente creati rimangono disponibili."
}
