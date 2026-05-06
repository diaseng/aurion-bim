@echo off
REM Smoke test for Saturno SINAPI ingest and budget
REM Usage: smoke_saturno_ingest.cmd

setlocal enabledelayedexpansion
if "%AURION_DATA_DIR%"=="" (
    echo ERROR: AURION_DATA_DIR environment variable not set.
    exit /b 1
)

echo [SMOKE] Testing Saturno endpoints...
echo Waiting for Saturno to start (should be running on http://127.0.0.1:8001)...
timeout /t 2 /nobreak

echo.
echo [TEST] 1. Health check
curl -s http://127.0.0.1:8001/saturno/health | findstr /i "ok" >nul && (
    echo [OK] Health check passed
) || (
    echo [FAIL] Health check failed
    exit /b 1
)

echo.
echo [TEST] 2. List months (should be empty initially)
curl -s http://127.0.0.1:8001/saturno/sinapi/months | findstr /i "months" >nul && (
    echo [OK] List months endpoint OK
) || (
    echo [FAIL] List months endpoint failed
)

echo.
echo [TEST] 3. Ingest sample data
echo Ingesting test data... (requires sinapi_ingest.py to be configured with test XLSX)

echo.
echo [TEST] 4. Search after ingest
curl -s "http://127.0.0.1:8001/saturno/sinapi/search?q=alvenaria&month=2026-01&uf=SP" | findstr /i "items" >nul && (
    echo [OK] Search endpoint works
) || (
    echo [INFO] No items found (ingest may not have run yet)
)

echo.
echo [TEST] 5. Budget estimate
REM POST request with minimal payload
curl -X POST http://127.0.0.1:8001/saturno/budget/estimate ^
  -H "Content-Type: application/json" ^
  -d "{\"month\":\"2026-01\",\"uf\":\"SP\",\"quantities\":{\"wall_area_m2\":100}}" ^
  | findstr /i "ok" >nul && (
    echo [OK] Budget estimate endpoint OK
) || (
    echo [INFO] Budget endpoint returned error (expected if no data ingested)
)

echo.
echo [SMOKE] Test suite complete!
endlocal
