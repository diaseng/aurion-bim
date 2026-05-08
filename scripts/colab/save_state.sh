#!/usr/bin/env bash
set -euo pipefail

AURION_CLOUD_ROOT="${AURION_CLOUD_ROOT:-/content/drive/MyDrive/AurionCloud}"
VSCODE_ROOT="$AURION_CLOUD_ROOT/vscode"
GIT_ROOT="$AURION_CLOUD_ROOT/git"

log() {
  printf '[save-state] %s\n' "$*"
}

mkdir -p "$VSCODE_ROOT/config" "$VSCODE_ROOT/extensions" "$VSCODE_ROOT/user-data" \
  "$VSCODE_ROOT/snippets" "$VSCODE_ROOT/settings" "$GIT_ROOT/config" "$GIT_ROOT/ssh" \
  "$AURION_CLOUD_ROOT/logs" "$AURION_CLOUD_ROOT/reports"

if [[ -d "$HOME/.config/code-server" ]]; then
  rsync -a "$HOME/.config/code-server"/ "$VSCODE_ROOT/config"/
fi

if [[ -d "$HOME/.local/share/code-server" ]]; then
  rsync -a "$HOME/.local/share/code-server"/ "$VSCODE_ROOT/user-data"/
fi

if [[ -d "$HOME/.local/share/code-server/User/snippets" ]]; then
  rsync -a "$HOME/.local/share/code-server/User/snippets"/ "$VSCODE_ROOT/snippets"/
fi

if [[ -d "$HOME/.ssh" ]]; then
  rsync -a --exclude='*.sock' "$HOME/.ssh"/ "$GIT_ROOT/ssh"/
fi

if [[ -f "$HOME/.gitconfig" ]]; then
  cp "$HOME/.gitconfig" "$GIT_ROOT/config/gitconfig"
fi

if command -v code-server >/dev/null 2>&1; then
  code-server --extensions-dir "$VSCODE_ROOT/extensions" --list-extensions \
    > "$VSCODE_ROOT/extensions/extensions.txt" || true
fi

log "State saved to $AURION_CLOUD_ROOT"
