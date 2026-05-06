# Vesta from_mercurio_import endpoint test (PowerShell)
# Prerequisites: Mercurio import already exists

$BASE_URL = "http://localhost:8000"
$MERCURIO_URL = "http://localhost:8002"

# Step 1: First, create a test IFC import with Mercurio
Write-Host "=== Step 1: Create test IFC import with Mercurio ===" -ForegroundColor Green

$ifcContent = @"
ISO-10303-21;
HEADER;
FILE_DESCRIPTION(('IFC test'),2);
FILE_NAME('test_model','2026-03-04',('user'),(''),'VestaTest','');
FILE_SCHEMA(('IFC2X3'));
ENDSEC;
DATA;
#1 = IFCWALL('Wall-1',#0,#0,`$,'W1');
#2 = IFCWALL('Wall-2',#0,#0,`$,'W2');
#3 = IFCSLAB('Slab-1',#0,#0,`$,'S1');
#4 = IFCDOOR('Door-1',#0,#0,`$,'D1');
#5 = IFCWINDOW('Window-1',#0,#0,`$,'WIN1');
ENDSEC;
END-ISO-10303-21;
"@

$importResponse = Invoke-WebRequest -Uri "$MERCURIO_URL/mercurio/import/ifc?filename=test_scene.ifc" `
  -Method POST `
  -ContentType "text/plain" `
  -Body $ifcContent

$importData = $importResponse.Content | ConvertFrom-Json
$importId = $importData.import_id
Write-Host "Created import: $importId" -ForegroundColor Yellow
Write-Host ($importData | ConvertTo-Json)
Write-Host ""

# Step 2: Build scene from Mercurio import
Write-Host "=== Step 2: Build scene from Mercurio import ===" -ForegroundColor Green

$buildSceneBody = @{
  import_id = $importId
  level_id = "L1"
} | ConvertTo-Json

$buildResponse = Invoke-WebRequest -Uri "$BASE_URL/vesta/scene/from_mercurio_import" `
  -Method POST `
  -ContentType "application/json" `
  -Body $buildSceneBody

$buildData = $buildResponse.Content | ConvertFrom-Json
Write-Host ($buildData | ConvertTo-Json -Depth 5)
Write-Host ""

# Step 3: Verify created elements
Write-Host "=== Step 3: Verify created walls ===" -ForegroundColor Green
$wallsResponse = Invoke-WebRequest -Uri "$BASE_URL/vesta/walls" -Method GET
$wallsData = $wallsResponse.Content | ConvertFrom-Json
Write-Host "Total walls: $($wallsData.count)"
$wallsData.items | Select-Object id, level_id, @{N='length_m'; E={[math]::Sqrt(([double]$_.x2-[double]$_.x1)**2+([double]$_.y2-[double]$_.y1)**2)}} | Format-Table
Write-Host ""

Write-Host "=== Step 4: Verify created slabs ===" -ForegroundColor Green
$slabsResponse = Invoke-WebRequest -Uri "$BASE_URL/vesta/slabs" -Method GET
$slabsData = $slabsResponse.Content | ConvertFrom-Json
Write-Host "Total slabs: $($slabsData.count)"
$slabsData.items | Select-Object id, level_id, thickness_m | Format-Table
Write-Host ""

Write-Host "=== Step 5: Verify created doors ===" -ForegroundColor Green
$doorsResponse = Invoke-WebRequest -Uri "$BASE_URL/vesta/doors" -Method GET
$doorsData = $doorsResponse.Content | ConvertFrom-Json
Write-Host "Total doors: $($doorsData.count)"
$doorsData.items | Select-Object id, wall_id, offset_m, width_m | Format-Table
Write-Host ""

Write-Host "=== Step 6: Verify created windows ===" -ForegroundColor Green
$windowsResponse = Invoke-WebRequest -Uri "$BASE_URL/vesta/windows" -Method GET
$windowsData = $windowsResponse.Content | ConvertFrom-Json
Write-Host "Total windows: $($windowsData.count)"
$windowsData.items | Select-Object id, wall_id, offset_m, width_m, height_m | Format-Table
Write-Host ""

# Step 7: Verify scene summary
Write-Host "=== Step 7: Scene summary ===" -ForegroundColor Green
$summaryResponse = Invoke-WebRequest -Uri "$BASE_URL/vesta/scene/summary" -Method GET
$summaryData = $summaryResponse.Content | ConvertFrom-Json
Write-Host ($summaryData | ConvertTo-Json -Depth 10)
