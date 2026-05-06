@echo off
setlocal
set "PORT=%1"
set "APP=%2"
if "%PORT%"=="" goto usage
if "%APP%"=="" goto usage
echo [INFO] Starting %APP% on port %PORT%
python -m uvicorn %APP% --host 127.0.0.1 --port %PORT%
exit /b 0
:usage
echo Usage: run_engine.cmd 7011 engines.vesta.app:app
exit /b 2
