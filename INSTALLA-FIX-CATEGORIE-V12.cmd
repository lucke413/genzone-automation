@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\installa-fix-categorie-v12.ps1"
echo.
pause
