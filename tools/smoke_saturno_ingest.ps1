#!/usr/bin/env pwsh
# Smoke test for Saturno SINAPI endpoints
# Usage: .\tools\smoke_saturno_ingest.ps1

param (
    [string]$Uri = "http://127.0.0.1:8001"
)

if (-not $env:AURION_DATA_DIR) {
    Write-Error "AURION_DATA_DIR environment variable not set"
    exit 1
}

Write-Host "[SMOKE] Testing Saturno endpoints..." -ForegroundColor Cyan
Write-Host "Target: $Uri"
Write-Host "AURION_DATA_DIR: $env:AURION_DATA_DIR" -ForegroundColor Gray

Start-Sleep -Seconds 1

# Test 1: Health
Write-Host "`n[TEST] 1. Health check"
try {
    $resp = Invoke-WebRequest -Uri "$Uri/saturno/health" -UseBasicParsing
    if ($resp.StatusCode -eq 200) {
        $body = $resp.Content | ConvertFrom-Json
        if ($body.ok) {
            Write-Host "[OK] Health check passed" -ForegroundColor Green
        }
    }
} catch {
    Write-Host "[FAIL] Health check error: $_" -ForegroundColor Red
    exit 1
}

# Test 2: Capabilities
Write-Host "`n[TEST] 2. Capabilities"
try {
    $resp = Invoke-WebRequest -Uri "$Uri/saturno/capabilities" -UseBasicParsing
    if ($resp.StatusCode -eq 200) {
        $body = $resp.Content | ConvertFrom-Json
        Write-Host "[OK] Capabilities endpoint OK" -ForegroundColor Green
        Write-Host "Version: $($body.version)"
        Write-Host "Routes: $($body.routes.Count) available"
    }
} catch {
    Write-Host "[FAIL] Capabilities error: $_" -ForegroundColor Red
}

# Test 3: List months
Write-Host "`n[TEST] 3. List months"
try {
    $resp = Invoke-WebRequest -Uri "$Uri/saturno/sinapi/months" -UseBasicParsing
    if ($resp.StatusCode -eq 200) {
        $body = $resp.Content | ConvertFrom-Json
        Write-Host "[OK] Months available: $($body.months.Count)" -ForegroundColor Green
    }
} catch {
    Write-Host "[INFO] List months error: $_" -ForegroundColor Yellow
}

# Test 4: Search (will fail if no data)
Write-Host "`n[TEST] 4. Search endpoint"
try {
    $uri = "$Uri/saturno/sinapi/search?q=alvenaria&month=2026-01&uf=SP"
    $resp = Invoke-WebRequest -Uri $uri -UseBasicParsing
    if ($resp.StatusCode -eq 200) {
        $body = $resp.Content | ConvertFrom-Json
        Write-Host "[OK] Search works, found: $($body.count) items" -ForegroundColor Green
    }
} catch {
    Write-Host "[INFO] Search returned: $($_.Exception.Response.StatusCode)" -ForegroundColor Yellow
}

# Test 5: Budget estimate
Write-Host "`n[TEST] 5. Budget estimate"
try {
    $payload = @{
        month = "2026-01"
        uf = "SP"
        quantities = @{
            wall_area_m2 = 100.0
        }
        pricing_mode = "sinapi_prefer"
    } | ConvertTo-Json

    $resp = Invoke-WebRequest -Uri "$Uri/saturno/budget/estimate" `
        -Method Post `
        -ContentType "application/json" `
        -Body $payload `
        -UseBasicParsing

    if ($resp.StatusCode -eq 200) {
        $body = $resp.Content | ConvertFrom-Json
        Write-Host "[OK] Budget estimate OK, cost: R$ $($body.totals.direct_cost)" -ForegroundColor Green
    }
} catch {
    Write-Host "[INFO] Budget estimate error: $($_.Exception.Response.StatusCode)" -ForegroundColor Yellow
}

Write-Host "`n[SMOKE] Test suite complete!" -ForegroundColor Cyan
