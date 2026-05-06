#!/usr/bin/env bash
set -euo pipefail

REPORT_PATH="${1:-docs/reports}"
MESSAGE="${2:-docs: add cloud pipeline report}"

git add "$REPORT_PATH"

if git diff --cached --quiet; then
  echo "No report changes to commit."
  exit 0
fi

git commit -m "$MESSAGE"
