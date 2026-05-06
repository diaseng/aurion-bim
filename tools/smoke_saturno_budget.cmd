@echo off
REM Smoke test for Saturno budget estimation with sample data
REM Usage: smoke_saturno_budget.cmd

setlocal enabledelayedexpansion
if "%AURION_DATA_DIR%"=="" (
    echo ERROR: AURION_DATA_DIR environment variable not set.
    exit /b 1
)

echo [SMOKE] Saturno Budget Estimation Test
echo Target: http://127.0.0.1:8001

REM Test 1: Simple budget
echo.
echo [TEST] 1. Simple budget with wall area
curl -X POST http://127.0.0.1:8001/saturno/budget/estimate ^
  -H "Content-Type: application/json" ^
  -d "{\"month\":\"2026-01\",\"uf\":\"SP\",\"quantities\":{\"wall_area_m2\":100.0}}" ^
  > budget_response_1.json 2>nul
echo Done. Response saved to budget_response_1.json

REM Test 2: Complex budget
echo.
echo [TEST] 2. Complex budget with multiple quantities
curl -X POST http://127.0.0.1:8001/saturno/budget/estimate ^
  -H "Content-Type: application/json" ^
  -d "{\"month\":\"2026-01\",\"uf\":\"SP\",\"quantities\":{\"wall_area_m2\":150,\"slab_area_m2\":80,\"door_count\":5,\"window_count\":10}}" ^
  > budget_response_2.json 2>nul
echo Done. Response saved to budget_response_2.json

REM Test 3: With overrides
echo.
echo [TEST] 3. Budget with price overrides
curl -X POST http://127.0.0.1:8001/saturno/budget/estimate ^
  -H "Content-Type: application/json" ^
  -d "{\"month\":\"2026-01\",\"uf\":\"SP\",\"quantities\":{\"wall_area_m2\":50},\"overrides\":{\"WALL_001\":{\"price\":80}}}" ^
  > budget_response_3.json 2>nul
echo Done. Response saved to budget_response_3.json

echo.
echo [SMOKE] Budget tests complete. Check *.json files for responses.
endlocal
