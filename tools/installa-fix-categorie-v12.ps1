# GENZONE V12: fix surgical category ambiguity, preserve previously installed assets.
$ErrorActionPreference = "Stop"
$package = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$default = Join-Path ([Environment]::GetFolderPath("Desktop")) "SITO NUOVO NON TOCCARE\genzone-automation-main"
Write-Host ""
Write-Host "GENZONE V12 - CORREZIONE CATEGORIE DUPLICATE" -ForegroundColor Cyan
Write-Host "Controlla la sottocategoria Videogiochi e riprende l'importazione V12."
Write-Host "Non reinstalla la versione 12, non tocca il tema o i MU-plugin WordPress."
Write-Host "Le tre sottocategorie gia create rimangono intatte."
$target = Read-Host ("Cartella progetto [Invio = " + $default + "]")
if ([string]::IsNullOrWhiteSpace($target)) { $target = $default }
$target = $target.Trim('"')
try {
    $target = [IO.Path]::GetFullPath($target)
    $source = Join-Path $package "files\scripts\localwp_v12_stable.py"
    $dst = Join-Path $target "scripts\localwp_v12_stable.py"
    $launcher = Join-Path $target "ATTIVA-GENZONE-V12-20-ARTICOLI.cmd"
    if (-not (Test-Path $source -PathType Leaf)) {
        throw "Pacchetto incompleto: manca lo script di correzione."
    }
    if (-not (Test-Path $dst -PathType Leaf) -or
        -not (Test-Path $launcher -PathType Leaf) -or
        -not (Test-Path (Join-Path $target "config\editions.json") -PathType Leaf) -or
        -not (Test-Path (Join-Path $target "assets\editorial_v12") -PathType Container) -or
        -not (Test-Path (Join-Path $target "content\localwp_stable_additions") -PathType Container)) {
        throw "Il progetto GENZONE V12 non e presente nella cartella indicata. Nessuna modifica."
    }
    $stamp = Get-Date -Format "yyyyMMdd-HHmmss-ffffff"
    $backup = $dst + ".backup-categorie-" + $stamp
    Copy-Item -LiteralPath $dst -Destination $backup -ErrorAction Stop
    Copy-Item -LiteralPath $source -Destination $dst -Force -ErrorAction Stop
    Write-Host ""
    Write-Host "CORREZIONE INSTALLATA. Nessun dato WordPress modificato." -ForegroundColor Green
    Write-Host ("Backup: " + $backup)
    Write-Host "Non avviare INSTALLA-GENZONE-V12-STABILE.cmd: V12 e gia installata."
    $run = Read-Host "Vuoi riprendere ora la pubblicazione V12 SOLO in LocalWP? [s/N]"
    if ($run -in @("s","S","si","Si","SI")) {
        & $launcher
    } else {
        Write-Host ("Puoi farlo dopo avviando: " + $launcher)
    }
} catch {
    Write-Host ("ERRORE: " + $_.Exception.Message) -ForegroundColor Red
    Write-Host "I backup non vengono eliminati."
}