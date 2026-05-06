#!/usr/bin/env bash
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
DEPLOY_NAME="${AURION_HF_DEPLOY_DIR:-hf_space_publish}"
TARGET_DIR="$ROOT_DIR/deploy/$DEPLOY_NAME"
REPO_ID="${AURION_HF_REPO_ID:-cadeng/aurion-bim-demo}"
PYTHON_BIN="${PYTHON_BIN:-python3}"

cd "$ROOT_DIR"

mkdir -p docs/reports

if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
  PYTHON_BIN="python"
fi

if ! bash scripts/colab/package_hf.sh; then
  EXIT_CODE=$?
  "$PYTHON_BIN" scripts/colab/write_pipeline_report.py \
    --report docs/reports/hf_colab_publish_report.md \
    --environment "colab_light" \
    --command "bash scripts/colab/publish_hf_from_colab.sh" \
    --result "HF package failed with exit code ${EXIT_CODE}" \
    --classification "BLOCKED" \
    --next-step "Fix the product build or package guard, then rerun publish."
  exit "$EXIT_CODE"
fi

if [ ! -d "$TARGET_DIR" ]; then
  TARGET_DIR="$ROOT_DIR/deploy/hf_demo"
fi

if [ -z "${HF_TOKEN:-}" ] || [ -z "${AURION_HF_REPO_ID:-}" ]; then
  "$PYTHON_BIN" scripts/colab/write_pipeline_report.py \
    --report docs/reports/hf_colab_publish_report.md \
    --environment "colab_light" \
    --command "bash scripts/colab/publish_hf_from_colab.sh" \
    --result "Package generated; publish skipped because HF_TOKEN or AURION_HF_REPO_ID is missing." \
    --classification "NEEDS_SECRET" \
    --next-step "Set HF_TOKEN and AURION_HF_REPO_ID in Colab runtime secrets, then rerun publish."
  echo "HF package generated, publish skipped: NEEDS_SECRET."
  exit 0
fi

"$PYTHON_BIN" -m pip install --quiet --upgrade huggingface_hub

if "$PYTHON_BIN" - "$REPO_ID" "$TARGET_DIR" <<'PY'
import sys
from huggingface_hub import HfApi

repo_id = sys.argv[1]
folder_path = sys.argv[2]

api = HfApi()
api.create_repo(repo_id=repo_id, repo_type="space", exist_ok=True)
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
then
  RESULT="Published ${TARGET_DIR#$ROOT_DIR/} to ${REPO_ID}"
  CLASSIFICATION="PUBLISHED"
  NEXT_STEP="Open the HF Space and run a smoke validation."
  EXIT_CODE=0
else
  EXIT_CODE=$?
  RESULT="HF publish failed with exit code ${EXIT_CODE}"
  CLASSIFICATION="BLOCKED"
  NEXT_STEP="Check HF permissions, Space existence, and Colab network, then rerun publish."
fi

"$PYTHON_BIN" scripts/colab/write_pipeline_report.py \
  --report docs/reports/hf_colab_publish_report.md \
  --environment "colab_light" \
  --command "bash scripts/colab/publish_hf_from_colab.sh" \
  --result "$RESULT" \
  --classification "$CLASSIFICATION" \
  --next-step "$NEXT_STEP"

exit "$EXIT_CODE"
