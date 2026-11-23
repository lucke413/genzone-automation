# GENZONE — create and audit twenty LocalWP articles, only after typed approval.
$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Push-Location $root
try {
    if (Get-Command py -ErrorAction SilentlyContinue) {
        $exe = "py"; $prefix = @("-3")
    } elseif (Get-Command python -ErrorAction SilentlyContinue) {
        $exe = "python"; $prefix = @()
    } else {
        throw "Python 3 non trovato."
    }
    Write-Host ""
    Write-Host "GENZONE V12 - 20 ARTICOLI SUL SOLO WORDPRESS LOCALE" -ForegroundColor Cyan
    Write-Host "Conserva le 10 notizie esistenti. Crea le 10 nuove senza duplicati."
    Write-Host "Completa le immagini mancanti con grafiche editoriali originali."
    Write-Host "Inserisce un'immagine originale anche nel testo di ciascun articolo."
    Write-Host "Non altera i sondaggi, i file audio, i video e le foto già presenti."
    Write-Host "I materiali grafici sono etichettati: NON sono fotografie di eventi o VIP."
    Write-Host ""
    $url = Read-Host "Sito LocalWP [http://genzone-test.local]"
    if ([string]::IsNullOrWhiteSpace($url)) { $url = "http://genzone-test.local" }
    $user = Read-Host "Utente WordPress [genzone_admin]"
    if ([string]::IsNullOrWhiteSpace($user)) { $user = "genzone_admin" }
    $secure = Read-Host "Password PER LE APPLICAZIONI WordPress (nascosta)" -AsSecureString
    $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    try {
        $env:WP_APP_PASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)
    } finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)
    }
    $env:WP_URL = $url
    $env:WP_USER = $user
    & $exe @prefix "scripts/localwp_v12_stable.py" "--apply"
    if ($LASTEXITCODE -ne 0) {
        throw "Importazione non conclusa. Riapri lo stesso comando: controlla e riutilizza gli elementi già creati."
    }
    Write-Host ""
    Write-Host "SUCCESSO: controlla 20 articoli in Articoli > Tutti gli articoli e la homepage." -ForegroundColor Green
    Write-Host ("Report finale: " + (Join-Path $root "build\genzone_v12_backups\GENZONE-V12-VERIFICA-20-ARTICOLI.json"))
} catch {
    Write-Host ""
    Write-Host ("ERRORE: " + $_.Exception.Message) -ForegroundColor Red
} finally {
    Remove-Item Env:WP_APP_PASSWORD -ErrorAction SilentlyContinue
    Remove-Item Env:WP_USER -ErrorAction SilentlyContinue
    Remove-Item Env:WP_URL -ErrorAction SilentlyContinue
    Pop-Location
}