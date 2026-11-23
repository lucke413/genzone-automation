# GENZONE - 7 REAL-IMAGE articles visible ONLY in local WordPress.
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
    Write-Host "GENZONE - SETTE ARTICOLI LOCALI CON FOTO REALI E SOCIAL" -ForegroundColor Cyan
    Write-Host "Solo genzone-test.local. Non pubblica sul sito online."
    Write-Host "Scarica solo fotografie Commons con licenza verificabile."
    Write-Host "Reel, video social e interviste di terzi: incorpora o collega le fonti ufficiali."
    Write-Host "I testi sono ancora bozze editoriali: la pubblicazione LOCALE serve per collaudare."
    $site = Read-Host "Sito [http://genzone-test.local]"
    if ([string]::IsNullOrWhiteSpace($site)) { $site = "http://genzone-test.local" }
    $user = Read-Host "Utente [genzone_admin]"
    if ([string]::IsNullOrWhiteSpace($user)) { $user = "genzone_admin" }
    $secure = Read-Host "Password PER LE APPLICAZIONI WordPress (non password del sito)" -AsSecureString
    $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    try {
        $env:WP_APP_PASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)
    } finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)
    }
    $env:WP_URL = $site
    $env:WP_USER = $user
    & $python @prefix "scripts/localwp_live_showcase.py" "--apply"
    if ($LASTEXITCODE -ne 0) {
        throw "Importazione non completata. Leggi il messaggio sopra. Non ripetere senza verificare gli eventuali post gia aggiornati."
    }
    Write-Host ""
    Write-Host "Controlla la HOME di GENZONE sul sito LOCALWP." -ForegroundColor Green
} catch {
    Write-Host ""
    Write-Host ("ERRORE: " + $_.Exception.Message) -ForegroundColor Red
} finally {
    Remove-Item Env:WP_APP_PASSWORD -ErrorAction SilentlyContinue
    Remove-Item Env:WP_USER -ErrorAction SilentlyContinue
    Remove-Item Env:WP_URL -ErrorAction SilentlyContinue
    Pop-Location
}
