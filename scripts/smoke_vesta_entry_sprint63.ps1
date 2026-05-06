$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$frontendDir = Join-Path $root "frontend"
$reportJson = Join-Path $root "docs\\reports\\vesta_entry_smoke_sprint63.json"
$reportPng = Join-Path $root "docs\\reports\\vesta_entry_smoke_sprint63.png"
$smokeScript = Join-Path $frontendDir "scripts\\vestaEntrySmoke.mjs"
$python = if ($env:PYTHON_EXE) { $env:PYTHON_EXE } else { "python" }
$dataDir = if ($env:AURION_DATA_DIR) { $env:AURION_DATA_DIR } else { Join-Path $root "aurion_data" }
$pythonPath = "$root;$root\\libs;$root\\apps\\saturno"
$frontendEnvPath = Join-Path $frontendDir ".env.local"
$frontendEnvBackup = Join-Path $env:TEMP "aurion_frontend_sprint63_envlocal.backup"
$restoreFrontendEnv = $false
$ports = @{
  orchestrator = 17006
  core = 17080
  catalog = 17081
  vesta = 17010
  topos = 17020
  flora = 17030
  naiade = 17031
  stadium = 17032
  saturno = 18001
  gateway = 18000
  frontend = 43100
}

$processes = @()

function Start-AurionService {
  param(
    [Parameter(Mandatory = $true)][string]$Name,
    [Parameter(Mandatory = $true)][string]$Command,
    [Parameter(Mandatory = $true)][int]$Port,
    [string]$WorkingDirectory = $root
  )

  $stdout = Join-Path $env:TEMP "aurion_$Name`_sprint63.out.log"
  $stderr = Join-Path $env:TEMP "aurion_$Name`_sprint63.err.log"
  $psCommand = "Set-Location '$WorkingDirectory'; `$env:AURION_DATA_DIR='$dataDir'; `$env:PYTHONPATH='$pythonPath'; $Command"
  $process = Start-Process `
    -FilePath "powershell.exe" `
    -ArgumentList @("-NoProfile", "-Command", $psCommand) `
    -WorkingDirectory $WorkingDirectory `
    -RedirectStandardOutput $stdout `
    -RedirectStandardError $stderr `
    -PassThru

  $script:processes += [PSCustomObject]@{
    Name = $Name
    Port = $Port
    Process = $process
    Stdout = $stdout
    Stderr = $stderr
  }
}

function Wait-HttpReady {
  param(
    [Parameter(Mandatory = $true)][string]$Url,
    [int]$Attempts = 90
  )

  for ($i = 0; $i -lt $Attempts; $i++) {
    try {
      $response = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 2
      if ($response.StatusCode -ge 200 -and $response.StatusCode -lt 500) {
        return
      }
    } catch {
    }
    Start-Sleep -Seconds 1
  }

  throw "service did not become ready at $Url"
}

function Stop-PortListeners {
  param(
    [Parameter(Mandatory = $true)][int[]]$Ports
  )

  foreach ($port in $Ports) {
    $listeners = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue |
      Select-Object -ExpandProperty OwningProcess -Unique
    foreach ($listenerPid in $listeners) {
      if ($listenerPid -and $listenerPid -ne $PID) {
        try {
          Stop-Process -Id $listenerPid -Force -ErrorAction Stop
        } catch {
        }
      }
    }
  }
}

function Stop-AllProcesses {
  foreach ($entry in $processes) {
    if ($entry.Process -and -not $entry.Process.HasExited) {
      Stop-Process -Id $entry.Process.Id -Force
    }
  }
}

try {
  Stop-PortListeners -Ports @(
    $ports.orchestrator,
    $ports.core,
    $ports.catalog,
    $ports.vesta,
    $ports.topos,
    $ports.flora,
    $ports.naiade,
    $ports.stadium,
    $ports.saturno,
    $ports.gateway,
    $ports.frontend
  )

  if (Test-Path $frontendEnvPath) {
    Copy-Item $frontendEnvPath $frontendEnvBackup -Force
    $restoreFrontendEnv = $true
  }
  Set-Content -Path $frontendEnvPath -Value "VITE_API_BASE_URL=/__api`n" -Encoding ascii

  Start-AurionService -Name "orchestrator_sprint63" -Port $ports.orchestrator -Command "$python -m uvicorn apps.backend_orchestrator.app:app --host 127.0.0.1 --port $($ports.orchestrator)"
  Start-AurionService -Name "core_sprint63" -Port $ports.core -Command "$python -m uvicorn apps.core.core_app:app --host 127.0.0.1 --port $($ports.core)"
  Start-AurionService -Name "catalog_sprint63" -Port $ports.catalog -Command "$python -m uvicorn apps.catalog.catalog_app:app --host 127.0.0.1 --port $($ports.catalog)"
  Start-AurionService -Name "vesta_sprint63" -Port $ports.vesta -Command "$python -m uvicorn apps.vesta.engine_vesta_app:app --host 127.0.0.1 --port $($ports.vesta)"
  Start-AurionService -Name "topos_sprint63" -Port $ports.topos -Command "$python -m uvicorn apps.topos.engine_topos_app:app --host 127.0.0.1 --port $($ports.topos)"
  Start-AurionService -Name "flora_sprint63" -Port $ports.flora -Command "$python -m uvicorn apps.flora.engine_flora_app:app --host 127.0.0.1 --port $($ports.flora)"
  Start-AurionService -Name "naiade_sprint63" -Port $ports.naiade -Command "$python -m uvicorn apps.naiade.engine_naiade_app:app --host 127.0.0.1 --port $($ports.naiade)"
  Start-AurionService -Name "stadium_sprint63" -Port $ports.stadium -Command "$python -m uvicorn apps.stadium.engine_stadium_app:app --host 127.0.0.1 --port $($ports.stadium)"
  Start-AurionService -Name "saturno_sprint63" -Port $ports.saturno -Command "$python -m uvicorn apps.saturno.engine_saturno_app:app --host 127.0.0.1 --port $($ports.saturno)"
  Start-AurionService -Name "gateway_sprint63" -Port $ports.gateway -Command "`$env:AURION_SMOKE_ORCHESTRATOR_BASE='http://127.0.0.1:$($ports.orchestrator)'; `$env:AURION_SMOKE_CORE_BASE='http://127.0.0.1:$($ports.core)'; `$env:AURION_SMOKE_CATALOG_BASE='http://127.0.0.1:$($ports.catalog)'; `$env:AURION_SMOKE_VESTA_BASE='http://127.0.0.1:$($ports.vesta)'; `$env:AURION_SMOKE_TOPOS_BASE='http://127.0.0.1:$($ports.topos)'; `$env:AURION_SMOKE_FLORA_BASE='http://127.0.0.1:$($ports.flora)'; `$env:AURION_SMOKE_NAIADE_BASE='http://127.0.0.1:$($ports.naiade)'; `$env:AURION_SMOKE_STADIUM_BASE='http://127.0.0.1:$($ports.stadium)'; `$env:AURION_SMOKE_SATURNO_BASE='http://127.0.0.1:$($ports.saturno)'; $python -m uvicorn scripts.professional_shell_backend_gateway:app --host 127.0.0.1 --port $($ports.gateway)"

  Wait-HttpReady -Url "http://127.0.0.1:$($ports.orchestrator)/projects"
  Wait-HttpReady -Url "http://127.0.0.1:$($ports.vesta)/vesta/health"
  Wait-HttpReady -Url "http://127.0.0.1:$($ports.gateway)/health"

  $frontendStdout = Join-Path $env:TEMP "aurion_frontend_sprint63.out.log"
  $frontendStderr = Join-Path $env:TEMP "aurion_frontend_sprint63.err.log"
  $frontendCommand = "/c set AURION_DEV_PROXY_TARGET=http://127.0.0.1:$($ports.gateway)&& npm.cmd run dev -- --host 127.0.0.1 --port $($ports.frontend)"
  $frontend = Start-Process `
    -FilePath "cmd.exe" `
    -ArgumentList $frontendCommand `
    -WorkingDirectory $frontendDir `
    -RedirectStandardOutput $frontendStdout `
    -RedirectStandardError $frontendStderr `
    -PassThru

  $processes += [PSCustomObject]@{
    Name = "frontend_sprint63"
    Port = $ports.frontend
    Process = $frontend
    Stdout = $frontendStdout
    Stderr = $frontendStderr
  }

  Wait-HttpReady -Url "http://127.0.0.1:$($ports.frontend)/"

  Push-Location $frontendDir
  try {
    node $smokeScript $reportJson $reportPng "http://127.0.0.1:$($ports.frontend)/"
  } finally {
    Pop-Location
  }
} finally {
  Stop-AllProcesses
  if ($restoreFrontendEnv -and (Test-Path $frontendEnvBackup)) {
    Move-Item -Path $frontendEnvBackup -Destination $frontendEnvPath -Force
  } elseif (Test-Path $frontendEnvPath) {
    Remove-Item $frontendEnvPath -Force
  }
}

Get-Content $reportJson
