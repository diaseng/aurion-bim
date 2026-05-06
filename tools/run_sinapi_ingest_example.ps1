# Quick Start: Run SINAPI Ingestion
# PowerShell Script
# 
# Prerequisites:
# 1. Python 3.8+ installed
# 2. pip install pandas openpyxl PyPDF2
# 3. AURION_DATA_DIR environment variable set (or use default)
# 4. sinapi/ folder exists with XLSX files in sinapi/SINAPI-2026-01-formato-xlsx/

Write-Host "=============================================="
Write-Host "SINAPI Ingestion Tool - Quick Start" -ForegroundColor Green
Write-Host "=============================================="
Write-Host ""

# Set AURION_DATA_DIR if not already set
if (-not $env:AURION_DATA_DIR) {
    Write-Host "AURION_DATA_DIR not set, using default (aurion_data/)"
    $env:AURION_DATA_DIR = "$PSScriptRoot\..\..\aurion_data"
}

Write-Host "AURION_DATA_DIR=$env:AURION_DATA_DIR"
Write-Host ""

# Check Python
try {
    $pythonVersion = & python --version 2>&1
    Write-Host "Found: $pythonVersion"
} catch {
    Write-Host "ERROR: Python not found" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "Step 1: Install dependencies"
Write-Host "Running: pip install pandas openpyxl PyPDF2"
& pip install -q pandas openpyxl PyPDF2
Write-Host "Dependencies installed (or already present)" -ForegroundColor Green
Write-Host ""

Write-Host "Step 2: Run SINAPI ingestion for current month"
Write-Host "Running: python tools/sinapi_ingest.py --month auto"
& python tools/sinapi_ingest.py --month auto

if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Ingestion failed with exit code $LASTEXITCODE" -ForegroundColor Red
    exit $LASTEXITCODE
}

Write-Host "" 
Write-Host "Step 3: Check reports" -ForegroundColor Green

$currentMonth = Get-Date -Format "yyyy-MM"
$reportDir = "$env:AURION_DATA_DIR\sinapi\reports\$currentMonth"

Write-Host "Recent reports should be in: $reportDir"
Write-Host ""

Write-Host "Step 4: View summary" -ForegroundColor Green
$reportMdPath = "$reportDir\report.md"
if (Test-Path $reportMdPath) {
    Get-Content $reportMdPath
} else {
    Write-Host "(Report file not found, check logs above)" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "=============================================="
Write-Host "Ingestion complete!" -ForegroundColor Green
Write-Host "=============================================="
Write-Host ""
Write-Host "Next steps:"
Write-Host "- Review report.json for machine-readable summary"
Write-Host "- Check sample_queries.sql for Saturno integration examples"
Write-Host "- Verify sinapi.sqlite was created in db/"
Write-Host ""
