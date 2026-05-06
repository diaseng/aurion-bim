# Aurion BIM - Intel + OpenVINO (PowerShell wrapper)
# Chama o CMD de forma compatível com setvars.bat e conda activation.

$cmd = Join-Path $PSScriptRoot "open_intel_openvino_env.cmd"

if (!(Test-Path $cmd)) {
  Write-Host "[ERR] CMD not found: $cmd"
  exit 2
}

# Executa dentro do cmd.exe (evita o erro do PowerShell com setvars.bat)
cmd.exe /c "`"$cmd`""
