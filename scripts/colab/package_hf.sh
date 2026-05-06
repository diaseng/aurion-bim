#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
DEPLOY_NAME="${AURION_HF_DEPLOY_DIR:-hf_space_publish}"
TARGET_DIR="$ROOT_DIR/deploy/$DEPLOY_NAME"

cd "$ROOT_DIR"

bash scripts/ci/package_hf.sh

if [ ! -d "$TARGET_DIR" ]; then
  TARGET_DIR="$ROOT_DIR/deploy/hf_demo"
fi

if find "$TARGET_DIR" \( -name ".env" -o -name ".env.*" -o -name "*.pem" -o -name "*.key" -o -iname "*token*" -o -iname "*secret*" \) -print -quit | grep -q .; then
  echo "Refusing HF package because a secret-like file exists in ${TARGET_DIR#$ROOT_DIR/}." >&2
  exit 1
fi

if [ -z "${HF_TOKEN:-}" ] || [ -z "${AURION_HF_REPO_ID:-}" ]; then
  echo "HF package ready at ${TARGET_DIR#$ROOT_DIR/}; HF_TOKEN or AURION_HF_REPO_ID is missing, so publish was skipped."
  exit 0
fi

bash scripts/deploy/publish_hf.sh
