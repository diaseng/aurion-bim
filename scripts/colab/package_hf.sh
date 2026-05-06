#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
DEPLOY_NAME="${AURION_HF_DEPLOY_DIR:-hf_space_publish}"
TARGET_DIR="$ROOT_DIR/deploy/$DEPLOY_NAME"
PYTHON_BIN="${PYTHON_BIN:-python3}"

cd "$ROOT_DIR"

if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
  PYTHON_BIN="python"
fi

bash scripts/ci/package_hf.sh

if [ ! -d "$TARGET_DIR" ]; then
  TARGET_DIR="$ROOT_DIR/deploy/hf_demo"
fi

if find "$TARGET_DIR" \( -name ".env" -o -name ".env.*" -o -name "*.pem" -o -name "*.key" -o -iname "*token*" -o -iname "*secret*" \) -print -quit | grep -q .; then
  echo "Refusing HF package because a secret-like file exists in ${TARGET_DIR#$ROOT_DIR/}." >&2
  exit 1
fi

"$PYTHON_BIN" scripts/colab/write_pipeline_report.py \
  --report docs/reports/hf_colab_publish_report.md \
  --environment "colab_light" \
  --command "bash scripts/colab/package_hf.sh" \
  --result "HF package ready at ${TARGET_DIR#$ROOT_DIR/}" \
  --classification "PACKAGE_READY" \
  --next-step "Run bash scripts/colab/publish_hf_from_colab.sh when HF_TOKEN and AURION_HF_REPO_ID are available."

echo "HF package ready at ${TARGET_DIR#$ROOT_DIR/}."
