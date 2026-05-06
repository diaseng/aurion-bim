@echo off
setlocal

set ROOT=%~dp0
if "%ROOT%"=="" set ROOT=.

echo Iniciando Aurion BIM FULL STACK em FULL MODE...
echo Perfil: FULL ^| stack canonica completa para validacao profunda
echo Frontend: http://127.0.0.1:3000
echo Backend:  http://127.0.0.1:8000
echo Vesta:    http://127.0.0.1:7010
echo Supervisor: %ROOT%scripts\run_local_saas.ps1
echo Logs:     %ROOT%logs\runtime.*.log
echo Processos: %ROOT%logs\runtime.*.processes.json
echo Estado:   %ROOT%logs\runtime.*.state.json
echo Modulos esperados: SAFE + Jupiter, Netuno, Vulcano, Lares, Apolo, Minerva, Athena, Atlas, Chronos, Hermes, Gaia, Hephaestus
echo Hub canonico: http://localhost:3000?panel=hub
echo Aguardando todos os modulos responderem antes de abrir o browser...
echo AURION STARTING -^> http://localhost:3000?panel=hub

powershell.exe -ExecutionPolicy Bypass -File "%ROOT%scripts\run_local_saas.ps1" -Profile full %*

endlocal
