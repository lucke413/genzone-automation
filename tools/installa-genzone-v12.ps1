# GENZONE V12 — preflight, backup and complete local project + WP plugin deployment.
$ErrorActionPreference = "Stop"
$package = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$default = Join-Path ([Environment]::GetFolderPath("Desktop")) "SITO NUOVO NON TOCCARE\genzone-automation-main"
Write-Host ""
Write-Host "GENZONE V12 STABILE - REPOSITORY, 20 ARTICOLI, SOCIAL E AMAZON FACOLTATIVO" -ForegroundColor Cyan
Write-Host "Una sola installazione. Non modificare il sito online."
$target = Read-Host ("Cartella progetto [Invio = " + $default + "]")
if ([string]::IsNullOrWhiteSpace($target)) { $target = $default }
$target = $target.Trim('"')
$wpdefault = Join-Path $env:USERPROFILE "Local Sites\genzone-test\app\public"
$site = Read-Host ("Cartella WordPress LocalWP [Invio = " + $wpdefault + "]")
if ([string]::IsNullOrWhiteSpace($site)) { $site = $wpdefault }
$site = $site.Trim('"')
try {
    $target = [IO.Path]::GetFullPath($target)
    $site = [IO.Path]::GetFullPath($site)
    if (-not (Test-Path (Join-Path $target "scripts\localwp_v9_apply.py") -PathType Leaf) -or
        -not (Test-Path (Join-Path $target "scripts\localwp_publish.py") -PathType Leaf) -or
        -not (Test-Path (Join-Path $target "config\editions.json") -PathType Leaf)) {
        throw "GENZONE V9+ non trovato nella cartella indicata. Nessun file modificato."
    }
    if ($site -notmatch '(?i)genzone-test' -or
        -not (Test-Path (Join-Path $site "wp-includes\version.php") -PathType Leaf) -or
        -not (Test-Path (Join-Path $site "wp-content") -PathType Container)) {
        throw "La cartella WordPress NON è genzone-test LocalWP. Nessun file modificato."
    }
    $items = @("scripts\localwp_v12_stable.py",
               "scripts\localwp_publish.py",
               "tools\attiva-genzone-v12.ps1",
               "ATTIVA-GENZONE-V12-20-ARTICOLI.cmd")
    $dataDir = Join-Path $package "files\content\localwp_stable_additions"
    $imgsDir = Join-Path $package "files\assets\editorial_v12"
    $newArticles = @(Get-ChildItem -LiteralPath $dataDir -Filter "*.json" -File -ErrorAction Stop)
    $images = @(Get-ChildItem -LiteralPath $imgsDir -Filter "*.png" -File -ErrorAction Stop)
    if ($newArticles.Count -ne 10 -or $images.Count -ne 40) {
        throw "Pacchetto incompleto: necessari 10 articoli e 40 immagini. Nessuna modifica."
    }
    foreach ($rel in $items) {
        if (-not (Test-Path (Join-Path (Join-Path $package "files") $rel) -PathType Leaf)) {
            throw ("File mancante: " + $rel)
        }
    }
    $plugin = Join-Path $package "wordpress\mu-plugins\genzone-v12-magazine-stabile.php"
    if (-not (Test-Path $plugin -PathType Leaf)) {
        throw "Il componente WordPress GENZONE v12 manca dal pacchetto."
    }
    $stamp = Get-Date -Format "yyyyMMdd-HHmmss-ffffff"
    $all = @($items)
    $all += @($newArticles | ForEach-Object { "content\localwp_stable_additions\" + $_.Name })
    $all += @($images | ForEach-Object { "assets\editorial_v12\" + $_.Name })
    foreach ($rel in $all) {
        $src = Join-Path (Join-Path $package "files") $rel
        $dst = Join-Path $target $rel
        $parent = Split-Path $dst -Parent
        if (-not (Test-Path $parent)) {
            New-Item -ItemType Directory -Path $parent -Force | Out-Null
        }
        if (Test-Path $dst -PathType Leaf) {
            Copy-Item -LiteralPath $dst -Destination ($dst + ".backup-v12-" + $stamp) -ErrorAction Stop
        }
        Copy-Item -LiteralPath $src -Destination $dst -Force -ErrorAction Stop
    }
    $mu = Join-Path $site "wp-content\mu-plugins"
    if (-not (Test-Path $mu)) {
        New-Item -ItemType Directory -Path $mu -Force | Out-Null
    }
    $destPlugin = Join-Path $mu "genzone-v12-magazine-stabile.php"
    if (Test-Path $destPlugin -PathType Leaf) {
        Copy-Item $destPlugin ($destPlugin + ".backup-v12-" + $stamp) -ErrorAction Stop
    }
    Copy-Item -LiteralPath $plugin -Destination $destPlugin -Force -ErrorAction Stop

    # Disable only the experimental V10 script that injected duplicate recent
    # cards using DOM mutation. The newer v11/fallback renders server-side.
    $legacy = Join-Path $mu "genzone-v10-magazine-cards.php"
    if (Test-Path $legacy -PathType Leaf) {
        Move-Item -LiteralPath $legacy -Destination ($legacy + ".disabled-v12-" + $stamp) -ErrorAction Stop
        Write-Host "Disattivata la vecchia griglia V10 duplicata (backup conservato)."
    }
    Write-Host ""
    Write-Host "INSTALLAZIONE V12 RIUSCITA." -ForegroundColor Green
    Write-Host "10 nuovi articoli + 40 immagini originali installati nel progetto."
    Write-Host "Instagram/TikTok in tutti gli articoli tramite MU-plugin WordPress."
    Write-Host "Amazon preconfigurato ma DISATTIVATO (solo dopo link IconA/affiliati validi)."
    Write-Host "Sondaggi, Media Library e gli altri articoli non ancora modificati."
    $ans = Read-Host "Vuoi PUBBLICARE e VERIFICARE ora i 20 articoli SOLO in LocalWP? [s/N]"
    if ($ans -in @("s","S","si","Si","SI")) {
        & (Join-Path $target "ATTIVA-GENZONE-V12-20-ARTICOLI.cmd")
    } else {
        Write-Host ("Per avviare dopo: " + (Join-Path $target "ATTIVA-GENZONE-V12-20-ARTICOLI.cmd"))
    }
} catch {
    Write-Host ("ERRORE: " + $_.Exception.Message) -ForegroundColor Red
    Write-Host "Nessun dato WordPress è stato modificato dall'installer; backup file conservati."
}