# GENZONE V16 — Install existing theme-compatible pop, editorial media and Amazon addons on LocalWP.
$ErrorActionPreference = "Stop"
$package = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$defaultProject = Join-Path ([Environment]::GetFolderPath("Desktop")) "SITO NUOVO NON TOCCARE\genzone-automation-main"
$defaultWp = Join-Path $env:USERPROFILE "Local Sites\genzone-test\app\public"
Write-Host ""
Write-Host "GENZONE V16 - RUBRICHE, MEDIA, VIDEO, REEL, AUDIO, AMAZON" -ForegroundColor Cyan
Write-Host "Interviene SOLO nelle rubriche esistenti del sito genzone-test.local."
Write-Host "NON cancella o riscrive articoli o foto. Il reset editoriale e un passaggio SEPARATO."
$project = Read-Host ("Cartella progetto [Invio = " + $defaultProject + "]")
if ([string]::IsNullOrWhiteSpace($project)) { $project = $defaultProject }
$wp = Read-Host ("Cartella WordPress LocalWP [Invio = " + $defaultWp + "]")
if ([string]::IsNullOrWhiteSpace($wp)) { $wp = $defaultWp }
$project = [IO.Path]::GetFullPath($project.Trim('"'))
$wp = [IO.Path]::GetFullPath($wp.Trim('"'))
try {
    if (-not (Test-Path (Join-Path $project "config\editions.json") -PathType Leaf) -or
        -not (Test-Path (Join-Path $project "scripts\localwp_publish.py") -PathType Leaf)) {
        throw "Progetto GENZONE non trovato. Nessuna installazione."
    }
    if ($wp -notmatch '(?i)genzone-test' -or
        -not (Test-Path (Join-Path $wp "wp-includes\version.php") -PathType Leaf) -or
        -not (Test-Path (Join-Path $wp "wp-content\themes\popzine\style.css") -PathType Leaf)) {
        throw "Questo percorso non e il WordPress GENZONE/Popzine di LocalWP."
    }
    $relative = @(
        "wordpress\mu-plugins\genzone-rubriche-v13.php",
        "wordpress\mu-plugins\genzone-pop-experience-v14.php",
        "wordpress\mu-plugins\genzone-media-editor-v15.php",
        "wordpress\mu-plugins\genzone-v16-amazon.php",
        "wordpress\mu-plugins\genzone-v17-magazine-style.php",
        "wordpress\mu-plugins\genzone-v13-assets\article-media.css",
        "wordpress\mu-plugins\genzone-v13-assets\article-media.js",
        "wordpress\mu-plugins\genzone-local-interactions.php",
        "wordpress\mu-plugins\genzone-v13-assets\pop-experience.css",
        "wordpress\mu-plugins\genzone-v13-assets\category-rubric.php",
        "wordpress\mu-plugins\genzone-v13-assets\rubriche.css",
        "wordpress\mu-plugins\genzone-v13-assets\rubriche.js"
    )
    $imgFolder = Join-Path $package "files\wordpress\mu-plugins\genzone-v13-assets"
    $images = @(Get-ChildItem -Path $imgFolder -Filter "gz13-*.png" -File -ErrorAction Stop)
    if ($images.Count -ne 5) {
        throw "Pacchetto grafico incompleto: necessari 5 poster/wallpaper PNG."
    }
    foreach ($item in $images) {
        $relative += "wordpress\mu-plugins\genzone-v13-assets\" + $item.Name
    }
    foreach ($rel in $relative) {
        if (-not (Test-Path (Join-Path (Join-Path $package "files") $rel) -PathType Leaf)) {
            throw ("Pacchetto incompleto: manca " + $rel + ". Nessuna copia.")
        }
    }
    $stamp = Get-Date -Format "yyyyMMdd-HHmmss-ffffff"
    $muDir = Join-Path $wp "wp-content\mu-plugins"
    if (-not (Test-Path $muDir -PathType Container)) {
        New-Item -ItemType Directory -Path $muDir -Force | Out-Null
    }
    foreach ($rel in $relative) {
        $src = Join-Path (Join-Path $package "files") $rel
        $destProject = Join-Path $project $rel
        $destWordpress = Join-Path $muDir $rel.Substring("wordpress\mu-plugins\".Length)
        foreach ($dest in @($destProject,$destWordpress)) {
            $parent = Split-Path $dest -Parent
            if (-not (Test-Path $parent -PathType Container)) {
                New-Item -ItemType Directory -Path $parent -Force | Out-Null
            }
            if (Test-Path $dest -PathType Leaf) {
                Copy-Item -LiteralPath $dest -Destination ($dest + ".backup-v13-" + $stamp) -ErrorAction Stop
            }
            Copy-Item -LiteralPath $src -Destination $dest -Force -ErrorAction Stop
        }
        Write-Host ("Installato: " + $rel) -ForegroundColor Green
    }
    Write-Host ""
    Write-Host "GENZONE V16 ADDON INSTALLATI SOLO SU LOCALWP." -ForegroundColor Green
    Write-Host "Il plugin WordPress e attivo; non c'e una seconda fase di pubblicazione."
    Write-Host "Le categorie esistenti mantengono gli stessi slug e permalink."
    Write-Host "Non e stata modificata nessuna lettera, notizia o foto precedente."
    Write-Host "Premi CTRL+F5 nel browser e apri le rubriche."
    Write-Host "Oroscopo: http://genzone-test.local/category/quiz-curiosita/oroscopo/"
    Write-Host "Quiz: http://genzone-test.local/category/quiz-curiosita/quiz/"
    Write-Host "Poster: http://genzone-test.local/category/quiz-curiosita/poster-wallpaper/"
    Write-Host "Compleanni: http://genzone-test.local/category/people-gossip/compleanni/"
} catch {
    Write-Host ""
    Write-Host ("ERRORE: " + $_.Exception.Message) -ForegroundColor Red
    Write-Host "I backup creati rimangono disponibili, nessun articolo WordPress riscritto."
    exit 1
}
