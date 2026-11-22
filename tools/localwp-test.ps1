# GENZONE - LocalWP preview. Local machine only; does not enable automatic publishing.
$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Push-Location $root
try {
    if (Get-Command py -ErrorAction SilentlyContinue) {
        $python = "py"
        $prefix = @("-3")
    } elseif (Get-Command python -ErrorAction SilentlyContinue) {
        $python = "python"
        $prefix = @()
    } else {
        throw "Python 3 non trovato. Installa Python 3.10 o successivo, poi riavvia questo file."
    }
    # On Windows, Python zoneinfo needs IANA data provided by tzdata.
    # Check before requesting credentials, so a missing dependency cannot interrupt a sync.
    $tzCheck = "from zoneinfo import ZoneInfo`ntry:`n    ZoneInfo('Europe/Rome')`nexcept Exception:`n    raise SystemExit(1)"
    & $python @prefix "-c" $tzCheck
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Installazione requisito fuso orario per Windows (tzdata)..." -ForegroundColor Yellow
        & $python @prefix "-m" "pip" "install" "--disable-pip-version-check" "tzdata"
        if ($LASTEXITCODE -ne 0) {
            throw "Installazione tzdata non riuscita. Esegui: py -3 -m pip install tzdata, poi riavvia il test."
        }
        & $python @prefix "-c" $tzCheck
        if ($LASTEXITCODE -ne 0) { throw "Impossibile caricare Europe/Rome anche dopo l'installazione di tzdata." }
    }
    Write-Host ""
    Write-Host "GENZONE - TEST LOCALWP: SOLO BOZZE" -ForegroundColor Cyan
    Write-Host "Avvia prima il sito Gen-Zone da LocalWP."
    $site = Read-Host "Indirizzo sito [http://genzone-test.local]"
    if ([string]::IsNullOrWhiteSpace($site)) { $site = "http://genzone-test.local" }
    $user = Read-Host "Nome utente WordPress con permesso di creare articoli"
    if ([string]::IsNullOrWhiteSpace($user)) { throw "Nome utente WordPress obbligatorio." }
    Write-Host "Inserisci la PASSWORD PER LE APPLICAZIONI WordPress, non la password di login."
    $secure = Read-Host "Password applicazione (caratteri nascosti)" -AsSecureString
    $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    try {
        $env:WP_APP_PASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)
    } finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)
    }
    $env:WP_URL = $site
    $env:WP_USER = $user
    Write-Host ""
    Write-Host "1/2 - Verifica contenuti senza invii..." -ForegroundColor Cyan
    & $python @prefix "scripts/localwp_publish.py" "--mode" "check"
    if ($LASTEXITCODE -ne 0) { throw "Controllo bozze fallito. Nessun contenuto e' stato sincronizzato." }
    Write-Host ""
    Write-Host "2/2 - Creo solo bozze nel WordPress locale..." -ForegroundColor Cyan
    & $python @prefix "scripts/localwp_publish.py" "--mode" "draft" "--offer-create-categories"
    if ($LASTEXITCODE -ne 0) { throw "Sincronizzazione incompleta. Leggi l'errore qui sopra." }
    Write-Host ""
    Write-Host "TEST COMPLETATO. Apri WordPress > Articoli > Bozze." -ForegroundColor Green
    Write-Host "Nessun articolo e' stato pubblicato sul sito."
} catch {
    Write-Host ""
    Write-Host ("ERRORE: " + $_.Exception.Message) -ForegroundColor Red
} finally {
    Remove-Item Env:WP_APP_PASSWORD -ErrorAction SilentlyContinue
    Remove-Item Env:WP_URL -ErrorAction SilentlyContinue
    Remove-Item Env:WP_USER -ErrorAction SilentlyContinue
    Pop-Location
}
