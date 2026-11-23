# Install surgical LocalWP media recovery and theme-safe recent-card enhancement.
$ErrorActionPreference="Stop"
$package=(Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$default=Join-Path ([Environment]::GetFolderPath("Desktop")) "SITO NUOVO NON TOCCARE\genzone-automation-main"
Write-Host ""
Write-Host "GENZONE V10 - RIPRISTINO FOTO AUDIO VIDEO E MINIATURE" -ForegroundColor Cyan
Write-Host "La correzione non reinstalla GENZONE e NON cancella i sondaggi."
$target=Read-Host ("Percorso del progetto [Invio = " + $default + "]")
if ([string]::IsNullOrWhiteSpace($target)) {$target=$default}
$target=$target.Trim('"')
$siteDefault=Join-Path $env:USERPROFILE "Local Sites\genzone-test\app\public"
$site=Read-Host ("Cartella WordPress LocalWP [Invio = " + $siteDefault + "]")
if ([string]::IsNullOrWhiteSpace($site)) {$site=$siteDefault}
$site=$site.Trim('"')
try {
    if (-not (Test-Path (Join-Path $target "scripts\localwp_v9_apply.py") -PathType Leaf) -or
        -not (Test-Path (Join-Path $target "scripts\article_media.py") -PathType Leaf) -or
        -not (Test-Path (Join-Path $target "config\localwp_real_media_2026-11-23.json") -PathType Leaf)) {
        throw "Progetto GENZONE v9 non trovato nel percorso indicato."
    }
    $siteFull=[IO.Path]::GetFullPath($site)
    if ($siteFull -notmatch '(?i)genzone-test' -or
        -not (Test-Path (Join-Path $siteFull "wp-includes\version.php") -PathType Leaf)) {
        throw "Questa non è l'installazione WordPress genzone-test di LocalWP."
    }
    $files=@("scripts\localwp_v10_restore.py",
             "tools\localwp-v10-restore.ps1","RIPRISTINA-MEDIA-GENZONE.cmd",
             "config\media_policy.json")
    $plugins=@("genzone-v10-magazine-cards.php","genzone-v10-social-embeds.php")
    foreach($rel in $files) {
        if (-not (Test-Path (Join-Path (Join-Path $package "files") $rel) -PathType Leaf)) {
            throw ("File mancante nel pacchetto: "+$rel)
        }
    }
    foreach($plugin in $plugins) {
        if (-not (Test-Path (Join-Path (Join-Path $package "wordpress\mu-plugins") $plugin) -PathType Leaf)) {
            throw ("Plugin mancante nel pacchetto: "+$plugin)
        }
    }
    $stamp=Get-Date -Format "yyyyMMdd-HHmmss-ffffff"
    foreach($rel in $files) {
        $src=Join-Path (Join-Path $package "files") $rel
        $dst=Join-Path $target $rel
        $folder=Split-Path $dst -Parent
        if(-not(Test-Path $folder)) {New-Item -ItemType Directory -Path $folder -Force | Out-Null}
        if(Test-Path $dst -PathType Leaf) {Copy-Item $dst ($dst+".backup-v10-"+$stamp) -ErrorAction Stop}
        Copy-Item -LiteralPath $src -Destination $dst -Force -ErrorAction Stop
        Write-Host ("Installato "+$rel) -ForegroundColor Green
    }
    $mu=Join-Path $siteFull "wp-content\mu-plugins"
    if(-not(Test-Path $mu)) {New-Item -ItemType Directory -Path $mu -Force | Out-Null}
    foreach($plugin in $plugins) {
        $src=Join-Path (Join-Path $package "wordpress\mu-plugins") $plugin
        $dst=Join-Path $mu $plugin
        if(Test-Path $dst -PathType Leaf) {Copy-Item $dst ($dst+".backup-v10-"+$stamp) -ErrorAction Stop}
        Copy-Item -LiteralPath $src -Destination $dst -Force -ErrorAction Stop
        Write-Host ("Plugin attivo SOLO su LocalWP: "+$plugin) -ForegroundColor Green
    }
    Write-Host ""
    Write-Host "Installazione v10 riuscita. Sondaggi v9 e post ancora invariati." -ForegroundColor Green
    Write-Host "Ora si può recuperare le foto e i media già presenti su WordPress."
    $ok=Read-Host "Vuoi ANALIZZARE i contenuti e scegliere poi se ripristinarli? [s/N]"
    if($ok -in @("s","S","si","Si","SI")) {
        & (Join-Path $target "RIPRISTINA-MEDIA-GENZONE.cmd")
    } else {
        Write-Host ("Per la ripresa apri: "+(Join-Path $target "RIPRISTINA-MEDIA-GENZONE.cmd"))
    }
} catch {
    Write-Host ("ERRORE: "+$_.Exception.Message) -ForegroundColor Red
    Write-Host "I backup creati restano disponibili."
}