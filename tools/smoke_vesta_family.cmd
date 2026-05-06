@echo off
rem Smoke test: create a family job and submit
setlocal
if "%AURION_DATA_DIR%"=="" (
  echo Please set AURION_DATA_DIR environment variable.
  exit /b 1
)

echo Submitting family job to Vesta...
curl -s -X POST "http://127.0.0.1:7010/vesta/jobs/submit" -H "Content-Type: application/json" -d "{\"kind\": \"family_glb\", \"family_id\": \"F1\"}" -o resp.json
type resp.json
for /f "tokens=2 delims=:,{}\"" %%a in ('type resp.json ^| findstr /i "job_id"') do set JOB_ID=%%a

echo Looking for queued file...
dir "%AURION_DATA_DIR%\vesta\jobs\queued\%JOB_ID%.json" /b || echo "queued file not found"
endlocal
