param(
  [ValidateSet("start", "stop")]
  [string]$Action = "start",
  [ValidateSet("safe", "canonical", "full")]
  [string]$Profile = "canonical",
  [int]$HealthTimeoutSeconds = 45,
  [switch]$NoBrowser,
  [switch]$DryRun,
  [switch]$SkipPreStop
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$FrontendDir = Join-Path $Root "frontend"
$LogsDir = Join-Path $Root "logs"
$StartupLogsDir = Join-Path $LogsDir "local_startup"
$ShutdownLogsDir = Join-Path $LogsDir "local_shutdown"
$LocalRunStamp = Get-Date -Format "yyyyMMdd_HHmmss_fff"
$LocalStartupLog = Join-Path $StartupLogsDir "startup.$LocalRunStamp.log"
$LocalShutdownLog = Join-Path $ShutdownLogsDir "shutdown.$LocalRunStamp.log"
$KnownAurionPorts = @(3000, 7005, 7010, 7020, 7030, 7031, 7032, 7040, 7041, 7042, 7043, 7044, 7045, 7050, 7051, 7060, 7061, 7062, 7063, 7064, 7080, 7081, 8000, 8001)
$CanonicalModules = @("Vesta", "Lares", "Naiade", "Topos", "Flora", "Jupiter", "Netuno", "Vulcano", "Saturno", "Mercurio", "Stadium", "Apolo")

function Write-AurionRuntime {
  param([string]$Message)
  $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
  Write-Host "[$timestamp] $Message"
}

function Write-AurionLocalLog {
  param(
    [string]$Path,
    [string]$Message
  )

  $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
  $line = "[$timestamp] $Message"
  Add-Content -Path $Path -Value $line -Encoding UTF8
  Write-Host $line
}

function Test-PathInsideRoot {
  param(
    [string]$Path,
    [string]$Parent
  )

  if (-not (Test-Path $Path)) {
    return $false
  }
  $resolvedPath = (Resolve-Path $Path).Path
  $resolvedParent = (Resolve-Path $Parent).Path
  return $resolvedPath.ToLowerInvariant().StartsWith($resolvedParent.ToLowerInvariant())
}

function Test-AurionProcess {
  param([object]$ProcessInfo)

  if (-not $ProcessInfo) {
    return $false
  }
  $commandLine = ""
  if ($null -ne $ProcessInfo.CommandLine) {
    $commandLine = [string]$ProcessInfo.CommandLine
  }
  $normalized = $commandLine.ToLowerInvariant()
  $rootMarker = $Root.ToLowerInvariant()
  return (
    $normalized.Contains($rootMarker) -or
    $normalized.Contains("uvicorn apps.") -or
    ($normalized.Contains("vite") -and $normalized.Contains("aurion"))
  )
}

function Test-CurrentShellProcess {
  param([int]$ProcessId)

  $cursor = $PID
  while ($cursor -gt 0) {
    if ($ProcessId -eq $cursor) {
      return $true
    }

    $processInfo = Get-CimInstance Win32_Process -Filter "ProcessId = $cursor" -ErrorAction SilentlyContinue
    if (-not $processInfo -or $null -eq $processInfo.ParentProcessId) {
      break
    }

    $parentId = [int]$processInfo.ParentProcessId
    if ($parentId -eq $cursor) {
      break
    }
    $cursor = $parentId
  }

  return $false
}

function Stop-ProcessIdSafe {
  param(
    [int]$ProcessId,
    [string]$Reason
  )

  if (Test-CurrentShellProcess -ProcessId $ProcessId) {
    return [PSCustomObject]@{ pid = $ProcessId; status = "skipped_current_shell"; reason = $Reason }
  }

  $runningProcess = Get-Process -Id $ProcessId -ErrorAction SilentlyContinue
  if (-not $runningProcess) {
    return [PSCustomObject]@{ pid = $ProcessId; status = "missing"; reason = $Reason }
  }

  $processInfo = Get-CimInstance Win32_Process -Filter "ProcessId = $ProcessId" -ErrorAction SilentlyContinue
  if (-not (Test-AurionProcess -ProcessInfo $processInfo)) {
    return [PSCustomObject]@{ pid = $ProcessId; status = "skipped_foreign"; reason = $Reason }
  }

  if ($DryRun) {
    return [PSCustomObject]@{ pid = $ProcessId; status = "dry_run"; reason = $Reason }
  }

  Stop-Process -Id $ProcessId -Force -ErrorAction SilentlyContinue
  return [PSCustomObject]@{ pid = $ProcessId; status = "stopped"; reason = $Reason }
}

function Stop-AurionManifests {
  if (-not (Test-Path $LogsDir)) {
    return @()
  }

  $results = @()
  $manifests = Get-ChildItem -Path $LogsDir -Filter "runtime.*.processes.json" -ErrorAction SilentlyContinue |
    Sort-Object LastWriteTime -Descending |
    Select-Object -First 1

  foreach ($manifest in $manifests) {
    try {
      $entries = Get-Content -LiteralPath $manifest.FullName -Raw | ConvertFrom-Json
    } catch {
      $results += [PSCustomObject]@{ manifest = $manifest.Name; status = "invalid_json" }
      continue
    }

    foreach ($entry in @($entries)) {
      if ($null -eq $entry.pid) {
        continue
      }
      $results += Stop-ProcessIdSafe -ProcessId ([int]$entry.pid) -Reason "manifest:$($manifest.Name)"
    }
  }
  return $results
}

function Stop-AurionPorts {
  $results = @()
  $connections = Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue |
    Where-Object { $KnownAurionPorts -contains $_.LocalPort } |
    Sort-Object LocalPort, OwningProcess -Unique

  foreach ($connection in @($connections)) {
    $results += Stop-ProcessIdSafe -ProcessId ([int]$connection.OwningProcess) -Reason "port:$($connection.LocalPort)"
  }
  return $results
}

function Stop-AurionNamedProcesses {
  $results = @()
  $processNames = @("node.exe", "npm.exe", "npm.cmd", "vite.exe", "python.exe", "pythonw.exe", "uvicorn.exe", "cmd.exe")
  $processes = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |
    Where-Object {
      $name = [string]$_.Name
      $commandLine = if ($null -ne $_.CommandLine) { [string]$_.CommandLine } else { "" }
      ($processNames -contains $name.ToLowerInvariant()) -or
        ($commandLine.ToLowerInvariant().Contains("uvicorn") -and $commandLine.ToLowerInvariant().Contains($Root.ToLowerInvariant())) -or
        ($commandLine.ToLowerInvariant().Contains("vite") -and $commandLine.ToLowerInvariant().Contains($Root.ToLowerInvariant()))
    }

  foreach ($processInfo in @($processes)) {
    if (-not (Test-AurionProcess -ProcessInfo $processInfo)) {
      $results += [PSCustomObject]@{
        pid = [int]$processInfo.ProcessId
        name = [string]$processInfo.Name
        status = "skipped_foreign"
        reason = "named_process_scan"
      }
      continue
    }
    $results += Stop-ProcessIdSafe -ProcessId ([int]$processInfo.ProcessId) -Reason "named_process:$($processInfo.Name)"
  }
  return $results
}

function Clear-AurionRuntimeState {
  if (-not (Test-Path $LogsDir)) {
    New-Item -ItemType Directory -Path $LogsDir | Out-Null
    return @()
  }

  if (-not (Test-PathInsideRoot -Path $LogsDir -Parent $Root)) {
    throw "Logs directory is outside the Aurion workspace: $LogsDir"
  }

  $removed = @()
  $patterns = @("runtime.*.processes.json", "runtime.*.state.json")
  foreach ($pattern in $patterns) {
    $files = Get-ChildItem -Path $LogsDir -Filter $pattern -File -ErrorAction SilentlyContinue
    foreach ($file in $files) {
      if (-not (Test-PathInsideRoot -Path $file.FullName -Parent $LogsDir)) {
        throw "Refusing to remove runtime file outside logs: $($file.FullName)"
      }
      if (-not $DryRun) {
        Remove-Item -LiteralPath $file.FullName -Force -ErrorAction SilentlyContinue
      }
      $removed += $file.Name
    }
  }
  return [PSCustomObject]@{
    count = $removed.Count
    sample = @($removed | Select-Object -First 10)
  }
}

function Clear-AurionTemporaryCaches {
  $targets = @(
    (Join-Path $Root ".vite"),
    (Join-Path $FrontendDir ".vite"),
    (Join-Path $FrontendDir "node_modules\.vite"),
    (Join-Path $Root ".pytest_cache"),
    (Join-Path $Root ".tmp_hf_requirements_check")
  )

  $cleared = @()
  foreach ($target in $targets) {
    if (-not (Test-Path $target)) {
      continue
    }
    if (-not (Test-PathInsideRoot -Path $target -Parent $Root)) {
      throw "Refusing to clear cache outside workspace: $target"
    }
    if (-not $DryRun) {
      Remove-Item -LiteralPath $target -Recurse -Force -ErrorAction SilentlyContinue
    }
    $cleared += $target
  }

  $tempFiles = Get-ChildItem -Path $LogsDir -Filter "*.tmp" -File -ErrorAction SilentlyContinue
  foreach ($file in @($tempFiles)) {
    if (-not (Test-PathInsideRoot -Path $file.FullName -Parent $LogsDir)) {
      throw "Refusing to clear temp file outside logs: $($file.FullName)"
    }
    if (-not $DryRun) {
      Remove-Item -LiteralPath $file.FullName -Force -ErrorAction SilentlyContinue
    }
    $cleared += $file.FullName
  }

  return [PSCustomObject]@{
    count = $cleared.Count
    paths = @($cleared | Select-Object -First 20)
  }
}

function Stop-AurionLocal {
  New-Item -ItemType Directory -Force -Path $ShutdownLogsDir | Out-Null
  Write-AurionLocalLog -Path $LocalShutdownLog -Message "Stopping Aurion local runtime and clearing session state."
  $manifestResults = Stop-AurionManifests
  $portResults = Stop-AurionPorts
  $namedProcessResults = Stop-AurionNamedProcesses
  $removed = Clear-AurionRuntimeState
  $clearedCaches = Clear-AurionTemporaryCaches

  $payload = [PSCustomObject]@{
    action = "stop"
    profile = $Profile
    dry_run = [bool]$DryRun
    preserved = @("code", "docs/reports", "aurion_data", "catalog", "examples", "persistent project data")
    manifest_results = $manifestResults
    port_results = $portResults
    named_process_results = $namedProcessResults
    runtime_files = $removed
    temporary_caches = $clearedCaches
    log = $LocalShutdownLog
    stopped_at = Get-Date -Format o
  }
  $jsonPath = Join-Path $ShutdownLogsDir "shutdown.$LocalRunStamp.json"
  $payload | ConvertTo-Json -Depth 8 | Set-Content -Path $jsonPath -Encoding UTF8
  Write-AurionLocalLog -Path $LocalShutdownLog -Message "Shutdown log saved: $jsonPath"
  $payload | ConvertTo-Json -Depth 8
}

function Start-AurionLocal {
  New-Item -ItemType Directory -Force -Path $StartupLogsDir | Out-Null
  Write-AurionLocalLog -Path $LocalStartupLog -Message "Starting Aurion local runtime."
  Write-AurionLocalLog -Path $LocalStartupLog -Message "Canonical modules: $($CanonicalModules -join ', ')"

  if (-not $SkipPreStop) {
    Write-AurionLocalLog -Path $LocalStartupLog -Message "Pre-start cleanup requested by start command."
    Stop-AurionLocal | Out-Host
  } else {
    Write-AurionLocalLog -Path $LocalStartupLog -Message "Pre-start cleanup already executed by start_aurion_local.cmd."
  }

  $runScript = Join-Path $PSScriptRoot "run_local_saas.ps1"
  if (-not (Test-Path $runScript)) {
    throw "run_local_saas.ps1 not found: $runScript"
  }
  if ($DryRun) {
    Write-AurionLocalLog -Path $LocalStartupLog -Message "Dry run complete. Start command skipped."
    [PSCustomObject]@{
      action = "start"
      profile = $Profile
      dry_run = $true
      expected_modules = $CanonicalModules
      log = $LocalStartupLog
      browser_entrypoint = "http://localhost:3000?panel=hub"
    } | ConvertTo-Json -Depth 6
    return
  }

  Write-AurionLocalLog -Path $LocalStartupLog -Message "Starting Aurion local runtime with profile '$Profile'."
  $parameters = @{
    Profile = $Profile
    FrontendMode = "dev"
    HealthTimeoutSeconds = $HealthTimeoutSeconds
  }
  if ($NoBrowser) {
    $parameters.NoBrowser = $true
  }
  & $runScript @parameters
  $stateFiles = Get-ChildItem -Path $LogsDir -Filter "runtime.$Profile*.state.json" -File -ErrorAction SilentlyContinue |
    Sort-Object LastWriteTime -Descending |
    Select-Object -First 1
  $processFiles = Get-ChildItem -Path $LogsDir -Filter "runtime.$Profile*.processes.json" -File -ErrorAction SilentlyContinue |
    Sort-Object LastWriteTime -Descending |
    Select-Object -First 1
  $payload = [PSCustomObject]@{
    action = "start"
    profile = $Profile
    expected_modules = $CanonicalModules
    browser_entrypoint = "http://localhost:3000?panel=hub"
    runtime_state = $stateFiles.FullName
    runtime_processes = $processFiles.FullName
    log = $LocalStartupLog
    started_at = Get-Date -Format o
  }
  $jsonPath = Join-Path $StartupLogsDir "startup.$LocalRunStamp.json"
  $payload | ConvertTo-Json -Depth 8 | Set-Content -Path $jsonPath -Encoding UTF8
  Write-AurionLocalLog -Path $LocalStartupLog -Message "Startup log saved: $jsonPath"
}

switch ($Action) {
  "stop" { Stop-AurionLocal }
  "start" { Start-AurionLocal }
}
