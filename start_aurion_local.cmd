@echo off
setlocal
cd /d "%~dp0"
echo [Aurion] Limpando sessao local anterior...
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\aurion_local_runtime.ps1" -Action stop %*
if errorlevel 1 exit /b %ERRORLEVEL%
echo [Aurion] Iniciando runtime local canonico...
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\aurion_local_runtime.ps1" -Action start -SkipPreStop %*
exit /b %ERRORLEVEL%
