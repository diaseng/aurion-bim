@echo off
setlocal

set ROOT=%~dp0
if "%ROOT%"=="" set ROOT=.

echo Iniciando Aurion BIM em SAFE MODE...
echo Perfil: SAFE ^| foco em runtime resiliente local
echo Workspace: %ROOT%
echo Frontend: http://127.0.0.1:3000
echo Backend:  http://127.0.0.1:8000
echo Vesta:    http://127.0.0.1:7010
echo Supervisor: %ROOT%scripts\run_local_saas.ps1
echo Logs:     %ROOT%logs\runtime.*.log
echo Processos: %ROOT%logs\runtime.*.processes.json
echo Estado:   %ROOT%logs\runtime.*.state.json
echo Modulos esperados: Vesta, Topos, Flora, Naiade, Stadium, Saturno, Mercurio + core/proxy
echo Hub canonico: http://localhost:3000?panel=hub
echo Status: backend + frontend serao inicializados e monitorados pelo supervisor
echo Aguardando health checks e abertura automatica do browser...
echo AURION STARTING -^> http://localhost:3000?panel=hub
powershell.exe -ExecutionPolicy Bypass -File "%ROOT%scripts\run_local_saas.ps1" -Profile safe %*

endlocal
