param()
if (-not $env:AURION_DATA_DIR) {
    Write-Error "Please set AURION_DATA_DIR environment variable"
    exit 1
}

Write-Host "Submitting scene job to Vesta..."
$resp = Invoke-RestMethod -Uri http://127.0.0.1:7010/vesta/jobs/submit -Method Post -ContentType 'application/json' -Body (@{kind='scene_glb'} | ConvertTo-Json)
$resp | ConvertTo-Json -Depth 5
$job_id = $resp.job_id
$queued = Join-Path $env:AURION_DATA_DIR "vesta\jobs\queued\$job_id.json"
if (Test-Path $queued) { Write-Host "Queued file found: $queued" } else { Write-Host "Queued file not found: $queued" }
