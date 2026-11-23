# GENZONE - Install LOCAL real-photo and social-media showroom. Backups first.
$ErrorActionPreference = "Stop"
$package = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$default = Join-Path ([Environment]::GetFolderPath("Desktop")) "SITO NUOVO NON TOCCARE\genzone-automation-main"
Write-Host ""
Write-Host "GENZONE - 7 ARTICOLI REALI / FOTO COMMONS / SOCIAL / SOLO LOCALWP" -ForegroundColor Cyan
Write-Host ("Cartella prevista: " + $default)
$target = Read-Host "Percorso progetto [Invio = quello sopra]"
if ([string]::IsNullOrWhiteSpace($target)) { $target = $default }
$target = $target.Trim('"')
try {
    if (-not (Test-Path (Join-Path $target "config\editions.json") -PathType Leaf) -or
        -not (Test-Path (Join-Path $target "scripts\localwp_publish.py") -PathType Leaf) -or
        -not (Test-Path (Join-Path $target "scripts\article_recommendations.py") -PathType Leaf) -or
        -not (Test-Path (Join-Path $target "scripts\localwp_demo.py") -PathType Leaf)) {
        throw "GENZONE v6/v7 non trovato; nessun file modificato."
    }
    $files = @(
        "scripts\localwp_live_showcase.py",
        "scripts\article_media.py",
        "config\localwp_real_media_2026-11-23.json",
        "config\social_media_sources.json",
        "content\drafts\samurai-jay-isobel-amici-coppia-maria-2026.json",
        "content\drafts\sanremo-giovani-2026-finalisti.json",
        "tools\localwp-live-showcase.ps1",
        "PUBBLICA-SETTE-ARTICOLI-LOCALWP.cmd"
    )
    foreach ($rel in $files) {
        if (-not (Test-Path (Join-Path (Join-Path $package "files") $rel) -PathType Leaf)) {
            throw ("Pacchetto incompleto: " + $rel + ". Nessuna modifica effettuata.")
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
            $backup = $dst + ".backup-showcase-" + $stamp
            Copy-Item -LiteralPath $dst -Destination $backup -ErrorAction Stop
            Write-Host ("Backup: " + $backup)
        }
        Copy-Item -LiteralPath $src -Destination $dst -Force -ErrorAction Stop
        Write-Host ("Aggiornato: " + $rel) -ForegroundColor Green
    }
    Write-Host ""
    Write-Host "CORREZIONE INSTALLATA. NESSUN ARTICOLO WORDPRESS PUBBLICATO FINORA." -ForegroundColor Green
    Write-Host "I 7 articoli saranno pubblicati SOLO SUL LOCALWP, se lo autorizzi."
    Write-Host "Fotografie REALI CC0/CC BY-SA: verranno scaricate direttamente da Wikimedia Commons."
    Write-Host "Post Instagram di Samurai Jay e Isobel incorporati con player ufficiale."
    Write-Host "RaiNews: video e intervista ai finalisti di Sanremo Giovani."
    Write-Host "Le guide evergreen restano guide: non si inventano nuove notizie."
    $reply = Read-Host "Vuoi AVVIARE adesso la pubblicazione di prova SOLO SUL SITO LOCALE? [s/N]"
    if ($reply -in @("s","si","S","Si","SI")) {
        & (Join-Path $target "PUBBLICA-SETTE-ARTICOLI-LOCALWP.cmd")
    } else {
        Write-Host ("Per farlo dopo: " + (Join-Path $target "PUBBLICA-SETTE-ARTICOLI-LOCALWP.cmd"))
    }
} catch {
    Write-Host ("ERRORE: " + $_.Exception.Message) -ForegroundColor Red
    Write-Host "I backup locali creati non sono stati eliminati."
}
