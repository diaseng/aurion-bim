$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$frontendDir = Join-Path $root "frontend"
$reportJson = Join-Path $root "docs\\reports\\professional_shell_browser_smoke.json"
$reportPng = Join-Path $root "docs\\reports\\professional_shell_browser_smoke.png"
$smokeScript = Join-Path $frontendDir "scripts\\professionalShellSmoke.mjs"
$frontendStdout = Join-Path $env:TEMP "aurion_frontend_shell_smoke.out.log"
$frontendStderr = Join-Path $env:TEMP "aurion_frontend_shell_smoke.err.log"

$server = Start-Process `
  -FilePath "npm.cmd" `
  -ArgumentList "run", "dev", "--", "--host", "127.0.0.1", "--port", "3100" `
  -WorkingDirectory $frontendDir `
  -RedirectStandardOutput $frontendStdout `
  -RedirectStandardError $frontendStderr `
  -PassThru

try {
  $ready = $false
  for ($i = 0; $i -lt 60; $i++) {
    try {
      $response = Invoke-WebRequest -Uri "http://127.0.0.1:3100/" -UseBasicParsing -TimeoutSec 2
      if ($response.StatusCode -eq 200) {
        $ready = $true
        break
      }
    } catch {
    }
    Start-Sleep -Seconds 1
  }

  if (-not $ready) {
    throw "frontend dev server did not become ready on http://127.0.0.1:3100"
  }

  Push-Location $frontendDir
  try {
    node $smokeScript $reportJson $reportPng "http://127.0.0.1:3100/"
  } finally {
    Pop-Location
  }
} finally {
  if ($server -and -not $server.HasExited) {
    Stop-Process -Id $server.Id -Force
  }
}

Get-Content $reportJson
