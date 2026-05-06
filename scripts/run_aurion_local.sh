#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_HOST="${AURION_BACKEND_HOST:-0.0.0.0}"
BACKEND_PORT="${AURION_BACKEND_PORT:-8000}"
FRONTEND_HOST="${AURION_FRONTEND_HOST:-0.0.0.0}"
FRONTEND_PORT="${AURION_FRONTEND_PORT:-3000}"

if ! command -v python >/dev/null 2>&1; then
  echo "python was not found on PATH. Activate the Aurion environment before starting the stack." >&2
  exit 1
fi

if [[ ! -d "$ROOT_DIR/frontend/node_modules" ]]; then
  echo "Frontend dependencies are missing. Run 'cd frontend && npm install' first." >&2
  exit 1
fi

cleanup() {
  if [[ -n "${BACKEND_PID:-}" ]]; then
    kill "$BACKEND_PID" >/dev/null 2>&1 || true
  fi
}

trap cleanup EXIT INT TERM

python "$ROOT_DIR/scripts/start_backend.py" --host "$BACKEND_HOST" --port "$BACKEND_PORT" &
BACKEND_PID=$!

echo "Aurion backend starting on ${BACKEND_HOST}:${BACKEND_PORT}"
echo "Aurion frontend starting on ${FRONTEND_HOST}:${FRONTEND_PORT}"
echo "Press Ctrl+C to stop both services."

sleep 2

AURION_FRONTEND_HOST="$FRONTEND_HOST" \
  AURION_FRONTEND_PORT="$FRONTEND_PORT" \
  bash "$ROOT_DIR/scripts/start_frontend.sh"
