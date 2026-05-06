param(
  [string]$ManifestPath
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$LogsDir = Join-Path $Root "logs"
$KnownAurionPorts = @(3000, 7005, 7010, 7020, 7030, 7031, 7032, 7040, 7041, 7042, 7043, 7044, 7045, 7050, 7051, 7060, 7061, 7062, 7063, 7064, 7080, 7081, 8000, 8001)

function Resolve-ManifestPath {
  param([string]$Candidate)

  if ($Candidate -and (Test-Path $Candidate)) {
    return (Resolve-Path $Candidate).Path
  }

  $latest = Get-ChildItem -Path $LogsDir -Filter "runtime.*.processes.json" -ErrorAction SilentlyContinue |
    Sort-Object LastWriteTime -Descending |
    Select-Object -First 1
  if ($latest) {
    return $latest.FullName
  }
  throw "Nenhum manifest de processos do Aurion foi encontrado em $LogsDir."
}

function Test-ProcessOwnership {
  param(
    [object]$ManifestEntry,
    [object]$ProcessInfo
  )

  $commandLine = ""
  if ($null -ne $ProcessInfo.CommandLine) {
    $commandLine = [string]$ProcessInfo.CommandLine
  }

  $expectedCommand = ""
  if ($null -ne $ManifestEntry.command) {
    $expectedCommand = [string]$ManifestEntry.command
  }

  $workingDirectory = ""
  if ($null -ne $ManifestEntry.working_directory) {
    $workingDirectory = [string]$ManifestEntry.working_directory
  }

  if ($workingDirectory -and $commandLine.ToLowerInvariant().Contains($workingDirectory.ToLowerInvariant())) {
    return $true
  }

  if ($expectedCommand) {
    $normalizedExpected = $expectedCommand.Replace('"', "").Trim()
    if ($normalizedExpected.Length -gt 80) {
      $normalizedExpected = $normalizedExpected.Substring(0, 80)
    }
    if ($normalizedExpected -and $commandLine.Replace('"', "").ToLowerInvariant().Contains($normalizedExpected.ToLowerInvariant())) {
      return $true
    }
  }

  return $commandLine.ToLowerInvariant().Contains($Root.ToLowerInvariant())
}

$resolvedManifest = Resolve-ManifestPath -Candidate $ManifestPath
$manifestEntries = Get-Content $resolvedManifest -Raw | ConvertFrom-Json
$results = @()
$handledProcessIds = New-Object System.Collections.Generic.HashSet[int]

foreach ($entry in $manifestEntries) {
  $processId = [int]$entry.pid
  $handledProcessIds.Add($processId) | Out-Null
  $processInfo = Get-CimInstance Win32_Process -Filter "ProcessId = $processId" -ErrorAction SilentlyContinue
  if (-not $processInfo) {
    $results += [PSCustomObject]@{
      pid = $processId
      name = [string]$entry.name
      status = "missing"
    }
    continue
  }

  if (-not (Test-ProcessOwnership -ManifestEntry $entry -ProcessInfo $processInfo)) {
    $currentCommandLine = ""
    if ($null -ne $processInfo.CommandLine) {
      $currentCommandLine = [string]$processInfo.CommandLine
    }
    $results += [PSCustomObject]@{
      pid = $processId
      name = [string]$entry.name
      status = "skipped_mismatch"
      command_line = $currentCommandLine
    }
    continue
  }

  Stop-Process -Id $processId -Force -ErrorAction SilentlyContinue
  $results += [PSCustomObject]@{
    pid = $processId
    name = [string]$entry.name
    status = "stopped"
  }
}

$portConnections = Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue |
  Where-Object { $KnownAurionPorts -contains $_.LocalPort } |
  Sort-Object LocalPort -Unique

foreach ($connection in $portConnections) {
  $processId = [int]$connection.OwningProcess
  if ($handledProcessIds.Contains($processId)) {
    continue
  }

  $processInfo = Get-CimInstance Win32_Process -Filter "ProcessId = $processId" -ErrorAction SilentlyContinue
  if (-not $processInfo) {
    continue
  }

  $commandLine = ""
  if ($null -ne $processInfo.CommandLine) {
    $commandLine = [string]$processInfo.CommandLine
  }
  $normalizedCommandLine = $commandLine.ToLowerInvariant()
  $isAurionProcess =
    $normalizedCommandLine.Contains($Root.ToLowerInvariant()) -or
    $normalizedCommandLine.Contains("uvicorn apps.") -or
    $normalizedCommandLine.Contains("tools\\desktop_runtime\\static_server.py")

  if (-not $isAurionProcess) {
    continue
  }

  Stop-Process -Id $processId -Force -ErrorAction SilentlyContinue
  $results += [PSCustomObject]@{
    pid = $processId
    name = [string]$processInfo.Name
    port = [int]$connection.LocalPort
    status = "stopped_by_port_scan"
  }
}

$results | ConvertTo-Json -Depth 6
