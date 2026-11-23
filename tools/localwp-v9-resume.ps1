# GENZONE v9 hotfix — restart only the unfinished LOCAL WordPress write.
$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Push-Location $root
try {
    if (Get-Command py -ErrorAction SilentlyContinue) {
        $python = "py"; $prefix = @("-3")
    } elseif (Get-Command python -ErrorAction SilentlyContinue) {
        $python = "python"; $prefix = @()
    } else {
        throw "Python 3 non trovato."
    }
    Write-Host ""
    Write-Host "GENZONE V9 - RIPRESA DOPO TIMEOUT (SOLO LOCALWP)" -ForegroundColor Cyan
    Write-Host "Le categorie e le 3 pagine sono gia presenti."
    Write-Host "Il comando ricontrolla i 10 articoli; non crea doppioni."
    Write-Host "I primi 4 articoli gia pubblicati saranno riconosciuti e saltati."
    Write-Host "Aumenti del timeout e controllo dopo una scrittura lenta."
    Write-Host "Assicurati che LocalWP sia avviato prima di procedere."
    $site = Read-Host "URL WordPress [http://genzone-test.local]"
    if ([string]::IsNullOrWhiteSpace($site)) { $site = "http://genzone-test.local" }
    $username = Read-Host "Utente WordPress [genzone_admin]"
    if ([string]::IsNullOrWhiteSpace($username)) { $username = "genzone_admin" }
    $secure = Read-Host "Password PER LE APPLICAZIONI (caratteri nascosti)" -AsSecureString
    $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    try { $env:WP_APP_PASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr) }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr) }
    $env:WP_URL = $site
    $env:WP_USER = $username
    & $python @prefix "scripts/localwp_v9_resume.py" "--apply"
    if ($LASTEXITCODE -ne 0) { throw "Ripresa non conclusa. Leggi il messaggio sopra; non reinstallare il pacchetto v9." }
    Write-Host ""
    Write-Host "Ripresa completata: controlla i 10 articoli e i sondaggi sulla homepage." -ForegroundColor Green
} catch {
    Write-Host ("ERRORE: " + $_.Exception.Message) -ForegroundColor Red
} finally {
    Remove-Item Env:WP_APP_PASSWORD -ErrorAction SilentlyContinue
    Remove-Item Env:WP_URL -ErrorAction SilentlyContinue
    Remove-Item Env:WP_USER -ErrorAction SilentlyContinue
    Pop-Location
}