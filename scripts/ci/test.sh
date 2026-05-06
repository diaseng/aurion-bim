#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"

cd "$ROOT_DIR"

npm install
npm test

if [ "${AURION_RUN_PYTEST:-0}" = "1" ]; then
  python -m pip install -r requirements.txt
  python -m pytest tests
fi
