param(
  [string]$DeployName = "hf_demo"
)

$ErrorActionPreference = "Stop"

$Root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$FrontendDir = Join-Path $Root "frontend"
$DeployDir = Join-Path $Root "deploy\$DeployName"
$FrontendDist = Join-Path $FrontendDir "dist"
$DeployDist = Join-Path $DeployDir "dist"
$DeployDataDir = Join-Path $DeployDir "data"
$DeployDistDataDir = Join-Path $DeployDist "data"
$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)

if (-not (Test-Path $FrontendDir)) {
  throw "Frontend directory not found: $FrontendDir"
}

if (-not (Test-Path $DeployDir)) {
  throw "Deploy directory not found: $DeployDir"
}

$resolvedDeploy = (Resolve-Path $DeployDir).Path
if (-not $resolvedDeploy.StartsWith((Join-Path $Root "deploy"), [System.StringComparison]::OrdinalIgnoreCase)) {
  throw "Refusing to write outside deploy directory: $resolvedDeploy"
}

Push-Location $FrontendDir
try {
  $previousAppMode = $env:VITE_AURION_APP_MODE
  $previousPublicDemo = $env:VITE_AURION_PUBLIC_DEMO
  $env:VITE_AURION_APP_MODE = "demo"
  $env:VITE_AURION_PUBLIC_DEMO = "true"
  npm.cmd run build:demo
}
finally {
  if ($null -eq $previousAppMode) {
    Remove-Item Env:\VITE_AURION_APP_MODE -ErrorAction SilentlyContinue
  } else {
    $env:VITE_AURION_APP_MODE = $previousAppMode
  }
  if ($null -eq $previousPublicDemo) {
    Remove-Item Env:\VITE_AURION_PUBLIC_DEMO -ErrorAction SilentlyContinue
  } else {
    $env:VITE_AURION_PUBLIC_DEMO = $previousPublicDemo
  }
  Pop-Location
}

if (-not (Test-Path (Join-Path $FrontendDist "index.html"))) {
  throw "Frontend demo build did not produce index.html"
}

if (Test-Path $DeployDist) {
  $resolvedDist = (Resolve-Path $DeployDist).Path
  if (-not $resolvedDist.StartsWith($resolvedDeploy, [System.StringComparison]::OrdinalIgnoreCase)) {
    throw "Refusing to remove unexpected dist path: $resolvedDist"
  }
  Remove-Item -LiteralPath $resolvedDist -Recurse -Force
}

Copy-Item -LiteralPath $FrontendDist -Destination $DeployDist -Recurse -Force
Get-ChildItem -LiteralPath $DeployDist -Recurse -Filter "*.map" | Remove-Item -Force

$runtimeConfigPath = Join-Path $DeployDist "aurion-runtime-config.js"
$runtimeConfig = "window.__AURION_RUNTIME_CONFIG__ = Object.assign(window.__AURION_RUNTIME_CONFIG__ || {}, {apiBaseUrl:'', runtimeMode:'public_demo', appMode:'demo', desktopMode:false, disablePrivateApis:true, mockBackend:true, browserMockBackend:false});"
[System.IO.File]::WriteAllText($runtimeConfigPath, $runtimeConfig, $Utf8NoBom)

$CatalogPath = Join-Path $Root "catalog\catalog.json"
if (Test-Path $CatalogPath) {
  $catalog = Get-Content -Raw $CatalogPath | ConvertFrom-Json
  $vestaItems = @($catalog.items | Where-Object { $_.discipline -eq "vesta" } | Select-Object -First 8)
  $interiorItems = @($catalog.items | Where-Object { $_.discipline -eq "interior" -or $_.discipline -eq "lares" } | Select-Object -First 6)
  $naiadeItems = @($catalog.items | Where-Object { $_.discipline -eq "naiade" } | Select-Object -First 4)
  $realItems = @($vestaItems + $interiorItems + $naiadeItems)

  $hasInterior = @($realItems | Where-Object { $_.discipline -eq "interior" -or $_.discipline -eq "lares" }).Count -gt 0
  if (-not $hasInterior) {
    $realItems += [PSCustomObject]@{
      catalog_item_id = "demo-lares-sofa"
      asset_id = "demo-lares-sofa"
      display_name = "Sofa compacto"
      description = "Lares fallback item used when the public catalog has no interior family in the reduced slice."
      discipline = "interior"
      category = "furniture"
      family_id = "sofa_compact"
      family_type = "sofa_compact"
      proxy_type = "sofa"
      placeholder = $false
      generated_with = "product_fallback"
      dimensions_m = @{ length = 1.8; width = 1.8; depth = 0.9; height = 0.85 }
      profiles = @{}
      tags = @("lares", "interior", "furniture")
      lod = 200
      ifc_class = "IfcFurniture"
      default_parameters = @{ furniture_type = "sofa"; dimensions = @(1.8, 0.9, 0.85); material = "fabric" }
    }
  }

  $hasNaiade = @($realItems | Where-Object { $_.discipline -eq "naiade" }).Count -gt 0
  if (-not $hasNaiade) {
    $realItems += [PSCustomObject]@{
      catalog_item_id = "demo-naiade-pool"
      asset_id = "demo-naiade-pool"
      display_name = "Piscina retangular"
      description = "Naiade product fallback item used only when the public catalog has no Naiade family yet."
      discipline = "naiade"
      category = "pool"
      family_id = "naiade_pool"
      family_type = "rectangular_pool"
      placeholder = $false
      generated_with = "product_fallback"
      dimensions_m = @{ length = 8; width = 3; height = 1.4; depth = 1.4 }
      profiles = @{}
      tags = @("naiade", "pool", "product-fallback")
      lod = 200
      ifc_class = "IfcElementAssembly"
      default_parameters = @{ length_m = 8; width_m = 3; depth_m = 1.4; pool_type = "rectangular_pool" }
    }
  }

  if (-not (Test-Path $DeployDataDir)) {
    New-Item -ItemType Directory -Path $DeployDataDir | Out-Null
  }

  $demoCatalog = [PSCustomObject]@{
    registry_id = "aurion-bim-public-demo"
    source_catalog_id = $catalog.catalog_id
    generated_at = (Get-Date -Format o)
    app_mode = "demo"
    reduction_policy = "real catalog reduced by quantity; product fallback only when a public discipline has no real item yet"
    disciplines = @("vesta", "lares", "naiade", "saturno")
    items = $realItems
  }
  $demoCatalogJson = $demoCatalog | ConvertTo-Json -Depth 30
  [System.IO.File]::WriteAllText((Join-Path $DeployDataDir "demo_catalog.json"), $demoCatalogJson, $Utf8NoBom)
  if (-not (Test-Path $DeployDistDataDir)) {
    New-Item -ItemType Directory -Path $DeployDistDataDir | Out-Null
  }
  [System.IO.File]::WriteAllText((Join-Path $DeployDistDataDir "demo_catalog.json"), $demoCatalogJson, $Utf8NoBom)
}

Write-Host "HF demo build ready: $DeployDist"
