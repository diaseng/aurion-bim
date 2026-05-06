#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR/frontend"

HOST="${AURION_FRONTEND_HOST:-0.0.0.0}"
PORT="${AURION_FRONTEND_PORT:-3000}"

if ! command -v npm >/dev/null 2>&1; then
  echo "npm was not found on PATH. Install Node.js 18+ and npm before starting the frontend." >&2
  exit 1
fi

if [[ ! -d "$ROOT_DIR/frontend/node_modules" ]]; then
  echo "Frontend dependencies are missing. Run 'cd frontend && npm install' first." >&2
  exit 1
fi

if [[ ! -f "$ROOT_DIR/frontend/node_modules/.bin/vite" && ! -f "$ROOT_DIR/frontend/node_modules/.bin/vite.cmd" ]]; then
  echo "Vite CLI is missing from frontend/node_modules. Run 'cd frontend && npm install' first." >&2
  exit 1
fi

npm run dev -- --host "$HOST" --port "$PORT"
