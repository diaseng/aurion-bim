#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
REPO_ID="${AURION_HF_REPO_ID:-}"
DEPLOY_NAME="${AURION_HF_DEPLOY_DIR:-hf_space_publish}"
TARGET_DIR="$ROOT_DIR/deploy/$DEPLOY_NAME"

"$ROOT_DIR/scripts/ci/package_hf.sh"

if [ ! -d "$TARGET_DIR" ]; then
  TARGET_DIR="$ROOT_DIR/deploy/hf_demo"
fi

if [ -z "$REPO_ID" ]; then
  echo "AURION_HF_REPO_ID is not set; package created only."
  exit 0
fi

if [ -z "${HF_TOKEN:-}" ]; then
  echo "HF_TOKEN is not set; package created only."
  exit 0
fi

python -m pip install --quiet huggingface_hub
python - "$REPO_ID" "$TARGET_DIR" <<'PY'
import sys
from huggingface_hub import HfApi

repo_id = sys.argv[1]
folder_path = sys.argv[2]

api = HfApi()
api.upload_folder(
    repo_id=repo_id,
    repo_type="space",
    folder_path=folder_path,
    ignore_patterns=[
        ".git/*",
        ".env*",
        "**/.env*",
        "**/*.pem",
        "**/*.key",
        "**/*token*",
        "**/*secret*",
        "**/node_modules/*",
        "**/__pycache__/*",
    ],
    commit_message="Publish Aurion BIM demo from GitHub source",
)
print(f"Published {folder_path} to {repo_id}")
PY
