#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
DEPLOY_NAME="${AURION_HF_DEPLOY_DIR:-hf_space_publish}"
TARGET_DIR="$ROOT_DIR/deploy/$DEPLOY_NAME"

if [ ! -d "$TARGET_DIR" ]; then
  TARGET_DIR="$ROOT_DIR/deploy/hf_demo"
fi

cd "$ROOT_DIR"

npm install
VITE_AURION_APP_MODE=demo VITE_AURION_PUBLIC_DEMO=true npm run build:demo

rm -rf "$TARGET_DIR/dist"
mkdir -p "$TARGET_DIR"
cp -R "$ROOT_DIR/frontend/dist" "$TARGET_DIR/dist"
find "$TARGET_DIR/dist" -name "*.map" -delete

cat > "$TARGET_DIR/dist/aurion-runtime-config.js" <<'EOF'
window.__AURION_RUNTIME_CONFIG__ = Object.assign(window.__AURION_RUNTIME_CONFIG__ || {}, {apiBaseUrl:'', runtimeMode:'public_demo', appMode:'demo', desktopMode:false, disablePrivateApis:true, mockBackend:true, browserMockBackend:false});
EOF

if find "$TARGET_DIR" \( -name ".env" -o -name ".env.*" -o -name "*.pem" -o -name "*.key" -o -iname "*token*" -o -iname "*secret*" \) -print -quit | grep -q .; then
  echo "Refusing to package HF demo because a secret-like file was found in $TARGET_DIR" >&2
  exit 1
fi

echo "HF demo package ready: ${TARGET_DIR#$ROOT_DIR/}"
