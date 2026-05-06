@echo off
REM Smoke test for Chronos engine
echo Testing Chronos engine on http://127.0.0.1:7070
curl http://127.0.0.1:7070/chronos/health
echo.
curl http://127.0.0.1:7070/chronos/capabilities
pause
