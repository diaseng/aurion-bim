# Persistent Workspace Validation

## Static Implementation Status

- Persistent Drive structure: implemented in `scripts/colab/restore_state.sh`.
- VSCode state restore/save: implemented in `restore_state.sh` and `save_state.sh`.
- Extension install and persistence: implemented in `bootstrap_workspace.sh`.
- SSH-based GitHub auth persistence: implemented in `restore_state.sh`.
- Git config persistence and aliases: implemented in `restore_state.sh` and `save_state.sh`.
- Repo persistence and sync: implemented in `bootstrap_workspace.sh`.
- code-server launch: implemented in `bootstrap_workspace.sh`.
- Preview runner: implemented in `scripts/colab/start_preview.sh`.
- Validation runner: implemented in `scripts/colab/validate_workspace.sh`.
- One-click notebook: implemented in `notebooks/aurion_oneclick_workspace.ipynb`.
- Master notebook: implemented in `notebooks/aurion_persistent_colab_workspace.ipynb`.
- Codex operational prompt: implemented in `prompts/codex_cloud_operational.md`.

## Runtime Validation

Run this inside Colab after bootstrap:

```bash
cd /content/drive/MyDrive/AurionCloud/repos/aurion-bim
bash scripts/colab/validate_workspace.sh
```

The generated runtime validation report is stored outside the repository at:

```text
/content/drive/MyDrive/AurionCloud/reports/persistent_workspace_validation.md
```

## READY Gate

The workstation can be classified as READY FOR PERSISTENT CLOUD WORKSTATION when a fresh Colab session can:

- mount Google Drive
- restore VSCode config and user data
- restore extensions
- authenticate GitHub through persistent SSH
- sync `main` from GitHub
- open `Aurion.code-workspace`
- start the Aurion preview
- run validation and generate a report
