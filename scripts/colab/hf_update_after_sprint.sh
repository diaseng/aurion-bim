#!/usr/bin/env bash
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
REPORT="docs/reports/hf_continuous_update_report.md"
PYTHON_BIN="${PYTHON_BIN:-python3}"

cd "$ROOT_DIR"
mkdir -p docs/reports

if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
  PYTHON_BIN="python"
fi

write_report() {
  "$PYTHON_BIN" scripts/colab/write_pipeline_report.py \
    --report "$REPORT" \
    --environment "colab_or_local" \
    --command "bash scripts/colab/hf_update_after_sprint.sh" \
    --result "$1" \
    --classification "$2" \
    --next-step "$3"
}

if [[ -n "$(git status --porcelain)" ]]; then
  write_report "Working tree is not clean; HF update skipped." "BLOCKED" "Commit or stash product changes, then rerun."
  echo "[hf-update] BLOCKED: working tree is not clean." >&2
  exit 1
fi

overall=0
for cmd in \
  "npm run build" \
  "npx tsc --noEmit" \
  "npm test" \
  "npm run playwright" \
  "npm run build:demo"
do
  echo "[hf-update] running: $cmd"
  if ! bash -lc "$cmd"; then
    overall=1
    write_report "Validation command failed: $cmd" "BLOCKED" "Fix validation failure, then rerun HF continuous update."
    break
  fi
done

if [[ "$overall" -ne 0 ]]; then
  exit "$overall"
fi

if ! bash scripts/colab/package_hf.sh; then
  EXIT_CODE=$?
  write_report "HF package failed with exit code ${EXIT_CODE}" "BLOCKED" "Fix package generation, then rerun."
  exit "$EXIT_CODE"
fi

if ! bash scripts/colab/hf_validate_package.sh; then
  EXIT_CODE=$?
  write_report "HF package validation failed with exit code ${EXIT_CODE}" "BLOCKED" "Fix package contents, then rerun."
  exit "$EXIT_CODE"
fi

if bash scripts/colab/hf_publish_if_ready.sh; then
  echo "[hf-update] HF continuous demo flow completed."
  exit 0
else
  exit "$?"
fi
