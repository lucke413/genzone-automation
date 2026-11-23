# Install only the tested timeout/recovery patch; do not rerun the original v9 installer.
$ErrorActionPreference = "Stop"
$package = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$default = Join-Path ([Environment]::GetFolderPath("Desktop")) "SITO NUOVO NON TOCCARE\genzone-automation-main"
Write-Host ""
Write-Host "GENZONE V9 - FIX TIMEOUT - INSTALLAZIONE MIRATA" -ForegroundColor Cyan
$target = Read-Host ("Percorso progetto [Invio = " + $default + "]")
if ([string]::IsNullOrWhiteSpace($target)) { $target = $default }
$target = $target.Trim('"')
try {
    if (-not (Test-Path (Join-Path $target "scripts\localwp_v9_apply.py") -PathType Leaf) -or
        -not (Test-Path (Join-Path $target "scripts\localwp_publish.py") -PathType Leaf) -or
        -not (Test-Path (Join-Path $target "config\editions.json") -PathType Leaf)) {
        throw "GENZONE v9 non trovato. Nessuna modifica."
    }
    $items = @(
        "scripts\localwp_publish.py",
        "scripts\localwp_v9_resume.py",
        "tools\localwp-v9-resume.ps1",
        "RIPRENDI-GENZONE-V9.cmd"
    )
    foreach ($rel in $items) {
        if (-not (Test-Path (Join-Path (Join-Path $package "files") $rel) -PathType Leaf)) {
            throw ("Pacchetto incompleto: " + $rel + ". Nessuna modifica.")
        }
    }
    $stamp = Get-Date -Format "yyyyMMdd-HHmmss-ffffff"
    foreach ($rel in $items) {
        $src = Join-Path (Join-Path $package "files") $rel
        $dst = Join-Path $target $rel
        $parent = Split-Path $dst -Parent
        if (-not (Test-Path $parent)) {
            New-Item -ItemType Directory -Path $parent -Force | Out-Null
        }
        if (Test-Path $dst -PathType Leaf) {
            $backup = $dst + ".backup-timeout-" + $stamp
            Copy-Item -LiteralPath $dst -Destination $backup -ErrorAction Stop
            Write-Host ("Backup: " + $backup)
        }
        Copy-Item -LiteralPath $src -Destination $dst -Force -ErrorAction Stop
        Write-Host ("Aggiornato: " + $rel) -ForegroundColor Green
    }
    Write-Host ""
    Write-Host "HOTFIX INSTALLATO. Nessuna modifica eseguita su WordPress." -ForegroundColor Green
    Write-Host "Non eseguire piu ATTIVA-GENZONE-V9-LOCALWP.cmd per completare questo test."
    $proceed = Read-Host "Vuoi RIPRENDERE adesso i post incompleti sul sito locale? [s/N]"
    if ($proceed -in @("s","S","si","Si","SI")) {
        & (Join-Path $target "RIPRENDI-GENZONE-V9.cmd")
    } else {
        Write-Host ("Puoi eseguire in seguito: " + (Join-Path $target "RIPRENDI-GENZONE-V9.cmd"))
    }
} catch {
    Write-Host ("ERRORE: " + $_.Exception.Message) -ForegroundColor Red
    Write-Host "Gli eventuali backup sono rimasti nel progetto."
}