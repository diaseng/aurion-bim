@echo off
setlocal
if "%AURION_CONDA_ENV%"=="" (
  set "ENV_NAME=aurion-intel"
) else (
  set "ENV_NAME=%AURION_CONDA_ENV%"
)

if not "%CONDA_PREFIX%"=="" (
  call conda activate "%ENV_NAME%"
  goto :ok
)

where conda >nul 2>nul
if %errorlevel%==0 (
  call conda activate "%ENV_NAME%"
  goto :ok
)

echo Nao encontrei conda no PATH.
echo Instale Miniforge/Conda ou defina o PATH antes de executar este script.
exit /b 1
:ok
echo Env active: %ENV_NAME%
python -c "import sys; print('python:', sys.version)"
python -c "import openvino as ov; print('openvino:', ov.get_version())"
cmd /k
