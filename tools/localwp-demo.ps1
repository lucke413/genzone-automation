# Run a single opt-in WordPress multimedia test draft with ORIGINAL demo assets.
$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Push-Location $root
try {
    if (Get-Command py -ErrorAction SilentlyContinue) {
        $python = "py"; $prefix = @("-3")
    } elseif (Get-Command python -ErrorAction SilentlyContinue) {
        $python = "python"; $prefix = @()
    } else { throw "Python 3 non trovato." }
    Write-Host ""
    Write-Host "GENZONE - TEST MEDIA IN UNA SOLA BOZZA PRIVATA" -ForegroundColor Cyan
    Write-Host "Il test carica 3 immagini originali, 2 video e 1 audio nella Libreria Media."
    Write-Host "Crea solo una NUOVA bozza dimostrativa e non modifica le 7 bozze editoriali."
    Write-Host "Avvia prima LocalWP e il sito GENZONE."
    $site = Read-Host "Sito [https://genzone-test.local]"
    if ([string]::IsNullOrWhiteSpace($site)) { $site = "https://genzone-test.local" }
    $user = Read-Host "Utente [genzone_admin]"
    if ([string]::IsNullOrWhiteSpace($user)) { $user = "genzone_admin" }
    $secure = Read-Host "PASSWORD PER LE APPLICAZIONI WordPress (caratteri nascosti)" -AsSecureString
    $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    try { $env:WP_APP_PASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr) }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr) }
    $env:WP_URL = $site
    $env:WP_USER = $user
    & $python @prefix "scripts/localwp_demo.py" "--apply"
    if ($LASTEXITCODE -ne 0) { throw "Test non completato. Leggi l'errore precedente." }
    Write-Host ""
    Write-Host "Controlla WordPress > Articoli > Bozze > TEST PRIVATO GENZONE." -ForegroundColor Green
} catch {
    Write-Host ("ERRORE: " + $_.Exception.Message) -ForegroundColor Red
} finally {
    Remove-Item Env:WP_APP_PASSWORD -ErrorAction SilentlyContinue
    Remove-Item Env:WP_USER -ErrorAction SilentlyContinue
    Remove-Item Env:WP_URL -ErrorAction SilentlyContinue
    Pop-Location
}
