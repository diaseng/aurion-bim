#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
LOG_DIR="$ROOT_DIR/logs/dev"

mkdir -p "$LOG_DIR"
cd "$ROOT_DIR"

if [ ! -d "$ROOT_DIR/node_modules" ]; then
  npm install
fi

python -m uvicorn apps.backend_orchestrator.app:app --host 127.0.0.1 --port 8000 > "$LOG_DIR/backend.log" 2>&1 &
echo "$!" > "$LOG_DIR/backend.pid"

npm --workspace aurion-bim-frontend run dev -- --host 127.0.0.1 --port 5173 > "$LOG_DIR/frontend.log" 2>&1 &
echo "$!" > "$LOG_DIR/frontend.pid"

cat <<EOF
Aurion local services starting.
Backend:  http://127.0.0.1:8000
Frontend: http://127.0.0.1:5173
Logs:     logs/dev
EOF
