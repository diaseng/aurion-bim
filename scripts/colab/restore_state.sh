#!/usr/bin/env bash
set -euo pipefail

AURION_CLOUD_ROOT="${AURION_CLOUD_ROOT:-/content/drive/MyDrive/AurionCloud}"
VSCODE_ROOT="$AURION_CLOUD_ROOT/vscode"
GIT_ROOT="$AURION_CLOUD_ROOT/git"

log() {
  printf '[restore-state] %s\n' "$*"
}

ensure_dir() {
  mkdir -p "$1"
}

copy_dir_if_present() {
  local src="$1"
  local dst="$2"
  if [[ -d "$src" ]]; then
    ensure_dir "$dst"
    rsync -a "$src"/ "$dst"/
  fi
}

ensure_dir "$VSCODE_ROOT/config"
ensure_dir "$VSCODE_ROOT/extensions"
ensure_dir "$VSCODE_ROOT/user-data"
ensure_dir "$VSCODE_ROOT/workspace"
ensure_dir "$VSCODE_ROOT/snippets"
ensure_dir "$VSCODE_ROOT/settings"
ensure_dir "$VSCODE_ROOT/cache"
ensure_dir "$GIT_ROOT/config"
ensure_dir "$GIT_ROOT/credentials"
ensure_dir "$GIT_ROOT/ssh"
ensure_dir "$AURION_CLOUD_ROOT/repos"
ensure_dir "$AURION_CLOUD_ROOT/artifacts"
ensure_dir "$AURION_CLOUD_ROOT/logs"
ensure_dir "$AURION_CLOUD_ROOT/reports"
ensure_dir "$AURION_CLOUD_ROOT/notebooks"
ensure_dir "$AURION_CLOUD_ROOT/bootstrap"

ensure_dir "$HOME/.config/code-server"
ensure_dir "$HOME/.local/share/code-server"
ensure_dir "$HOME/.ssh"
chmod 700 "$HOME/.ssh"

copy_dir_if_present "$VSCODE_ROOT/config" "$HOME/.config/code-server"
copy_dir_if_present "$VSCODE_ROOT/user-data/User/snippets" "$HOME/.local/share/code-server/User/snippets"
copy_dir_if_present "$VSCODE_ROOT/user-data/User/globalStorage" "$HOME/.local/share/code-server/User/globalStorage"
copy_dir_if_present "$VSCODE_ROOT/user-data/User/workspaceStorage" "$HOME/.local/share/code-server/User/workspaceStorage"
copy_dir_if_present "$VSCODE_ROOT/snippets" "$HOME/.local/share/code-server/User/snippets"
copy_dir_if_present "$GIT_ROOT/ssh" "$HOME/.ssh"

if [[ -f "$GIT_ROOT/config/gitconfig" ]]; then
  cp "$GIT_ROOT/config/gitconfig" "$HOME/.gitconfig"
fi

if [[ ! -f "$HOME/.ssh/id_ed25519" ]]; then
  log "No persistent SSH key found. Creating one in Drive."
  ssh-keygen -t ed25519 -N "" -C "aurion-colab-workstation" -f "$HOME/.ssh/id_ed25519" >/dev/null
  rsync -a "$HOME/.ssh"/ "$GIT_ROOT/ssh"/
fi

touch "$HOME/.ssh/known_hosts"
ssh-keyscan github.com >>"$HOME/.ssh/known_hosts" 2>/dev/null || true
sort -u "$HOME/.ssh/known_hosts" -o "$HOME/.ssh/known_hosts"
chmod 600 "$HOME/.ssh/id_ed25519" 2>/dev/null || true
chmod 644 "$HOME/.ssh/id_ed25519.pub" 2>/dev/null || true
chmod 644 "$HOME/.ssh/known_hosts" 2>/dev/null || true
rsync -a "$HOME/.ssh"/ "$GIT_ROOT/ssh"/

git config --global user.name "${GIT_USER_NAME:-Aurion Colab}"
git config --global user.email "${GIT_USER_EMAIL:-aurion-colab@example.com}"
git config --global init.defaultBranch main
git config --global pull.ff only
git config --global alias.co checkout
git config --global alias.st status
git config --global alias.br branch
git config --global alias.lg "log --oneline --decorate --graph --all"
git config --global core.sshCommand "ssh -i $HOME/.ssh/id_ed25519 -o IdentitiesOnly=yes"
cp "$HOME/.gitconfig" "$GIT_ROOT/config/gitconfig"

log "State restored from $AURION_CLOUD_ROOT"
