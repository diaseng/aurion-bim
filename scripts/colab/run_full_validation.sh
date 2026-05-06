#!/usr/bin/env bash
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
PYTHON_BIN="${PYTHON_BIN:-python3}"

cd "$ROOT_DIR"

mkdir -p docs/reports artifacts/colab

if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
  PYTHON_BIN="python"
fi

COMMAND="npm install && npm run build && npx tsc --noEmit && npm test && npx playwright install --with-deps chromium && npx playwright test --project=chromium"

if npm install \
  && npm run build \
  && npx tsc --noEmit \
  && npm test \
  && npx playwright install --with-deps chromium \
  && npx playwright test --project=chromium; then
  RESULT="validation passed"
  CLASSIFICATION="READY_FOR_CLOUD_FIRST_SPRINT_121"
  NEXT_STEP="Review reports, then continue Sprint 121."
  EXIT_CODE=0
else
  EXIT_CODE=$?
  RESULT="validation failed with exit code ${EXIT_CODE}"
  CLASSIFICATION="BLOCKED"
  NEXT_STEP="Open Playwright/Vitest/build output, fix product source, then rerun this script."
fi

"$PYTHON_BIN" scripts/colab/write_pipeline_report.py \
  --report docs/reports/colab_light_validation.md \
  --environment "colab_light" \
  --command "$COMMAND" \
  --result "$RESULT" \
  --classification "$CLASSIFICATION" \
  --next-step "$NEXT_STEP"

echo "Aurion BIM Colab full validation result: $CLASSIFICATION"
exit "$EXIT_CODE"
