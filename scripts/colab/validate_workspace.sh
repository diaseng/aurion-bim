#!/usr/bin/env bash
set -euo pipefail

AURION_CLOUD_ROOT="${AURION_CLOUD_ROOT:-/content/drive/MyDrive/AurionCloud}"
REPO_DIR="${AURION_REPO_DIR:-$AURION_CLOUD_ROOT/repos/aurion-bim}"
REPORT_DIR="$AURION_CLOUD_ROOT/reports"
REPORT_FILE="$REPORT_DIR/persistent_workspace_validation.md"

mkdir -p "$REPORT_DIR"
cd "$REPO_DIR"

run_step() {
  local name="$1"
  shift
  echo "## $name" >>"$REPORT_FILE"
  echo '```text' >>"$REPORT_FILE"
  if "$@" >>"$REPORT_FILE" 2>&1; then
    echo '```' >>"$REPORT_FILE"
    echo "- $name: PASS" >>"$REPORT_FILE.tmp"
  else
    local status=$?
    echo '```' >>"$REPORT_FILE"
    echo "- $name: FAIL ($status)" >>"$REPORT_FILE.tmp"
    return "$status"
  fi
}

cat >"$REPORT_FILE" <<EOF
# Persistent Workspace Validation

- Date UTC: $(date -u +"%Y-%m-%dT%H:%M:%SZ")
- Repo: $REPO_DIR
- Branch: $(git branch --show-current 2>/dev/null || echo unknown)
- Commit: $(git rev-parse --short HEAD 2>/dev/null || echo unknown)

# Results

EOF
: >"$REPORT_FILE.tmp"

overall=0
run_step "npm ci" npm ci || overall=1
run_step "npm run build" npm run build || overall=1
run_step "npx tsc --noEmit" npx tsc --noEmit || overall=1
run_step "npm test" npm test || overall=1
run_step "playwright" npm run playwright || overall=1
run_step "build demo" npm run build:demo || overall=1

{
  echo
  echo "# Summary"
  cat "$REPORT_FILE.tmp"
} >>"$REPORT_FILE"
rm -f "$REPORT_FILE.tmp"

echo "[validate] Report: $REPORT_FILE"
exit "$overall"
