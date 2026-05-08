#!/usr/bin/env bash
set -euo pipefail

AURION_CLOUD_ROOT="${AURION_CLOUD_ROOT:-/content/drive/MyDrive/AurionCloud}"
AURION_REPO_URL="${AURION_REPO_URL:-git@github.com:engcleber10-del/aurion-bim.git}"
AURION_REPO_DIR="${AURION_REPO_DIR:-$AURION_CLOUD_ROOT/repos/aurion-bim}"
AURION_WORKSPACE_FILE="${AURION_WORKSPACE_FILE:-$AURION_REPO_DIR/Aurion.code-workspace}"
CODE_SERVER_PORT="${CODE_SERVER_PORT:-8080}"
PREVIEW_PORT="${AURION_PREVIEW_PORT:-3000}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_DIR="$AURION_CLOUD_ROOT/logs"
RAW_SCRIPT_BASE="${AURION_RAW_SCRIPT_BASE:-https://raw.githubusercontent.com/engcleber10-del/aurion-bim/main/scripts/colab}"

log() {
  printf '[bootstrap] %s\n' "$*"
}

mount_drive_if_needed() {
  if [[ -d /content && ! -d /content/drive/MyDrive ]]; then
    python - <<'PY'
from google.colab import drive
drive.mount('/content/drive')
PY
  fi
}

install_base_dependencies() {
  if command -v apt-get >/dev/null 2>&1; then
    apt-get update -y
    apt-get install -y git curl rsync openssh-client ca-certificates
  fi

  if ! command -v node >/dev/null 2>&1; then
    curl -fsSL https://deb.nodesource.com/setup_20.x | bash -
    apt-get install -y nodejs
  fi

  if ! command -v code-server >/dev/null 2>&1; then
    curl -fsSL https://code-server.dev/install.sh | sh
  fi
}

ensure_peer_scripts() {
  local scripts=("restore_state.sh" "save_state.sh" "start_preview.sh" "validate_workspace.sh")
  for script in "${scripts[@]}"; do
    if [[ ! -f "$SCRIPT_DIR/$script" ]]; then
      log "Downloading missing $script into bootstrap runtime."
      curl -fsSL "$RAW_SCRIPT_BASE/$script" -o "$SCRIPT_DIR/$script"
      chmod +x "$SCRIPT_DIR/$script"
    fi
  done
}

sync_repo() {
  mkdir -p "$(dirname "$AURION_REPO_DIR")"
  if [[ -d "$AURION_REPO_DIR/.git" ]]; then
    cd "$AURION_REPO_DIR"
    git remote set-url origin "$AURION_REPO_URL" || true
    git fetch origin main
    if [[ -n "$(git status --porcelain)" ]]; then
      log "Working tree has local changes; leaving them intact and running pull --ff-only."
    fi
    git checkout main
    git pull --ff-only origin main || {
      log "Fast-forward pull failed. Resolve local divergence before continuing."
      return 1
    }
  else
    git clone "$AURION_REPO_URL" "$AURION_REPO_DIR" || {
      log "SSH clone failed. Add this public key to GitHub, then rerun:"
      cat "$HOME/.ssh/id_ed25519.pub"
      return 1
    }
    cd "$AURION_REPO_DIR"
    git checkout main
  fi
}

install_project_dependencies() {
  cd "$AURION_REPO_DIR"
  npm config set cache "$AURION_CLOUD_ROOT/vscode/cache/npm" --global
  python -m pip config set global.cache-dir "$AURION_CLOUD_ROOT/vscode/cache/pip" >/dev/null || true
  npm ci
  npx playwright install --with-deps chromium || true
}

install_extensions() {
  local ext_dir="$AURION_CLOUD_ROOT/vscode/extensions"
  local extensions=(
    "github.copilot"
    "github.copilot-chat"
    "eamodio.gitlens"
    "dbaeumer.vscode-eslint"
    "esbenp.prettier-vscode"
    "ms-python.python"
    "ms-toolsai.jupyter"
    "ms-playwright.playwright"
    "ms-azuretools.vscode-docker"
    "yzhang.markdown-all-in-one"
    "eriklynd.json-tools"
    "redhat.vscode-yaml"
    "humao.rest-client"
    "continue.continue"
  )

  mkdir -p "$ext_dir"
  for extension in "${extensions[@]}"; do
    code-server --extensions-dir "$ext_dir" --install-extension "$extension" --force || true
  done
  code-server --extensions-dir "$ext_dir" --list-extensions >"$ext_dir/extensions.txt" || true
}

start_code_server() {
  mkdir -p "$LOG_DIR"
  local pid_file="$LOG_DIR/code-server.pid"
  local log_file="$LOG_DIR/code-server.log"

  if [[ -f "$pid_file" ]] && kill -0 "$(cat "$pid_file")" 2>/dev/null; then
    log "code-server already running with PID $(cat "$pid_file")."
  else
    nohup code-server \
      --bind-addr "0.0.0.0:$CODE_SERVER_PORT" \
      --auth none \
      --extensions-dir "$AURION_CLOUD_ROOT/vscode/extensions" \
      --user-data-dir "$AURION_CLOUD_ROOT/vscode/user-data" \
      "$AURION_WORKSPACE_FILE" >"$log_file" 2>&1 &
    echo "$!" >"$pid_file"
  fi
}

print_links() {
  python - <<PY
ports = {"VSCode": int("${CODE_SERVER_PORT}"), "Preview": int("${PREVIEW_PORT}")}
try:
    from google.colab import output
    for name, port in ports.items():
        print(f"[bootstrap] {name}: {output.eval_js(f'google.colab.kernel.proxyPort({port})')}")
except Exception:
    for name, port in ports.items():
        print(f"[bootstrap] {name}: http://127.0.0.1:{port}")
PY
}

trap '"$SCRIPT_DIR/save_state.sh" || true' EXIT

mount_drive_if_needed
mkdir -p "$AURION_CLOUD_ROOT/bootstrap"
install_base_dependencies
ensure_peer_scripts
"$SCRIPT_DIR/restore_state.sh"
sync_repo
install_project_dependencies
install_extensions
"$SCRIPT_DIR/start_preview.sh"
start_code_server
print_links
log "READY FOR PERSISTENT CLOUD WORKSTATION"
