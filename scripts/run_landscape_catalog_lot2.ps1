$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$python = if ($env:PYTHON_EXE) { $env:PYTHON_EXE } else { "python" }
$manifest = Join-Path $root "catalog\\flora\\landscape_lot2_manifest.json"
$outputRoot = Join-Path $root "catalog\\generated_assets\\flora\\landscape_lot2"
$registryPath = Join-Path $root "catalog\\assets\\landscape_lot2_registry.json"

& $python `
  (Join-Path $root "tools\\blender\\generate_landscape_catalog_pilot.py") `
  --manifest $manifest `
  --output-root $outputRoot `
  --registry-path $registryPath
