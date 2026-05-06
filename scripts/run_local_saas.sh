#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON_EXE="${PYTHON_EXE:-python}"
FRONTEND_DIR="$ROOT_DIR/frontend"
export AURION_DATA_DIR="${AURION_DATA_DIR:-$ROOT_DIR/aurion_data}"
export PYTHONPATH="$ROOT_DIR:$ROOT_DIR/libs:$ROOT_DIR/apps/saturno"

DRY_RUN="${DRY_RUN:-0}"
OPEN_BROWSER="${OPEN_BROWSER:-1}"

start_service() {
  local name="$1"
  local command="$2"
  if [[ "$DRY_RUN" == "1" ]]; then
    echo "[DRY-RUN] $name: $command"
    return 0
  fi
  (
    cd "$ROOT_DIR"
    eval "$command"
  ) &
  echo "$name started"
}

echo "Aurion local SaaS stack"
echo "AURION_DATA_DIR=$AURION_DATA_DIR"

start_service "backend" "$PYTHON_EXE -m uvicorn apps.backend_orchestrator.app:app --host 127.0.0.1 --port 8000"
start_service "core" "$PYTHON_EXE -m uvicorn apps.core.core_app:app --host 127.0.0.1 --port 7080"
start_service "catalog" "$PYTHON_EXE -m uvicorn apps.catalog.catalog_app:app --host 127.0.0.1 --port 7081"
start_service "vesta" "$PYTHON_EXE -m uvicorn apps.vesta.engine_vesta_app:app --host 127.0.0.1 --port 7010"
start_service "topos" "$PYTHON_EXE -m uvicorn apps.topos.engine_topos_app:app --host 127.0.0.1 --port 7020"
start_service "flora" "$PYTHON_EXE -m uvicorn apps.flora.engine_flora_app:app --host 127.0.0.1 --port 7030"
start_service "naiade" "$PYTHON_EXE -m uvicorn apps.naiade.engine_naiade_app:app --host 127.0.0.1 --port 7031"
start_service "saturno" "$PYTHON_EXE -m uvicorn apps.saturno.engine_saturno_app:app --host 127.0.0.1 --port 8001"
start_service "orchestrator" "$PYTHON_EXE -m uvicorn apps.orchestrator.orchestrator_app:app --host 127.0.0.1 --port 7005"

if [[ "$DRY_RUN" == "1" ]]; then
  echo "[DRY-RUN] frontend: npm run dev -- --host 127.0.0.1 --port 3000"
else
  (
    cd "$FRONTEND_DIR"
    npm run dev -- --host 127.0.0.1 --port 3000
  ) &
fi

if [[ "$OPEN_BROWSER" == "1" ]]; then
  if [[ "$DRY_RUN" == "1" ]]; then
    echo "[DRY-RUN] browser: http://127.0.0.1:3000"
  elif command -v xdg-open >/dev/null 2>&1; then
    xdg-open "http://127.0.0.1:3000" >/dev/null 2>&1 || true
  elif command -v open >/dev/null 2>&1; then
    open "http://127.0.0.1:3000" >/dev/null 2>&1 || true
  fi
fi

echo "Services requested:"
echo " - backend: http://127.0.0.1:8000"
echo " - core: http://127.0.0.1:7080"
echo " - catalog: http://127.0.0.1:7081"
echo " - vesta: http://127.0.0.1:7010"
echo " - topos: http://127.0.0.1:7020"
echo " - flora: http://127.0.0.1:7030"
echo " - naiade: http://127.0.0.1:7031"
echo " - saturno: http://127.0.0.1:8001"
echo " - orchestrator: http://127.0.0.1:7005"
echo " - frontend: http://127.0.0.1:3000"
wait
