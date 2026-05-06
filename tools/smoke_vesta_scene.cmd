@echo off
rem Smoke test: create a scene job and list queued jobs
setlocal
if "%AURION_DATA_DIR%"=="" (
  echo Please set AURION_DATA_DIR environment variable.
  exit /b 1
)

echo Submitting scene job to Vesta...
curl -s -X POST "http://127.0.0.1:7010/vesta/jobs/submit" -H "Content-Type: application/json" -d "{\"kind\": \"scene_glb\"}" -o resp.json
type resp.json
for /f "tokens=2 delims=:,{}\"" %%a in ('type resp.json ^| findstr /i "job_id"') do set JOB_ID=%%a

echo Looking for queued file...
dir "%AURION_DATA_DIR%\vesta\jobs\queued\%JOB_ID%.json" /b || echo "queued file not found"
endlocal
