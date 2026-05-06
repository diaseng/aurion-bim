@echo off
setlocal

set ROOT=%~dp0
if "%ROOT%"=="" set ROOT=.
set PYTHON_EXE=%ROOT%.venv\Scripts\python.exe
set DESKTOP_STATUS=%ROOT%logs\desktop\desktop_launcher.latest.json

echo Iniciando Aurion BIM Desktop Workstation...
echo Perfil: DESKTOP ^| launcher local com readiness monitorado
echo Fluxo: install ^> configure ^> launch
echo Workspace: %ROOT%
echo Update: %ROOT%update_aurion.cmd
echo Guia operador: %ROOT%docs\manuals\local_installer_and_update_flow.md
echo Status desktop: %DESKTOP_STATUS%
echo First run CTA: criar primeiro projeto no Product Hub
echo Entrada canonica: http://127.0.0.1:3000/?panel=hub

if exist "%ROOT%aurion_desktop.exe" (
  echo Executando binario empacotado do desktop...
  "%ROOT%aurion_desktop.exe" %*
  goto :eof
) 

pushd "%ROOT%" >nul

if exist "%PYTHON_EXE%" (
  echo Executando launcher Python local...
  "%PYTHON_EXE%" -m tools.desktop_runtime.launcher %*
) else (
  echo Python empacotado nao encontrado; usando launcher Python do sistema...
  python -m tools.desktop_runtime.launcher %*
)

if exist "%DESKTOP_STATUS%" (
  echo Ultimo snapshot de readiness gravado em:
  echo   %DESKTOP_STATUS%
)

popd >nul

endlocal
