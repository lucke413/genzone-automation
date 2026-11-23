# GENZONE V10 — repair existing WordPress media without re-rendering posts.
$ErrorActionPreference="Stop"
$root=(Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Push-Location $root
try {
    if (Get-Command py -ErrorAction SilentlyContinue) {$python="py";$prefix=@("-3")}
    elseif (Get-Command python -ErrorAction SilentlyContinue) {$python="python";$prefix=@()}
    else {throw "Python 3 non trovato."}
    Write-Host ""
    Write-Host "GENZONE V10 - RICERCA E RIPRISTINO MEDIA ESISTENTI" -ForegroundColor Cyan
    Write-Host "Nessuna nuova foto scaricata: ripristina solo file WordPress già esistenti e verificati."
    Write-Host "Non tocca sondaggi, account, bozze o dominio pubblico."
    $site=Read-Host "URL LocalWP [http://genzone-test.local]"
    if ([string]::IsNullOrWhiteSpace($site)) {$site="http://genzone-test.local"}
    $username=Read-Host "Utente WordPress [genzone_admin]"
    if ([string]::IsNullOrWhiteSpace($username)) {$username="genzone_admin"}
    $password=Read-Host "Password PER LE APPLICAZIONI WordPress (nascosta)" -AsSecureString
    $ptr=[Runtime.InteropServices.Marshal]::SecureStringToBSTR($password)
    try {$env:WP_APP_PASSWORD=[Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)}
    finally {[Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)}
    $env:WP_URL=$site
    $env:WP_USER=$username
    Write-Host ""
    Write-Host "PRIMA FASE - ANALISI DI FOTO, VIDEO, AUDIO E POST SOCIAL" -ForegroundColor Cyan
    & $python @prefix "scripts/localwp_v10_restore.py"
    if ($LASTEXITCODE -ne 0) {throw "Analisi fallita: nessun ripristino avviato."}
    Write-Host ""
    $choice=Read-Host "Vuoi ripristinare SOLO i media che sono stati verificati e fare backup prima delle modifiche? [s/N]"
    if ($choice -in @("s","S","si","Si","SI")) {
        & $python @prefix "scripts/localwp_v10_restore.py" "--apply"
        if ($LASTEXITCODE -ne 0) {throw "Ripristino non concluso. Controlla l'errore sopra."}
    } else {
        Write-Host "Hai eseguito la sola analisi. Nessun post WordPress modificato."
    }
} catch {
    Write-Host ("ERRORE: "+$_.Exception.Message) -ForegroundColor Red
} finally {
    Remove-Item Env:WP_APP_PASSWORD -ErrorAction SilentlyContinue
    Remove-Item Env:WP_USER -ErrorAction SilentlyContinue
    Remove-Item Env:WP_URL -ErrorAction SilentlyContinue
    Pop-Location
}