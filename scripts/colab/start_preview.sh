#!/usr/bin/env bash
set -euo pipefail

AURION_CLOUD_ROOT="${AURION_CLOUD_ROOT:-/content/drive/MyDrive/AurionCloud}"
REPO_DIR="${AURION_REPO_DIR:-$AURION_CLOUD_ROOT/repos/aurion-bim}"
PORT="${AURION_PREVIEW_PORT:-3000}"
HOST="${AURION_PREVIEW_HOST:-0.0.0.0}"
LOG_DIR="$AURION_CLOUD_ROOT/logs"
LOG_FILE="$LOG_DIR/preview.log"
PID_FILE="$LOG_DIR/preview.pid"

mkdir -p "$LOG_DIR"
cd "$REPO_DIR"

if ! command -v npm >/dev/null 2>&1; then
  echo "[preview] npm not found; install Node.js before starting preview." >&2
  exit 1
fi

if [[ ! -d node_modules ]]; then
  npm ci
fi

if [[ ! -d frontend/node_modules && -f frontend/package.json ]]; then
  npm --workspace aurion-bim-frontend install
fi

if [[ -f "$PID_FILE" ]] && kill -0 "$(cat "$PID_FILE")" 2>/dev/null; then
  echo "[preview] Preview already running with PID $(cat "$PID_FILE")."
else
  nohup npm run dev -- --host "$HOST" --port "$PORT" >"$LOG_FILE" 2>&1 &
  echo "$!" >"$PID_FILE"
fi

echo "[preview] Log: $LOG_FILE"
echo "[preview] Port: $PORT"

python - <<PY
port = int("${PORT}")
try:
    from google.colab import output
    print("[preview] Colab proxy:", output.eval_js(f"google.colab.kernel.proxyPort({port})"))
except Exception:
    print(f"[preview] Local URL: http://127.0.0.1:{port}")
PY
