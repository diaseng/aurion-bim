#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
LOG_DIR="$ROOT_DIR/logs/dev"

for name in backend frontend; do
  pid_file="$LOG_DIR/$name.pid"
  if [ -f "$pid_file" ]; then
    pid="$(cat "$pid_file")"
    if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
      kill "$pid"
    fi
    rm -f "$pid_file"
  fi
done

if command -v lsof >/dev/null 2>&1; then
  for port in 8000 5173 4173; do
    pids="$(lsof -ti tcp:"$port" || true)"
    if [ -n "$pids" ]; then
      kill $pids 2>/dev/null || true
    fi
  done
fi
