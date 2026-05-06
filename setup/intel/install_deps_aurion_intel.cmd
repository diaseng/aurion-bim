@echo off
setlocal EnableExtensions
chcp 65001 >nul
set "ROOT=%~dp0"
set "ROOT=%ROOT:~0,-1%"
set "PROJ=%ROOT%\..\.."
echo Abra um CMD novo e rode:
echo   call "%PROJ%\aurion_env_activate.cmd"
echo Depois:
echo   python -m pip install -r apps\backend_orchestrator\requirements.txt
echo   python -m pip install -r engines\vesta\requirements.txt
echo   python -m pip install -r apps\frontend\requirements.txt
exit /b 0
