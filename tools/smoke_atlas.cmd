@echo off
REM Smoke test for Atlas engine
echo Testing Atlas engine on http://127.0.0.1:7050
curl http://127.0.0.1:7050/atlas/health
echo.
curl http://127.0.0.1:7050/atlas/capabilities
pause
