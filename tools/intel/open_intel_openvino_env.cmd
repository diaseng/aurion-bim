@echo off
setlocal enabledelayedexpansion

REM Aurion BIM - one click Intel DevTools + env activation
REM 1) tenta carregar oneAPI setvars (se existir)
REM 2) ativa o conda env aurion-intel (se conda existir)
REM 3) deixa um CMD aberto já pronto

set "ROOT=%~dp0.."
for %%I in ("%ROOT%") do set "ROOT=%%~fI"

echo [INFO] ROOT=%ROOT%

if "%SETVARS%"=="" set "SETVARS=%ProgramFiles(x86)%\Intel\oneAPI\setvars.bat"
if exist "%SETVARS%" (
  echo [OK] Calling oneAPI setvars...
  call "%SETVARS%" >nul 2>&1
) else (
  echo [WARN] oneAPI setvars.bat not found: %SETVARS%
)

REM conda activate (best effort)
set "CONDA_EXE=%UserProfile%\Miniforge3\Scripts\conda.exe"
if exist "%CONDA_EXE%" (
  call "%CONDA_EXE%" activate aurion-intel >nul 2>&1
  if errorlevel 1 (
    echo [WARN] Could not auto-activate env. Try manually:
    echo        "%CONDA_EXE%" activate aurion-intel
  ) else (
    echo [OK] Env active: aurion-intel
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
cmd
