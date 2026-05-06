@echo off
setlocal

set "SCRIPT_DIR=%~dp0"
for %%I in ("%SCRIPT_DIR%..\..") do set "ROOT_DIR=%%~fI"
set "LOG_DIR=%ROOT_DIR%\logs\dev"

if not exist "%LOG_DIR%" mkdir "%LOG_DIR%"

cd /d "%ROOT_DIR%"

if not exist "%ROOT_DIR%\node_modules" (
  npm install
)

start "Aurion Backend" /D "%ROOT_DIR%" cmd /c "python -m uvicorn apps.backend_orchestrator.app:app --host 127.0.0.1 --port 8000 > logs\dev\backend.log 2>&1"
start "Aurion Frontend" /D "%ROOT_DIR%" cmd /c "npm --workspace aurion-bim-frontend run dev -- --host 127.0.0.1 --port 5173 > logs\dev\frontend.log 2>&1"

echo Aurion local services starting.
echo Backend:  http://127.0.0.1:8000
echo Frontend: http://127.0.0.1:5173
echo Logs:     logs\dev

endlocal
