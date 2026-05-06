# Mercurio v1 test examples (PowerShell)
# Prerequisites: Make sure FastAPI app is running on http://localhost:8002

$BASE_URL = "http://localhost:8002"

Write-Host "=== Test 1: Health Check ===" -ForegroundColor Green
$response = Invoke-WebRequest -Uri "$BASE_URL/mercurio/health" -Method GET
Write-Host ($response.Content | ConvertFrom-Json | ConvertTo-Json)
Write-Host ""

Write-Host "=== Test 2: Get Capabilities ===" -ForegroundColor Green
$response = Invoke-WebRequest -Uri "$BASE_URL/mercurio/capabilities" -Method GET
Write-Host ($response.Content | ConvertFrom-Json | ConvertTo-Json)
Write-Host ""

Write-Host "=== Test 3: Create minimal IFC content ===" -ForegroundColor Green
$ifcContent = @"
ISO-10303-21;
HEADER;
FILE_DESCRIPTION(('IFC test'),2);
FILE_NAME('model','2026-03-04',('user'),(''),'Mercurio v1','');
FILE_SCHEMA(('IFC2X3'));
ENDSEC;
DATA;
#1 = IFCWALL('Wall-1',#0,#0,`$,'W1');
#2 = IFCSLAB('Slab-1',#0,#0,`$,'S1');
#3 = IFCDOOR('Door-1',#0,#0,`$,'D1');
#4 = IFCWINDOW('Window-1',#0,#0,`$,'W1');
ENDSEC;
END-ISO-10303-21;
"@

Write-Host "IFC Content prepared (4 entities: 1 wall, 1 slab, 1 door, 1 window)"
Write-Host ""

Write-Host "=== Test 4: Import IFC from raw text ===" -ForegroundColor Green
$response = Invoke-WebRequest -Uri "$BASE_URL/mercurio/import/ifc?filename=test_model.ifc" `
  -Method POST `
  -ContentType "text/plain" `
  -Body $ifcContent
$importData = $response.Content | ConvertFrom-Json
Write-Host ($importData | ConvertTo-Json)
$importId = $importData.import_id
Write-Host "Import ID: $importId" -ForegroundColor Yellow
Write-Host ""

if ($importId) {
  Write-Host "=== Test 5: Get import info ===" -ForegroundColor Green
  $response = Invoke-WebRequest -Uri "$BASE_URL/mercurio/imports/$importId" -Method GET
  Write-Host ($response.Content | ConvertFrom-Json | ConvertTo-Json -Depth 10)
  Write-Host ""

  Write-Host "=== Test 6: Get import manifest ===" -ForegroundColor Green
  $response = Invoke-WebRequest -Uri "$BASE_URL/mercurio/imports/$importId/manifest" -Method GET
  Write-Host ($response.Content | ConvertFrom-Json | ConvertTo-Json -Depth 10)
  Write-Host ""

  Write-Host "=== Test 7: Try to access non-existent import ===" -ForegroundColor Green
  try {
    $response = Invoke-WebRequest -Uri "$BASE_URL/mercurio/imports/nonexistent" -Method GET
  } catch {
    Write-Host "Expected 404: $($_.Exception.Message)" -ForegroundColor Yellow
  }
  Write-Host ""
}
