@echo off
setlocal
cd /d "%~dp0.."
powershell -ExecutionPolicy Bypass -File "scripts\start_dashboard.ps1" %*
endlocal
