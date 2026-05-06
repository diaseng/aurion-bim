@echo off
setlocal EnableExtensions
chcp 65001 >nul
set "ROOT=%~dp0"
set "ROOT=%ROOT:~0,-1%"
set "PROJ=%ROOT%\..\.."
pushd "%PROJ%" >nul
py setup\intel\aurion_install_intel_devstack_cmd.py --root "%PROJ%" --env-name aurion-intel --python 3.11 --force
popd >nul
echo OK: create_env finished.
exit /b 0
