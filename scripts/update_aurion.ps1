param(
  [ValidateSet('safe', 'full')]
  [string]$Profile = 'safe',
  [switch]$SkipPull,
  [switch]$SkipBuild,
  [switch]$NoRestart
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$LogsDir = Join-Path $Root "logs"
$UpdatesDir = Join-Path $LogsDir "updates"
$Timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$ReportPath = Join-Path $UpdatesDir "update_$Timestamp.json"
$LatestReportPath = Join-Path $UpdatesDir "update_latest.json"
$Python = if ($env:PYTHON_EXE) { $env:PYTHON_EXE } else { "python" }

New-Item -ItemType Directory -Force -Path $UpdatesDir | Out-Null

$steps = [System.Collections.Generic.List[object]]::new()

function Read-VersionValue {
  param([string]$RootPath)

  $versionFile = Join-Path $RootPath "VERSION"
  if (-not (Test-Path $versionFile)) {
    return $null
  }
  return ((Get-Content $versionFile -ErrorAction SilentlyContinue | Select-Object -First 1) -join "").Trim()
}

function Test-GitWorkspace {
  param([string]$RootPath)

  return (Test-Path (Join-Path $RootPath ".git"))
}

function Get-GitRevision {
  param([string]$RootPath)

  if (-not (Test-GitWorkspace -RootPath $RootPath)) {
    return $null
  }

  $gitCheck = & git -C $RootPath rev-parse --is-inside-work-tree 2>$null
  if ($LASTEXITCODE -ne 0 -or "$gitCheck".Trim() -ne "true") {
    return $null
  }

  $revision = & git -C $RootPath rev-parse --short HEAD 2>$null
  if ($LASTEXITCODE -ne 0) {
    return $null
  }

  return "$revision".Trim()
}

function Add-Step {
  param(
    [string]$Name,
    [string]$Status,
    [string]$Detail
  )

  $steps.Add([PSCustomObject]@{
    name = $Name
    status = $Status
    detail = $Detail
    timestamp = Get-Date -Format o
  }) | Out-Null
}

$versionBefore = Read-VersionValue -RootPath $Root
$gitRevisionBefore = Get-GitRevision -RootPath $Root

if (-not $SkipPull) {
  if (Test-GitWorkspace -RootPath $Root) {
    & git -C $Root pull --ff-only
    if ($LASTEXITCODE -eq 0) {
      Add-Step -Name "git_pull" -Status "ok" -Detail "Workspace atualizado via git pull --ff-only."
    } else {
      Add-Step -Name "git_pull" -Status "error" -Detail "Falha no git pull --ff-only."
      throw "Falha ao executar git pull."
    }
  } else {
    Add-Step -Name "git_pull" -Status "skipped" -Detail "Workspace atual nao esta em um repositorio git; update seguira localmente."
  }
}

if (Test-Path (Join-Path $Root "scripts\stop_aurion.ps1")) {
  $stopResult = powershell.exe -ExecutionPolicy Bypass -File (Join-Path $Root "scripts\stop_aurion.ps1") 2>$null
  Add-Step -Name "stop_runtime" -Status "ok" -Detail (($stopResult | Out-String).Trim())
}

if (-not $SkipBuild) {
  Push-Location (Join-Path $Root "frontend")
  try {
    if (-not (Test-Path "node_modules")) {
      & npm.cmd install
      if ($LASTEXITCODE -ne 0) {
        throw "Falha no npm install."
      }
    }
    & npm.cmd run build
    if ($LASTEXITCODE -ne 0) {
      throw "Falha no npm run build."
    }
    Add-Step -Name "frontend_build" -Status "ok" -Detail "Frontend rebuild concluido com sucesso."
  } finally {
    Pop-Location
  }
}

if (-not $NoRestart) {
  powershell.exe -ExecutionPolicy Bypass -File (Join-Path $Root "scripts\run_local_saas.ps1") -Profile $Profile -FrontendMode static -NoBrowser | Out-Null
  Add-Step -Name "restart_runtime" -Status "ok" -Detail "Runtime local reiniciado em modo static."
}

$versionAfter = Read-VersionValue -RootPath $Root
$gitRevisionAfter = Get-GitRevision -RootPath $Root

Add-Step -Name "preserved_paths" -Status "ok" -Detail "Config e dados preservados em config\\, aurion_data\\ e data\\."

$payload = [PSCustomObject]@{
  generated_at = Get-Date -Format o
  profile = $Profile
  skip_pull = [bool]$SkipPull
  skip_build = [bool]$SkipBuild
  no_restart = [bool]$NoRestart
  version_before = $versionBefore
  version_after = $versionAfter
  git_revision_before = $gitRevisionBefore
  git_revision_after = $gitRevisionAfter
  preserved_paths = @("config", "aurion_data", "data", "logs")
  steps = $steps
}
$payload | ConvertTo-Json -Depth 8 | Set-Content -Path $ReportPath -Encoding UTF8
$payload | ConvertTo-Json -Depth 8 | Set-Content -Path $LatestReportPath -Encoding UTF8
$payload | ConvertTo-Json -Depth 8
