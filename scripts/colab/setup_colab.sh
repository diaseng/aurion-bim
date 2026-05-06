#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
PYTHON_BIN="${PYTHON_BIN:-python3}"

cd "$ROOT_DIR"

mkdir -p docs/reports artifacts/colab

if ! command -v npm >/dev/null 2>&1; then
  echo "npm is required before running the Aurion BIM Colab setup." >&2
  exit 1
fi

if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
  PYTHON_BIN="python"
fi

npm install

if [ -f requirements.txt ]; then
  "$PYTHON_BIN" -m pip install --quiet -r requirements.txt
fi

if ! npx playwright install --with-deps chromium; then
  echo "Playwright system dependency install failed; retrying browser-only install."
  npx playwright install chromium
fi

"$PYTHON_BIN" scripts/colab/write_pipeline_report.py \
  --report docs/reports/colab_light_validation.md \
  --environment "colab_light" \
  --command "bash scripts/colab/setup_colab.sh" \
  --result "setup complete" \
  --classification "READY_FOR_VALIDATION" \
  --next-step "Run bash scripts/colab/run_full_validation.sh"

echo "Aurion BIM Colab setup complete."
