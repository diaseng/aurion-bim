@echo off
setlocal
cd /d "%~dp0"
echo [Aurion] Encerrando runtime local e liberando portas...
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\aurion_local_runtime.ps1" -Action stop %*
exit /b %ERRORLEVEL%
