@echo off
REM SINAPI Full Ingest Smoke Test
REM Tests the complete composition-based SINAPI ingest pipeline

setlocal enabledelayedexpansion

echo.
echo ========================================
echo SINAPI Full Ingest Smoke Test
echo ========================================
echo.

REM Check Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python not found in PATH
    exit /b 1
)

REM Determine project root
set SCRIPT_DIR=%~dp0
set PROJECT_ROOT=%SCRIPT_DIR:~0,-6%

echo Project Root: %PROJECT_ROOT%
echo.

REM Test 1: Run minimal ingest test
echo Test 1: Running minimal ingest test...
cd /d %PROJECT_ROOT%
python -m pytest tests\test_sinapi_full_ingest_minimal.py -v --tb=short
if %errorlevel% neq 0 (
    echo ERROR: Minimal ingest test failed
    exit /b 1
)
echo PASS: Minimal ingest test
echo.

REM Test 2: Run cost compute API test
echo Test 2: Running cost compute API test...
python -m pytest tests\test_saturno_cost_compute_api.py -v --tb=short
if %errorlevel% neq 0 (
    echo ERROR: Cost compute API test failed
    exit /b 1
)
echo PASS: Cost compute API test
echo.

REM Test 3: Run budget estimation test
echo Test 3: Running budget estimation with compositions test...
python -m pytest tests\test_saturno_budget_estimate_compositions.py -v --tb=short
if %errorlevel% neq 0 (
    echo ERROR: Budget estimation test failed
    exit /b 1
)
echo PASS: Budget estimation test
echo.

echo ========================================
echo All SINAPI Full Ingest Tests PASSED
echo ========================================
echo.

pause
exit /b 0
