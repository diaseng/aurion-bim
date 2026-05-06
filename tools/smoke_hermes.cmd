@echo off
REM Smoke test for Hermes engine
echo Testing Hermes engine on http://127.0.0.1:7060
curl http://127.0.0.1:7060/hermes/health
echo.
curl http://127.0.0.1:7060/hermes/capabilities
pause
