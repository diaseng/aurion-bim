# Saturno v1 test examples (PowerShell)
# Prerequisites: Make sure FastAPI app is running on http://localhost:8001

$BASE_URL = "http://localhost:8001"

Write-Host "=== Test 1: Health Check ===" -ForegroundColor Green
Invoke-WebRequest -Uri "$BASE_URL/saturno/health" -Method GET | ConvertTo-Json
Write-Host ""

Write-Host "=== Test 2: Get Capabilities ===" -ForegroundColor Green
Invoke-WebRequest -Uri "$BASE_URL/saturno/capabilities" -Method GET | ConvertTo-Json
Write-Host ""

Write-Host "=== Test 3: Get Pricebook ===" -ForegroundColor Green
Invoke-WebRequest -Uri "$BASE_URL/saturno/pricebook" -Method GET | ConvertTo-Json
Write-Host ""

Write-Host "=== Test 4: Estimate from scene_spec ===" -ForegroundColor Green
$body4 = @{
    scene_spec = @{
        walls = @(
            @{id = "W1"; x1 = 0; y1 = 0; x2 = 10; y2 = 0; height_m = 3.0},
            @{id = "W2"; x1 = 10; y1 = 0; x2 = 10; y2 = 8; height_m = 3.0}
        )
        slabs = @(
            @{id = "S1"; polygon = @(@(0, 0), @(10, 0), @(10, 8), @(0, 8))}
        )
        doors = @(
            @{id = "D1"; wall_id = "W1"; level_id = "L1"}
        )
        windows = @(
            @{id = "WIN1"; wall_id = "W1"; level_id = "L1"}
        )
    }
} | ConvertTo-Json -Depth 10

Invoke-WebRequest -Uri "$BASE_URL/saturno/estimate/from_scene_spec" -Method POST -ContentType "application/json" -Body $body4 | ConvertTo-Json -Depth 10
Write-Host ""

Write-Host "=== Test 5: Estimate from IFC ===" -ForegroundColor Green
$body5 = @{
    ifc_content = "IfcWall`nIfcWall`nIfcSlab`nIfcDoor`nIfcDoor`nIfcWindow"
} | ConvertTo-Json

Invoke-WebRequest -Uri "$BASE_URL/saturno/estimate/from_ifc" -Method POST -ContentType "application/json" -Body $body5 | ConvertTo-Json -Depth 10
Write-Host ""

Write-Host "=== Test 6: Estimate from IFC with URL ===" -ForegroundColor Green
$body6 = @{
    ifc_url = "https://example.com/model.ifc"
} | ConvertTo-Json

Invoke-WebRequest -Uri "$BASE_URL/saturno/estimate/from_ifc" -Method POST -ContentType "application/json" -Body $body6 | ConvertTo-Json -Depth 10
Write-Host ""
