@echo off
setlocal EnableExtensions
chcp 65001 >nul
set "ROOT=%~dp0"
set "ROOT=%ROOT:~0,-1%"
pushd "%ROOT%" >nul
python -m uvicorn apps.backend_orchestrator.app:app --host 0.0.0.0 --port 8000
popd >nul
