@echo off
setlocal

set "SCRIPT_DIR=%~dp0"
for %%I in ("%SCRIPT_DIR%..\..") do set "ROOT_DIR=%%~fI"

if "%AURION_HF_DEPLOY_DIR%"=="" set "AURION_HF_DEPLOY_DIR=hf_space_publish"
set "TARGET_DIR=%ROOT_DIR%\deploy\%AURION_HF_DEPLOY_DIR%"
if not exist "%TARGET_DIR%" (
  set "AURION_HF_DEPLOY_DIR=hf_demo"
  set "TARGET_DIR=%ROOT_DIR%\deploy\hf_demo"
)

powershell -NoProfile -ExecutionPolicy Bypass -File "%ROOT_DIR%\scripts\build_hf_demo.ps1" -DeployName "%AURION_HF_DEPLOY_DIR%"
if errorlevel 1 exit /b %errorlevel%

if "%AURION_HF_REPO_ID%"=="" (
  echo AURION_HF_REPO_ID is not set; package created only.
  exit /b 0
)

if "%HF_TOKEN%"=="" (
  echo HF_TOKEN is not set; package created only.
  exit /b 0
)

python -m pip install --quiet huggingface_hub
python -c "import os; from huggingface_hub import HfApi; HfApi().upload_folder(repo_id=os.environ['AURION_HF_REPO_ID'], repo_type='space', folder_path=r'%TARGET_DIR%', ignore_patterns=['.git/*','.env*','**/.env*','**/*.pem','**/*.key','**/*token*','**/*secret*','**/node_modules/*','**/__pycache__/*'], commit_message='Publish Aurion BIM demo from GitHub source'); print('Published HF demo')"

endlocal
