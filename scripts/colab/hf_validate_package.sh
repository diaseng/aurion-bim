#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
DEPLOY_NAME="${AURION_HF_DEPLOY_DIR:-hf_space_publish}"
TARGET_DIR="$ROOT_DIR/deploy/$DEPLOY_NAME"
ALLOW_SOURCEMAPS="${AURION_HF_ALLOW_SOURCEMAPS:-0}"

cd "$ROOT_DIR"

if [[ ! -d "$TARGET_DIR" ]]; then
  echo "[hf-validate] Package directory missing: ${TARGET_DIR#$ROOT_DIR/}" >&2
  exit 1
fi

if find "$TARGET_DIR" \( -name ".env" -o -name ".env.*" -o -name "*.pem" -o -name "*.key" -o -iname "*token*" -o -iname "*secret*" \) -print -quit | grep -q .; then
  echo "[hf-validate] Refusing package: secret-like file detected." >&2
  exit 1
fi

if [[ "$ALLOW_SOURCEMAPS" != "1" ]]; then
  if find "$TARGET_DIR" -name "*.map" -print -quit | grep -q .; then
    echo "[hf-validate] Refusing package: source maps found. Set AURION_HF_ALLOW_SOURCEMAPS=1 only for controlled debug." >&2
    exit 1
  fi
fi

if find "$TARGET_DIR" \( -path "*/node_modules/*" -o -path "*/__pycache__/*" -o -name "*.pyc" \) -print -quit | grep -q .; then
  echo "[hf-validate] Refusing package: generated dependency/cache artifacts detected." >&2
  exit 1
fi

echo "[hf-validate] Package OK: ${TARGET_DIR#$ROOT_DIR/}"
