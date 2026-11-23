# GENZONE - surgical fix for LocalWP multimedia demo test, safe and offline.
$ErrorActionPreference = "Stop"
$package = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$default = Join-Path ([Environment]::GetFolderPath("Desktop")) "SITO NUOVO NON TOCCARE\genzone-automation-main"
Write-Host ""
Write-Host "GENZONE - CORREZIONE TEST VIDEO MP4 + RIPRESA MEDIA ESISTENTI" -ForegroundColor Cyan
Write-Host ("Progetto previsto: " + $default)
$target = Read-Host "Percorso progetto [Invio = quello sopra]"
if ([string]::IsNullOrWhiteSpace($target)) { $target = $default }
$target = $target.Trim('"')
try {
    if (-not (Test-Path (Join-Path $target "scripts\localwp_demo.py") -PathType Leaf) -or
        -not (Test-Path (Join-Path $target "scripts\article_media.py") -PathType Leaf) -or
        -not (Test-Path (Join-Path $target "TEST-MULTIMEDIA-LOCALWP.cmd") -PathType Leaf)) {
        throw "La cartella non contiene GENZONE v6. Nessuna modifica eseguita."
    }
    $files = @("scripts\localwp_demo.py", "scripts\article_media.py")
    foreach ($rel in $files) {
        if (-not (Test-Path (Join-Path (Join-Path $package "files") $rel) -PathType Leaf)) {
            throw ("File mancante nel pacchetto: " + $rel + ". Nessuna modifica eseguita.")
        }
    }
    $stamp = Get-Date -Format "yyyyMMdd-HHmmss-ffffff"
    foreach ($rel in $files) {
        $src = Join-Path (Join-Path $package "files") $rel
        $dst = Join-Path $target $rel
        $backup = $dst + ".backup-test-video-" + $stamp
        Copy-Item -LiteralPath $dst -Destination $backup -ErrorAction Stop
        Write-Host ("Backup: " + $backup)
        Copy-Item -LiteralPath $src -Destination $dst -Force -ErrorAction Stop
        Write-Host ("Aggiornato: " + $rel) -ForegroundColor Green
    }
    Write-Host ""
    Write-Host "CORREZIONE INSTALLATA. Non e' stato scritto nulla in WordPress." -ForegroundColor Green
    Write-Host "Il nuovo test cerchera' i file demo gia' caricati prima di caricarli nuovamente."
    Write-Host "Le 7 bozze editoriali non vengono modificate."
    if (-not (Test-Path (Join-Path $target "demo_assets\genzone-demo-video.mp4") -PathType Leaf)) {
        Write-Host "ATTENZIONE: manca il video demo. Reinstallare il pacchetto v6 per recuperare demo_assets." -ForegroundColor Yellow
    } else {
        $choice = Read-Host "Vuoi riprovare il test multimediale adesso? [s/N]"
        if ($choice -in @("s", "si", "S", "Si", "SI")) {
            Write-Host "Verifica che LocalWP e GENZONE siano avviati."
            & (Join-Path $target "TEST-MULTIMEDIA-LOCALWP.cmd")
        }
    }
} catch {
    Write-Host ("ERRORE: " + $_.Exception.Message) -ForegroundColor Red
    Write-Host "Nessuna operazione WordPress avviata dalla correzione."
}
