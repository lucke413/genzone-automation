# GENZONE V9: apply to local WordPress only, after plugin is installed.
$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Push-Location $root
try {
    if (Get-Command py -ErrorAction SilentlyContinue) { $python = "py"; $prefix = @("-3") }
    elseif (Get-Command python -ErrorAction SilentlyContinue) { $python = "python"; $prefix = @() }
    else { throw "Python 3 mancante." }
    Write-Host "GENZONE V9 - DIECI ARTICOLI, SOTTOCATEGORIE E SONDAGGI" -ForegroundColor Cyan
    Write-Host "Pubblica SOLO sul WordPress locale genzone-test.local."
    Write-Host "Prima di procedere, avvia LocalWP e il sito GENZONE."
    $site = Read-Host "Sito [http://genzone-test.local]"
    if ([string]::IsNullOrWhiteSpace($site)) { $site = "http://genzone-test.local" }
    $user = Read-Host "Utente [genzone_admin]"
    if ([string]::IsNullOrWhiteSpace($user)) { $user = "genzone_admin" }
    $secure = Read-Host "Password per le applicazioni WordPress (nascosta)" -AsSecureString
    $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    try { $env:WP_APP_PASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr) }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr) }
    $env:WP_URL = $site
    $env:WP_USER = $user
    & $python @prefix "scripts/localwp_v9_apply.py" "--apply"
    if ($LASTEXITCODE -ne 0) { throw "Aggiornamento incompleto; controlla l'errore precedente." }
    Write-Host "Apri la homepage, /genzone-social/ e /genzone-sondaggi/ sul sito LocalWP." -ForegroundColor Green
} catch {
    Write-Host ("ERRORE: " + $_.Exception.Message) -ForegroundColor Red
} finally {
    Remove-Item Env:WP_APP_PASSWORD -ErrorAction SilentlyContinue
    Remove-Item Env:WP_URL -ErrorAction SilentlyContinue
    Remove-Item Env:WP_USER -ErrorAction SilentlyContinue
    Pop-Location
}