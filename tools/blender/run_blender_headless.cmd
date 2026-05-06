@echo off
setlocal EnableExtensions
chcp 65001 >nul
set "ROOT=%~dp0"
set "ROOT=%ROOT:~0,-1%"
set "PROJ=%ROOT%\..\.."
if not exist "%PROJ%\out" mkdir "%PROJ%\out"
pushd "%PROJ%" >nul
py tools\blender\run_blender_headless.py --root "%PROJ%"
popd >nul
exit /b %ERRORLEVEL%
