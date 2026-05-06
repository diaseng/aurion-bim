#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"

cd "$ROOT_DIR"

mkdir -p docs/reports artifacts/colab

if ! command -v npm >/dev/null 2>&1; then
  echo "npm is required before running the Aurion BIM Colab setup." >&2
  exit 1
fi

PYTHON_BIN="${PYTHON_BIN:-python3}"
if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
  PYTHON_BIN="python"
fi

npm install

if [ -f requirements.txt ]; then
  "$PYTHON_BIN" -m pip install -r requirements.txt
fi

if ! npx playwright install --with-deps chromium; then
  echo "Playwright system dependency install failed; retrying browser-only install."
  npx playwright install chromium
fi

echo "Aurion BIM Colab setup complete."
