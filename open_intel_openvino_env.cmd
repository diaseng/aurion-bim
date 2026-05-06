@echo off
setlocal EnableExtensions EnableDelayedExpansion

REM Aurion BIM - Intel + OpenVINO (CMD)
REM - Feito para ser executado EM CMD.
REM - Se você chamar isso do PowerShell, use o wrapper .ps1 (abaixo).

REM Descobrir ROOT do repo (tools\intel\ -> repo root)
set "THIS_DIR=%~dp0"
for %%I in ("%THIS_DIR%\..\..") do set "REPO_ROOT=%%~fI"

echo [INFO] REPO_ROOT=%REPO_ROOT%

REM 1) oneAPI setvars (se existir)
set "SETVARS=C:\Program Files (x86)\Intel\oneAPI\setvars.bat"
if exist "%SETVARS%" (
  echo [OK] Loading Intel oneAPI environment...
  call "%SETVARS%"
  if errorlevel 1 (
    echo [WARN] oneAPI setvars returned errorlevel=%ERRORLEVEL%
  )
) else (
  echo [WARN] oneAPI setvars not found: %SETVARS%
)

REM 2) conda env activate (aurion-intel)
set "CONDA_EXE=%UserProfile%\Miniforge3\Scripts\conda.exe"
if exist "%CONDA_EXE%" (
  echo [OK] Activating conda env: aurion-intel
  call "%CONDA_EXE%" activate aurion-intel
  if errorlevel 1 (
    echo [WARN] Failed to activate env. Try:
    echo        "%CONDA_EXE%" activate aurion-intel
  )
) else (
  echo [WARN] conda.exe not found at: %CONDA_EXE%
)

echo.
echo [INFO] Sanity:
where python
python -c "import sys; print('python:', sys.version)"
python -c "import openvino; print('openvino:', openvino.__version__)" 2>nul
echo.

REM 3) Abre um CMD já com tudo carregado
cmd /k "cd /d %REPO_ROOT%"
