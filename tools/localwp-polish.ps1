# GENZONE - Refresh editorial styling on already-imported drafts only.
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
        throw "Python 3 non trovato."
    }

    $tzCheck = "from zoneinfo import ZoneInfo; ZoneInfo('Europe/Rome')"
    & $python @prefix "-c" $tzCheck
    if ($LASTEXITCODE -ne 0) {
        throw "Manca tzdata: esegui py -3 -m pip install tzdata e riprova."
    }

    Write-Host ""
    Write-Host "GENZONE - AGGIORNA STILE DELLE BOZZE (NO PUBBLICAZIONE)" -ForegroundColor Cyan
    Write-Host "LocalWP deve essere acceso e il sito deve essere avviato."
    $site = Read-Host "Indirizzo sito [https://genzone-test.local]"
    if ([string]::IsNullOrWhiteSpace($site)) { $site = "https://genzone-test.local" }
    $user = Read-Host "Utente WordPress [genzone_admin]"
    if ([string]::IsNullOrWhiteSpace($user)) { $user = "genzone_admin" }

    Write-Host "Inserisci la password PER LE APPLICAZIONI WordPress. Non la password di accesso."
    $secure = Read-Host "Password applicativa (caratteri nascosti)" -AsSecureString
    $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    try {
        $env:WP_APP_PASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)
    } finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)
    }

    $env:WP_URL = $site
    $env:WP_USER = $user
    if (Test-Path (Join-Path $root "scripts\source_mentions.py")) {
        Write-Host ""
        $sourceChoice = Read-Host "Vuoi aggiungere i link discreti alle fonti nelle bozze locali? [s/N]"
        if ($sourceChoice -in @("s", "S", "si", "Si", "SI")) {
            & $python @prefix "scripts/source_mentions.py" "--apply"
            if ($LASTEXITCODE -ne 0) { throw "Aggiornamento riferimenti alle fonti non riuscito." }
        }
    }
    & $python @prefix "scripts/localwp_polish_drafts.py" "--apply"
    if ($LASTEXITCODE -ne 0) {
        throw "Aggiornamento incompleto. Leggi l'errore sopra; nessuna pubblicazione prevista."
    }
    Write-Host ""
    Write-Host "Procedura terminata. Controlla le anteprime in WordPress > Articoli > Bozze." -ForegroundColor Green
} catch {
    Write-Host ""
    Write-Host ("ERRORE: " + $_.Exception.Message) -ForegroundColor Red
} finally {
    Remove-Item Env:WP_APP_PASSWORD -ErrorAction SilentlyContinue
    Remove-Item Env:WP_URL -ErrorAction SilentlyContinue
    Remove-Item Env:WP_USER -ErrorAction SilentlyContinue
    Pop-Location
}
