@echo off
setlocal
echo ================================================
echo GENZONE V16 - AZZERA ARTICOLI E LIBRERIA MEDIA
echo Solo per LocalWP genzone-test.local
echo ================================================
echo.
echo Avvia questo file dalla finestra Open Site Shell di LocalWP.
echo Richiede WP-CLI e crea prima backup SQL + ZIP upload.
echo Non elimina pagine, tema, plugin, categorie o voti.
echo ATTENZIONE: elimina anche loghi/icone se nella Libreria Media.
echo.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\RESET-GENZONE-V16.ps1"
if errorlevel 1 goto end
echo.
set /p answer=Per eliminare davvero scrivi esattamente CANCELLA TUTTO GENZONE oppure Invio per uscire:
if not "%answer%"=="CANCELLA TUTTO GENZONE" goto end
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\RESET-GENZONE-V16.ps1" -Execute -Confirmation "%answer%"
:end
echo.
pause
