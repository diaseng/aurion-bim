@echo off
setlocal EnableExtensions
chcp 65001 >nul

echo ============================================
echo   AURION BIM - Intel OpenVINO Environment
echo ============================================

REM ---- Caminhos base ----
set "PROJECT_ROOT=%~dp0"
cd /d "%PROJECT_ROOT%"

REM ---- Miniforge path fixo ----
set "CONDA_ROOT=%USERPROFILE%\Miniforge3"
set "CONDA_ACT=%CONDA_ROOT%\Scripts\activate.bat"

if not exist "%CONDA_ACT%" (
    echo ERRO: Miniforge nao encontrado em %CONDA_ROOT%
    echo Instale Miniforge antes de continuar.
    pause
    exit /b 1
)

REM ---- Ativar ambiente ----
call "%CONDA_ACT%" aurion-intel

if errorlevel 1 (
    echo ERRO ao ativar aurion-intel.
    pause
    exit /b 1
)

REM ---- Definir Blender Portable ----
set "BLENDER_EXE=C:\aurion\blender\4.5.6\blender.exe"

if not exist "%BLENDER_EXE%" (
    echo AVISO: Blender nao encontrado em %BLENDER_EXE%
) else (
    echo Blender detectado: %BLENDER_EXE%
)

echo.
echo Ambiente ativo.
echo Python:
python --version
echo OpenVINO:
python -c "import openvino as ov; print(ov.get_version())"
echo.
echo Diretório do projeto:
echo %PROJECT_ROOT%
echo.
echo ============================================
echo  Ambiente pronto.
echo ============================================
echo.

cmd /k
