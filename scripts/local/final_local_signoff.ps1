param(
    [string]$ReportPath = "docs/reports/final_local_signoff.md"
)

$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $false

function Run-Step {
    param(
        [string]$Name,
        [string]$Command
    )
    Write-Host "[final-signoff] $Name"
    $oldErrorActionPreference = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    $output = & cmd.exe /d /c $Command 2>&1
    $exitCode = $LASTEXITCODE
    $ErrorActionPreference = $oldErrorActionPreference
    $status = if ($exitCode -eq 0) { "PASS" } else { "FAIL" }
    [pscustomobject]@{
        Name = $Name
        Command = $Command
        Status = $status
        Output = ($output -join "`n")
    }
}

$steps = @()
$steps += Run-Step "git status" "git status --short --branch"
$steps += Run-Step "npm run build" "npm run build"
$steps += Run-Step "npx tsc --noEmit" "npx tsc --noEmit"
$steps += Run-Step "npm test" "npm test"
$steps += Run-Step "npm run build:demo" "npm run build:demo"
$steps += Run-Step "npm run playwright" "npm run playwright"

$colabPipeline = Test-Path "scripts/colab/bootstrap_workspace.sh"
$hfPipeline = Test-Path "scripts/colab/hf_update_after_sprint.sh"
$failed = $steps | Where-Object { $_.Status -ne "PASS" }
$classification = if ($failed.Count -eq 0 -and $colabPipeline -and $hfPipeline) { "READY_TO_LEAVE_LOCAL_DEVELOPMENT" } else { "BLOCKED" }

$lines = @(
    "# Final Local Signoff",
    "",
    "After this sprint, the default execution environment moves to Colab Persistent VSCode.",
    "",
    "- Classification: $classification",
    "- Colab pipeline exists: $colabPipeline",
    "- HF pipeline exists: $hfPipeline",
    "- Local bash availability: NOT_REQUIRED_FOR_LOCAL_SIGNOFF",
    "",
    "## Steps",
    ""
)

foreach ($step in $steps) {
    $lines += "### $($step.Name)"
    $lines += ""
    $lines += "- Command: ``$($step.Command)``"
    $lines += "- Status: $($step.Status)"
    $lines += ""
}

New-Item -ItemType Directory -Force -Path (Split-Path $ReportPath) | Out-Null
Set-Content -Path $ReportPath -Value ($lines -join "`n") -Encoding UTF8
Write-Host "[final-signoff] report: $ReportPath"
Write-Host "[final-signoff] classification: $classification"

if ($classification -ne "READY_TO_LEAVE_LOCAL_DEVELOPMENT") {
    exit 1
}
