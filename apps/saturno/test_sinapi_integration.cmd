@echo off
setlocal

set "SCRIPT_DIR=%~dp0"
for %%I in ("%SCRIPT_DIR%..\..") do set "AURION_DIR=%%~fI"

echo.
echo ==============================================================
echo SATURNO + SINAPI INTEGRATION TEST
echo ==============================================================
echo.
echo Current directory: %cd%
echo AURION_DIR: %AURION_DIR%
echo.

if exist "%AURION_DIR%\aurion_data\sinapi\db\sinapi.sqlite" (
    echo [OK] SINAPI database found
    sqlite3 "%AURION_DIR%\aurion_data\sinapi\db\sinapi.sqlite" "SELECT COUNT(*) as price_count FROM sinapi_prices LIMIT 1;"
) else (
    echo [WARNING] SINAPI database not found
    echo Run: python tools\sinapi_ingest.py --month auto
)

echo.
echo ==============================================================
echo Running Smoke Tests
echo ==============================================================
echo.

cd /d "%AURION_DIR%"
python tests\test_saturno_sinapi_smoke_local.py

echo.
echo ==============================================================
echo Setup Instructions
echo ==============================================================
echo.
echo 1. Start Vesta:
echo    cd apps\vesta
echo    set AURION_DATA_DIR=..\..\aurion_data
echo    python -m uvicorn engine_vesta_app:app --host 127.0.0.1 --port 7010
echo.
echo 2. Start Saturno:
echo    cd apps\saturno
echo    set AURION_DATA_DIR=..\..\aurion_data
echo    python -m uvicorn engine_saturno_app:app --host 127.0.0.1 --port 8001
echo.
echo 3. Test endpoints:
echo    curl http://127.0.0.1:8001/saturno/capabilities
echo    curl http://127.0.0.1:8001/saturno/sinapi/price?month=2026-01^&uf=SP^&code=SINAPI_001
echo.

endlocal
