param(
  [ValidateSet('safe', 'canonical', 'full')]
  [string]$Profile = 'safe',
  [ValidateSet('dev', 'static')]
  [string]$FrontendMode = 'dev',
  [int]$HealthTimeoutSeconds = 45,
  [switch]$NoBrowser,
  [switch]$DryRun
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Python = if ($env:PYTHON_EXE) { $env:PYTHON_EXE } else { "python" }
$FrontendDir = Join-Path $Root "frontend"
$LogsDir = Join-Path $Root "logs"
$RunStamp = "{0}_{1}" -f $Profile, (Get-Date -Format "yyyyMMdd_HHmmss_fff")
$RuntimeLog = Join-Path $LogsDir "runtime.$RunStamp.log"
$RuntimeProcesses = Join-Path $LogsDir "runtime.$RunStamp.processes.json"
$RuntimeState = Join-Path $LogsDir "runtime.$RunStamp.state.json"
$env:AURION_DATA_DIR = if ($env:AURION_DATA_DIR) { $env:AURION_DATA_DIR } else { Join-Path $Root "aurion_data" }
$env:VESTA_URL = if ($env:VESTA_URL) { $env:VESTA_URL } else { "http://127.0.0.1:7010" }
$env:AURION_DEV_PROXY_TARGET = if ($env:AURION_DEV_PROXY_TARGET) { $env:AURION_DEV_PROXY_TARGET } else { if ($Profile -eq "full") { "http://127.0.0.1:7005" } else { "http://127.0.0.1:8000" } }
$env:AURION_FRONTEND_MODE = $FrontendMode
$env:PYTHONPATH = "$Root;$Root\\libs;$Root\\apps\\saturno"
$FrontendUrl = "http://localhost:3000"
$HubUrl = "${FrontendUrl}?panel=hub"
$AdminUrl = "${FrontendUrl}?panel=admin"

function Get-ServiceRole {
  param([string]$Name)

  switch ($Name) {
    "frontend" { return "frontend" }
    "backend" { return "platform" }
    "core" { return "platform" }
    "catalog" { return "platform" }
    "orchestrator" { return "platform" }
    default { return "module" }
  }
}

function Assert-Dependency {
  param(
    [string]$CommandName,
    [string]$FriendlyName
  )

  if (-not (Get-Command $CommandName -ErrorAction SilentlyContinue)) {
    throw "$FriendlyName nao encontrado no PATH."
  }
}

function Write-RuntimeLog {
  param([string]$Message)
  $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
  $line = "[$timestamp] $Message"
  Add-Content -Path $RuntimeLog -Value $line -Encoding UTF8
  Write-Host $line
}

function Wait-ForPort {
  param(
    [int]$Port,
    [string]$Name,
    [int]$TimeoutSeconds = 45
  )

  $startedAt = Get-Date
  $attempts = 0
  $lastError = ''
  $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
  while ((Get-Date) -lt $deadline) {
    $attempts += 1
    try {
      $client = New-Object System.Net.Sockets.TcpClient
      $async = $client.BeginConnect("127.0.0.1", $Port, $null, $null)
      $connected = $async.AsyncWaitHandle.WaitOne(750)
      if ($connected -and $client.Connected) {
        $client.EndConnect($async)
        $client.Close()
        $elapsed = [Math]::Round(((Get-Date) - $startedAt).TotalSeconds, 1)
        Write-RuntimeLog "$Name pronto na porta $Port em ${elapsed}s ($attempts tentativas)."
        return [PSCustomObject]@{
          ok = $true
          attempts = $attempts
          elapsed_seconds = $elapsed
          target = "127.0.0.1:$Port"
          last_error = $null
        }
      }
      $client.Close()
    } catch {
      $lastError = $_.Exception.Message
      Start-Sleep -Milliseconds 600
    }
    Start-Sleep -Milliseconds 400
  }

  $elapsed = [Math]::Round(((Get-Date) - $startedAt).TotalSeconds, 1)
  Write-RuntimeLog "$Name nao respondeu na porta $Port dentro do timeout (${elapsed}s, $attempts tentativas)."
  return [PSCustomObject]@{
    ok = $false
    attempts = $attempts
    elapsed_seconds = $elapsed
    target = "127.0.0.1:$Port"
    last_error = $lastError
  }
}

function Wait-ForHttp {
  param(
    [string]$Url,
    [string]$Name,
    [int]$TimeoutSeconds = 45
  )

  $startedAt = Get-Date
  $attempts = 0
  $lastError = ''
  $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
  while ((Get-Date) -lt $deadline) {
    $attempts += 1
    try {
      $response = Invoke-WebRequest -UseBasicParsing -Uri $Url -Method GET -TimeoutSec 10
      if ($response.StatusCode -eq 200) {
        $elapsed = [Math]::Round(((Get-Date) - $startedAt).TotalSeconds, 1)
        Write-RuntimeLog "$Name respondeu 200 em $Url em ${elapsed}s ($attempts tentativas)."
        return [PSCustomObject]@{
          ok = $true
          attempts = $attempts
          elapsed_seconds = $elapsed
          target = $Url
          status_code = 200
          last_error = $null
        }
      }
    } catch {
      $lastError = $_.Exception.Message
      Start-Sleep -Milliseconds 700
    }
    Start-Sleep -Milliseconds 400
  }

  $elapsed = [Math]::Round(((Get-Date) - $startedAt).TotalSeconds, 1)
  Write-RuntimeLog "$Name nao respondeu 200 em $Url dentro do timeout (${elapsed}s, $attempts tentativas)."
  return [PSCustomObject]@{
    ok = $false
    attempts = $attempts
    elapsed_seconds = $elapsed
    target = $Url
    status_code = $null
    last_error = $lastError
  }
}

function New-ServiceDefinition {
  param(
    [string]$Name,
    [int]$Port,
    [string]$WorkingDirectory,
    [string]$Command,
    [string]$HealthUrl
  )

  return @{
    Name = $Name
    Port = $Port
    WorkingDirectory = $WorkingDirectory
    Command = $Command
    HealthUrl = $HealthUrl
  }
}

function Get-EngineSpecs {
  param([string]$Mode)

  $safe = @(
    @{ name = "vesta"; module = "vesta"; base_url = "http://127.0.0.1:7010" },
    @{ name = "topos"; module = "topos"; base_url = "http://127.0.0.1:7020" },
    @{ name = "flora"; module = "flora"; base_url = "http://127.0.0.1:7030" },
    @{ name = "naiade"; module = "naiade"; base_url = "http://127.0.0.1:7031" },
    @{ name = "stadium"; module = "stadium"; base_url = "http://127.0.0.1:7032" },
    @{ name = "saturno"; module = "saturno"; base_url = "http://127.0.0.1:8001" },
    @{ name = "mercurio"; module = "mercurio"; base_url = "http://127.0.0.1:7040" }
  )

  $canonical = @(
    $safe +
    @(
      @{ name = "jupiter"; module = "jupiter"; base_url = "http://127.0.0.1:7041"; aliases = @("electrical") },
      @{ name = "netuno"; module = "netuno"; base_url = "http://127.0.0.1:7042"; aliases = @("hydraulic") },
      @{ name = "vulcano"; module = "vulcano"; base_url = "http://127.0.0.1:7043"; aliases = @("structural") },
      @{ name = "lares"; module = "lares"; base_url = "http://127.0.0.1:7044"; aliases = @("interior") },
      @{ name = "apolo"; module = "apolo"; base_url = "http://127.0.0.1:7045" }
    )
  )

  if ($Mode -eq "safe") {
    return $safe
  }

  if ($Mode -eq "canonical") {
    return $canonical
  }

  return @(
    $canonical +
    @(
      @{ name = "minerva"; module = "minerva"; base_url = "http://127.0.0.1:7050" },
      @{ name = "athena"; module = "athena"; base_url = "http://127.0.0.1:7051" },
      @{ name = "atlas"; module = "atlas"; base_url = "http://127.0.0.1:7060" },
      @{ name = "chronos"; module = "chronos"; base_url = "http://127.0.0.1:7061" },
      @{ name = "hermes"; module = "hermes"; base_url = "http://127.0.0.1:7062" },
      @{ name = "gaia"; module = "gaia"; base_url = "http://127.0.0.1:7063" },
      @{ name = "hephaestus"; module = "hephaestus"; base_url = "http://127.0.0.1:7064" }
    )
  )
}

function Get-ServiceDefinitions {
  param([string]$Mode)

  $services = @(
    (New-ServiceDefinition -Name "backend" -Port 8000 -WorkingDirectory $Root -Command "$Python -m uvicorn apps.backend_orchestrator.app:app --host 127.0.0.1 --port 8000" -HealthUrl "http://127.0.0.1:8000/health"),
    (New-ServiceDefinition -Name "core" -Port 7080 -WorkingDirectory $Root -Command "$Python -m uvicorn apps.core.core_app:app --host 127.0.0.1 --port 7080" -HealthUrl "http://127.0.0.1:7080/health"),
    (New-ServiceDefinition -Name "catalog" -Port 7081 -WorkingDirectory $Root -Command "$Python -m uvicorn apps.catalog.catalog_app:app --host 127.0.0.1 --port 7081" -HealthUrl "http://127.0.0.1:7081/health"),
    (New-ServiceDefinition -Name "vesta" -Port 7010 -WorkingDirectory $Root -Command "$Python -m uvicorn apps.vesta.engine_vesta_app:app --host 127.0.0.1 --port 7010" -HealthUrl "http://127.0.0.1:7010/vesta/health"),
    (New-ServiceDefinition -Name "topos" -Port 7020 -WorkingDirectory $Root -Command "$Python -m uvicorn apps.topos.engine_topos_app:app --host 127.0.0.1 --port 7020" -HealthUrl "http://127.0.0.1:7020/topos/health"),
    (New-ServiceDefinition -Name "flora" -Port 7030 -WorkingDirectory $Root -Command "$Python -m uvicorn apps.flora.engine_flora_app:app --host 127.0.0.1 --port 7030" -HealthUrl "http://127.0.0.1:7030/flora/health"),
    (New-ServiceDefinition -Name "naiade" -Port 7031 -WorkingDirectory $Root -Command "$Python -m uvicorn apps.naiade.engine_naiade_app:app --host 127.0.0.1 --port 7031" -HealthUrl "http://127.0.0.1:7031/naiade/health"),
    (New-ServiceDefinition -Name "stadium" -Port 7032 -WorkingDirectory $Root -Command "$Python -m uvicorn apps.stadium.engine_stadium_app:app --host 127.0.0.1 --port 7032" -HealthUrl "http://127.0.0.1:7032/stadium/health"),
    (New-ServiceDefinition -Name "saturno" -Port 8001 -WorkingDirectory $Root -Command "$Python -m uvicorn apps.saturno.engine_saturno_app:app --host 127.0.0.1 --port 8001" -HealthUrl "http://127.0.0.1:8001/saturno/health"),
    (New-ServiceDefinition -Name "mercurio" -Port 7040 -WorkingDirectory $Root -Command "$Python -m uvicorn apps.mercurio.engine_mercurio_app:app --host 127.0.0.1 --port 7040" -HealthUrl "http://127.0.0.1:7040/mercurio/health")
  )

  if ($Mode -eq "canonical" -or $Mode -eq "full") {
    $services += @(
      (New-ServiceDefinition -Name "jupiter" -Port 7041 -WorkingDirectory $Root -Command "$Python -m uvicorn apps.jupiter.engine_jupiter_app:app --host 127.0.0.1 --port 7041" -HealthUrl "http://127.0.0.1:7041/jupiter/health"),
      (New-ServiceDefinition -Name "netuno" -Port 7042 -WorkingDirectory $Root -Command "$Python -m uvicorn apps.netuno.engine_netuno_app:app --host 127.0.0.1 --port 7042" -HealthUrl "http://127.0.0.1:7042/netuno/health"),
      (New-ServiceDefinition -Name "vulcano" -Port 7043 -WorkingDirectory $Root -Command "$Python -m uvicorn apps.vulcano.engine_vulcano_app:app --host 127.0.0.1 --port 7043" -HealthUrl "http://127.0.0.1:7043/vulcano/health"),
      (New-ServiceDefinition -Name "lares" -Port 7044 -WorkingDirectory $Root -Command "$Python -m uvicorn apps.lares.engine_lares_app:app --host 127.0.0.1 --port 7044" -HealthUrl "http://127.0.0.1:7044/lares/health"),
      (New-ServiceDefinition -Name "apolo" -Port 7045 -WorkingDirectory $Root -Command "$Python -m uvicorn apps.apolo.engine_apolo_app:app --host 127.0.0.1 --port 7045" -HealthUrl "http://127.0.0.1:7045/health")
    )
  }

  if ($Mode -eq "full") {
    $services += @(
      (New-ServiceDefinition -Name "minerva" -Port 7050 -WorkingDirectory $Root -Command "$Python -m uvicorn apps.minerva.engine_minerva_app:app --host 127.0.0.1 --port 7050" -HealthUrl "http://127.0.0.1:7050/minerva/health"),
      (New-ServiceDefinition -Name "athena" -Port 7051 -WorkingDirectory $Root -Command "$Python -m uvicorn apps.athena.engine_athena_app:app --host 127.0.0.1 --port 7051" -HealthUrl "http://127.0.0.1:7051/athena/health"),
      (New-ServiceDefinition -Name "atlas" -Port 7060 -WorkingDirectory $Root -Command "$Python -m uvicorn apps.atlas.engine_atlas_app:app --host 127.0.0.1 --port 7060" -HealthUrl "http://127.0.0.1:7060/atlas/health"),
      (New-ServiceDefinition -Name "chronos" -Port 7061 -WorkingDirectory $Root -Command "$Python -m uvicorn apps.chronos.engine_chronos_app:app --host 127.0.0.1 --port 7061" -HealthUrl "http://127.0.0.1:7061/chronos/health"),
      (New-ServiceDefinition -Name "hermes" -Port 7062 -WorkingDirectory $Root -Command "$Python -m uvicorn apps.hermes.engine_hermes_app:app --host 127.0.0.1 --port 7062" -HealthUrl "http://127.0.0.1:7062/hermes/health"),
      (New-ServiceDefinition -Name "gaia" -Port 7063 -WorkingDirectory $Root -Command "$Python -m uvicorn apps.gaia.engine_gaia_app:app --host 127.0.0.1 --port 7063" -HealthUrl "http://127.0.0.1:7063/gaia/health"),
      (New-ServiceDefinition -Name "hephaestus" -Port 7064 -WorkingDirectory $Root -Command "$Python -m uvicorn apps.hephaestus.engine_hephaestus_app:app --host 127.0.0.1 --port 7064" -HealthUrl "http://127.0.0.1:7064/hephaestus/health")
    )
  }

  $services += (New-ServiceDefinition -Name "orchestrator" -Port 7005 -WorkingDirectory $Root -Command "$Python -m uvicorn apps.orchestrator.orchestrator_app:app --host 127.0.0.1 --port 7005" -HealthUrl "http://127.0.0.1:7005/health")
  return $services
}

function Start-ServiceProcess {
  param(
    [string]$Name,
    [string]$WorkingDirectory,
    [string]$Command
  )

  if ($DryRun) {
    Write-RuntimeLog "[DRY-RUN] $Name => $Command"
    return $null
  }

  $splitIndex = $Command.IndexOf(" ")
  if ($splitIndex -lt 0) {
    $filePath = $Command
    $argumentList = @()
  } else {
    $filePath = $Command.Substring(0, $splitIndex)
    $argumentString = $Command.Substring($splitIndex + 1).Trim()
    $argumentList = if ($argumentString) { @($argumentString) } else { @() }
  }

  $stdoutLog = Join-Path $LogsDir "$Name.$RunStamp.stdout.log"
  $stderrLog = Join-Path $LogsDir "$Name.$RunStamp.stderr.log"

  $process = Start-Process -FilePath $filePath `
    -ArgumentList $argumentList `
    -WorkingDirectory $WorkingDirectory `
    -WindowStyle Hidden `
    -RedirectStandardOutput $stdoutLog `
    -RedirectStandardError $stderrLog `
    -PassThru
  Write-RuntimeLog "$Name iniciado (PID $($process.Id))."
  Write-RuntimeLog "$Name logs => $stdoutLog | $stderrLog"
  return $process
}

New-Item -ItemType Directory -Force -Path $LogsDir | Out-Null
"=== Aurion runtime started $(Get-Date -Format o) ===" | Set-Content -Path $RuntimeLog -Encoding UTF8
if (Test-Path $RuntimeProcesses) {
  Remove-Item -Path $RuntimeProcesses -Force -ErrorAction SilentlyContinue
}
if (Test-Path $RuntimeState) {
  Remove-Item -Path $RuntimeState -Force -ErrorAction SilentlyContinue
}

Assert-Dependency -CommandName $Python -FriendlyName "Python"
if ($FrontendMode -eq "dev") {
  Assert-Dependency -CommandName "npm.cmd" -FriendlyName "npm"
}

$engineSpecs = Get-EngineSpecs -Mode $Profile
$env:AURION_ENGINES_JSON = (@{ engines = $engineSpecs } | ConvertTo-Json -Compress -Depth 6)
$moduleProxyNames = New-Object System.Collections.Generic.List[string]
foreach ($engine in $engineSpecs) {
  $moduleName = [string]$engine.module
  $engineName = [string]$engine.name
  $baseUrl = [string]$engine.base_url
  if ($moduleName) {
    $moduleProxyNames.Add($moduleName)
    Set-Item -Path "Env:AURION_ENGINE_$($moduleName.ToUpperInvariant())" -Value $baseUrl
  }
  if ($engineName) {
    $moduleProxyNames.Add($engineName)
    Set-Item -Path "Env:AURION_ENGINE_$($engineName.ToUpperInvariant())" -Value $baseUrl
  }
  foreach ($alias in @($engine.aliases)) {
    if (-not $alias) {
      continue
    }
    $aliasName = [string]$alias
    $moduleProxyNames.Add($aliasName)
    Set-Item -Path "Env:AURION_ENGINE_$($aliasName.ToUpperInvariant())" -Value $baseUrl
  }
}
$env:AURION_MODULE_PROXY_ALLOWLIST = ($moduleProxyNames | Select-Object -Unique) -join ","
$services = Get-ServiceDefinitions -Mode $Profile

Write-RuntimeLog "Aurion local SaaS stack"
Write-RuntimeLog "PROFILE=$Profile"
Write-RuntimeLog "MODE_DESCRIPTION=$(if ($Profile -eq 'full') { 'full_stack_validation' } elseif ($Profile -eq 'canonical') { 'canonical_product_runtime' } else { 'safe_local_runtime' })"
Write-RuntimeLog "FRONTEND_MODE=$FrontendMode"
Write-RuntimeLog "AURION_DATA_DIR=$($env:AURION_DATA_DIR)"
Write-RuntimeLog "VESTA_URL=$($env:VESTA_URL)"
Write-RuntimeLog "AURION_DEV_PROXY_TARGET=$($env:AURION_DEV_PROXY_TARGET)"
Write-RuntimeLog "AURION_MODULE_PROXY_ALLOWLIST=$($env:AURION_MODULE_PROXY_ALLOWLIST)"
Write-RuntimeLog "EXPECTED_ENGINE_MODULES=$((($engineSpecs | ForEach-Object { $_.name }) -join ', '))"
Write-RuntimeLog "BROWSER_ENTRYPOINT=$HubUrl"

$startedProcesses = @()
foreach ($service in $services) {
  $process = Start-ServiceProcess -Name $service.Name -WorkingDirectory $service.WorkingDirectory -Command $service.Command
  if ($process) {
    $startedProcesses += [PSCustomObject]@{
      name = $service.Name
      pid = $process.Id
      port = $service.Port
      health_url = $service.HealthUrl
      working_directory = $service.WorkingDirectory
      command = $service.Command
      started_at = Get-Date -Format o
    }
  }
}

$frontendCommand = if ($FrontendMode -eq "static") {
  $StaticDir = Join-Path $FrontendDir "dist"
  $StaticServerScript = Join-Path $Root "tools\desktop_runtime\static_server.py"
  $RuntimeConfigPath = Join-Path $StaticDir "aurion-runtime-config.js"
  if (-not (Test-Path (Join-Path $StaticDir "index.html"))) {
    throw "Frontend estatico nao encontrado em $StaticDir. Execute npm.cmd run build antes do modo static."
  }
  $RuntimeConfigPayload = @{
    apiBaseUrl = $env:AURION_DEV_PROXY_TARGET
    desktopMode = [bool]($env:AURION_DESKTOP_MODE -eq "true")
    runtimeMode = if ($env:AURION_DESKTOP_MODE -eq "true") { "desktop" } else { "static" }
    appMode = "full"
    disablePrivateApis = $false
    mockBackend = $false
    generatedAt = Get-Date -Format o
  } | ConvertTo-Json -Compress
  Set-Content -Path $RuntimeConfigPath -Value "window.__AURION_RUNTIME_CONFIG__ = Object.assign(window.__AURION_RUNTIME_CONFIG__ || {}, $RuntimeConfigPayload);" -Encoding UTF8
  "$Python `"$StaticServerScript`" --host 127.0.0.1 --port 3000 --directory `"$StaticDir`""
} else {
  "npm.cmd run dev -- --host 127.0.0.1 --port 3000"
}
$frontendProcess = Start-ServiceProcess -Name "frontend" -WorkingDirectory $FrontendDir -Command $frontendCommand
if ($frontendProcess) {
  $startedProcesses += [PSCustomObject]@{
    name = "frontend"
    pid = $frontendProcess.Id
    port = 3000
    health_url = "http://127.0.0.1:3000"
    working_directory = $FrontendDir
    command = $frontendCommand
    started_at = Get-Date -Format o
  }
}

if (-not $DryRun -and $startedProcesses.Count -gt 0) {
  $startedProcesses | ConvertTo-Json -Depth 4 | Set-Content -Path $RuntimeProcesses -Encoding UTF8
}

if (-not $DryRun) {
  $healthFailures = @()
  $serviceStates = @()
  foreach ($service in $services) {
    $portState = Wait-ForPort -Port $service.Port -Name $service.Name -TimeoutSeconds $HealthTimeoutSeconds
    $healthState = $null
    $readiness = "ready"
    if (-not $portState.ok) {
      $healthFailures += "$($service.Name):porta"
      $readiness = "port_timeout"
    } elseif ($service.HealthUrl) {
      $healthState = Wait-ForHttp -Url $service.HealthUrl -Name $service.Name -TimeoutSeconds $HealthTimeoutSeconds
      if (-not $healthState.ok) {
        $healthFailures += "$($service.Name):health"
        $readiness = "health_timeout"
      }
    }
    $serviceStates += [PSCustomObject]@{
      name = $service.Name
      role = Get-ServiceRole -Name $service.Name
      port = $service.Port
      health_url = $service.HealthUrl
      readiness = $readiness
      port_state = $portState
      health_state = $healthState
      browser_surface = "hub/sidebar"
    }
    Write-RuntimeLog "STATE $($service.Name) [$((Get-ServiceRole -Name $service.Name))] => $readiness"
  }
  $frontendPortState = Wait-ForPort -Port 3000 -Name "frontend" -TimeoutSeconds $HealthTimeoutSeconds
  $frontendHealthState = $null
  $frontendReadiness = "ready"
  if (-not $frontendPortState.ok) {
    $healthFailures += "frontend:porta"
    $frontendReadiness = "port_timeout"
  } else {
    $frontendHealthState = Wait-ForHttp -Url "http://127.0.0.1:3000" -Name "frontend" -TimeoutSeconds $HealthTimeoutSeconds
    if (-not $frontendHealthState.ok) {
      $healthFailures += "frontend:health"
      $frontendReadiness = "health_timeout"
    }
  }
  $serviceStates += [PSCustomObject]@{
    name = "frontend"
    role = "frontend"
    port = 3000
    health_url = "http://127.0.0.1:3000"
    readiness = $frontendReadiness
    port_state = $frontendPortState
    health_state = $frontendHealthState
    browser_surface = $HubUrl
  }
  Write-RuntimeLog "STATE frontend [frontend] => $frontendReadiness"
} else {
  $healthFailures = @()
  $serviceStates = @()
  Write-RuntimeLog "[DRY-RUN] health polling pulado."
}

if (-not $NoBrowser) {
  if ($DryRun) {
    Write-RuntimeLog "[DRY-RUN] browser => $HubUrl"
  } else {
    Start-Process $HubUrl | Out-Null
  }
}

Write-RuntimeLog "Services requested:"
$services | ForEach-Object { Write-RuntimeLog " - $($_.Name): http://127.0.0.1:$($_.Port) | health $($_.HealthUrl)" }
Write-RuntimeLog " - frontend: http://127.0.0.1:3000"
Write-RuntimeLog " - proxy target: $($env:AURION_DEV_PROXY_TARGET)"
Write-RuntimeLog " - runtime log: $RuntimeLog"
Write-RuntimeLog " - process log: $RuntimeProcesses"
Write-RuntimeLog " - state log: $RuntimeState"
Write-RuntimeLog " - browser hub: $HubUrl"
Write-RuntimeLog " - browser admin: $AdminUrl"
$runtimeReadiness = if ($DryRun) { "dry-run" } elseif ($healthFailures.Count -gt 0) { "degraded" } else { "ready" }
$runtimeStatePayload = [PSCustomObject]@{
  started_at = Get-Date -Format o
  profile = $Profile
  mode_description = if ($Profile -eq "full") { "full_stack_validation" } elseif ($Profile -eq "canonical") { "canonical_product_runtime" } else { "safe_local_runtime" }
  frontend_mode = $FrontendMode
  readiness = $runtimeReadiness
  browser_entrypoint = $HubUrl
  browser_admin = $AdminUrl
  browser_root = $FrontendUrl
  proxy_target = $env:AURION_DEV_PROXY_TARGET
  expected_modules = $engineSpecs
  health_failures = $healthFailures
  services = $serviceStates
  logs = [PSCustomObject]@{
    runtime_log = $RuntimeLog
    process_log = $RuntimeProcesses
    state_log = $RuntimeState
  }
}
$runtimeStatePayload | ConvertTo-Json -Depth 8 | Set-Content -Path $RuntimeState -Encoding UTF8
if ($DryRun) {
  Write-RuntimeLog "AURION READY -> $HubUrl"
} elseif ($healthFailures.Count -gt 0) {
  Write-RuntimeLog "AURION DEGRADED -> $HubUrl"
  Write-RuntimeLog "health failures => $($healthFailures -join ', ')"
  Write-RuntimeLog "runtime note => navegador pode abrir com modulos parcialmente indisponiveis; consulte runtime.*.state.json e runtime.*.stderr.log por servico"
} else {
  Write-RuntimeLog "AURION READY -> $HubUrl"
  Write-RuntimeLog "runtime note => todos os health checks previstos responderam 200 para o perfil $Profile"
}
