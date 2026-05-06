@echo off
setlocal enabledelayedexpansion

REM ============================
REM Aurion BIM - Start All Local
REM ============================

set "ROOT=%~dp0"
cd /d "%ROOT%"

REM --- Blender: use BLENDER_EXE or blender.exe on PATH ---
if "%BLENDER_EXE%"=="" (
  for /f "delims=" %%I in ('where blender.exe 2^>nul') do (
    if "%BLENDER_EXE%"=="" set "BLENDER_EXE=%%I"
  )
)

REM --- Porta/host ---
set "ORCH_HOST=127.0.0.1"
set "ORCH_PORT=7005"
set "VESTA_HOST=127.0.0.1"
set "VESTA_PORT=7011"
set "FRONT_HOST=127.0.0.1"
set "FRONT_PORT=7860"

echo.
echo ============================================
echo  AURION BIM - Start All (Local)
echo ============================================
echo ROOT        : %ROOT%
echo BLENDER_EXE : %BLENDER_EXE%
echo ORQ         : http://%ORCH_HOST%:%ORCH_PORT%
echo VESTA       : http://%VESTA_HOST%:%VESTA_PORT%
echo FRONT       : http://%FRONT_HOST%:%FRONT_PORT%
echo ============================================
echo.

REM --- Ativar env (usa o seu script já existente) ---
call aurion_env_activate.cmd

REM --- Exporta variáveis pro frontend e serviços ---
set "AURION_ORCH_URL=http://%ORCH_HOST%:%ORCH_PORT%"
set "BLENDER_EXE=%BLENDER_EXE%"

REM --- Sobe orquestrador em janela separada ---
start "Aurion Orchestrator" cmd /k ^
  "cd /d %ROOT% && call aurion_env_activate.cmd && set AURION_ORCH_URL=%AURION_ORCH_URL% && python -m uvicorn apps.backend_orchestrator.app:app --host %ORCH_HOST% --port %ORCH_PORT%"

REM --- Sobe Vesta em janela separada ---
start "Aurion Vesta" cmd /k ^
  "cd /d %ROOT% && call aurion_env_activate.cmd && set BLENDER_EXE=%BLENDER_EXE% && python -m uvicorn engines.vesta.app:app --host %VESTA_HOST% --port %VESTA_PORT%"

REM --- Pequena pausa pra serviços subirem ---
timeout /t 2 /nobreak >nul

REM --- Sobe Frontend em janela separada ---
start "Aurion Frontend" cmd /k ^
  "cd /d %ROOT% && call aurion_env_activate.cmd && set AURION_ORCH_URL=%AURION_ORCH_URL% && python apps\frontend\app.py"

echo.
echo OK! Janelas abertas.
echo Acesse: http://%FRONT_HOST%:%FRONT_PORT%
echo.
endlocal
