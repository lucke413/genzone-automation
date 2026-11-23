@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\installa-genzone-rubriche-v13.ps1"
echo.
pause
