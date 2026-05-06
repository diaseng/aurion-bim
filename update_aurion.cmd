@echo off
setlocal

set ROOT=%~dp0
if "%ROOT%"=="" set ROOT=.

powershell.exe -ExecutionPolicy Bypass -File "%ROOT%scripts\update_aurion.ps1" %*

endlocal
