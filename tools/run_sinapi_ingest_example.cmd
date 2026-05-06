:: Quick Start: Run SINAPI Ingestion
:: Windows Batch Script
:: 
:: Prerequisites:
:: 1. Python 3.8+ installed
:: 2. pip install pandas openpyxl PyPDF2
:: 3. AURION_DATA_DIR environment variable set (or use default)
:: 4. sinapi/ folder exists with XLSX files in sinapi/SINAPI-2026-01-formato-xlsx/

@echo off
echo ==============================================
echo SINAPI Ingestion Tool - Quick Start
echo ==============================================
echo.

REM Set AURION_DATA_DIR if not already set
if not defined AURION_DATA_DIR (
    echo AURION_DATA_DIR not set, using default (aurion_data/)
    set AURION_DATA_DIR=%CD%\aurion_data
)

echo AURION_DATA_DIR=%AURION_DATA_DIR%
echo.

REM Check Python
python --version > nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not found
    exit /b 1
)

echo Step 1: Install dependencies
pip install -q pandas openpyxl PyPDF2
echo Dependencies installed (or already present)
echo.

echo Step 2: Run SINAPI ingestion for current month
python tools/sinapi_ingest.py --month auto
echo.

if errorlevel 1 (
    echo ERROR: Ingestion failed
    exit /b 1
)

echo Step 3: Check reports
set YEAR=%DATE:~10,4%
set MONTH=%DATE:~4,2%
echo Recent reports should be in: %AURION_DATA_DIR%\sinapi\reports\%YEAR%-%MONTH%\
echo.

echo Step 4: View summary
if exist "%AURION_DATA_DIR%\sinapi\reports\%YEAR%-%MONTH%\report.md" (
    type "%AURION_DATA_DIR%\sinapi\reports\%YEAR%-%MONTH%\report.md"
) else (
    echo (Report file not found, check logs above)
)

echo.
echo ==============================================
echo Ingestion complete!
echo ==============================================
echo.
echo Next steps:
echo - Review report.json for machine-readable summary
echo - Check sample_queries.sql for Saturno integration examples
echo - Verify sinapi.sqlite was created in db/
echo.
