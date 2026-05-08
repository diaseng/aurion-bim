#!/usr/bin/env bash
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
DEPLOY_NAME="${AURION_HF_DEPLOY_DIR:-hf_space_publish}"
TARGET_DIR="$ROOT_DIR/deploy/$DEPLOY_NAME"
REPO_ID="${AURION_HF_REPO_ID:-cadeng/aurion-bim-demo}"
REPORT="docs/reports/hf_continuous_update_report.md"
PYTHON_BIN="${PYTHON_BIN:-python3}"

cd "$ROOT_DIR"
mkdir -p docs/reports

if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
  PYTHON_BIN="python"
fi

if ! bash scripts/colab/hf_validate_package.sh; then
  EXIT_CODE=$?
  "$PYTHON_BIN" scripts/colab/write_pipeline_report.py \
    --report "$REPORT" \
    --environment "colab_or_local" \
    --command "bash scripts/colab/hf_publish_if_ready.sh" \
    --result "HF package validation failed with exit code ${EXIT_CODE}" \
    --classification "BLOCKED" \
    --next-step "Fix package contents, then rerun hf_update_after_sprint.sh."
  exit "$EXIT_CODE"
fi

if [[ -z "${HF_TOKEN:-}" || -z "${AURION_HF_REPO_ID:-}" ]]; then
  "$PYTHON_BIN" scripts/colab/write_pipeline_report.py \
    --report "$REPORT" \
    --environment "colab_or_local" \
    --command "bash scripts/colab/hf_publish_if_ready.sh" \
    --result "Package generated; publish skipped because HF_TOKEN or AURION_HF_REPO_ID is missing." \
    --classification "NEEDS_SECRET" \
    --next-step "Set HF_TOKEN and AURION_HF_REPO_ID=cadeng/aurion-bim-demo in the Colab runtime, then rerun."
  echo "[hf-publish] NEEDS_SECRET: package is ready but publish was skipped."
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
        "**/*.pyc",
    ],
    commit_message="Publish Aurion BIM continuous demo",
)
print(f"Published {folder_path} to {repo_id}")
PY
then
  "$PYTHON_BIN" scripts/colab/write_pipeline_report.py \
    --report "$REPORT" \
    --environment "colab_or_local" \
    --command "bash scripts/colab/hf_publish_if_ready.sh" \
    --result "Published ${TARGET_DIR#$ROOT_DIR/} to ${REPO_ID}" \
    --classification "PUBLISHED" \
    --next-step "Open the HF Space and run a public smoke check."
  exit 0
else
  EXIT_CODE=$?
  "$PYTHON_BIN" scripts/colab/write_pipeline_report.py \
    --report "$REPORT" \
    --environment "colab_or_local" \
    --command "bash scripts/colab/hf_publish_if_ready.sh" \
    --result "HF publish failed with exit code ${EXIT_CODE}" \
    --classification "BLOCKED" \
    --next-step "Check HF permissions, token scope, and Space repo id."
  exit "$EXIT_CODE"
fi
