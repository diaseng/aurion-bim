@echo off
REM Smoke test for Gaia engine
echo Testing Gaia engine on http://127.0.0.1:7040
curl http://127.0.0.1:7040/gaia/health
echo.
curl http://127.0.0.1:7040/gaia/capabilities
pause
