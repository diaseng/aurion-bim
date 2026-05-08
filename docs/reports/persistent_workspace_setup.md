# Persistent Cloud VSCode Workstation Setup

## Classification

Target: READY FOR PERSISTENT CLOUD WORKSTATION.

Aurion BIM uses GitHub as source of truth and Google Colab as the remote runtime/workstation. The HF demo remains a derived build from product code.

## Persistent Drive Layout

The bootstrap creates and maintains:

```text
/content/drive/MyDrive/AurionCloud/
├── vscode/
│   ├── config/
│   ├── extensions/
│   ├── user-data/
│   ├── workspace/
│   ├── snippets/
│   ├── settings/
│   └── cache/
├── git/
│   ├── config/
│   ├── credentials/
│   └── ssh/
├── repos/
│   └── aurion-bim/
├── artifacts/
├── logs/
├── reports/
├── notebooks/
└── bootstrap/
```

## Entry Points

- `notebooks/aurion_persistent_colab_workspace.ipynb`: documented master notebook.
- `notebooks/aurion_oneclick_workspace.ipynb`: one-cell bootstrap.
- `scripts/colab/bootstrap_workspace.sh`: full restore, sync, install, VSCode, preview flow.

## Authentication

The workstation uses persistent SSH stored in Drive under `git/ssh/`.

The private key is never committed to the repository. On first run, if the SSH key does not exist, `restore_state.sh` creates one and `bootstrap_workspace.sh` prints the public key when GitHub access is not ready. Add that public key to GitHub once; future sessions reuse it automatically.

## VSCode Persistence

The bootstrap starts `code-server` with:

- extensions dir: `vscode/extensions`
- user data dir: `vscode/user-data`
- workspace file: `Aurion.code-workspace`
- bind address: `0.0.0.0:8080`
- auth: `none`, intended only behind the Colab proxy

`save_state.sh` copies runtime config, user data, snippets, SSH config, Git config, and extension list back into Drive.

## Repo Sync

The default repository URL is:

```text
git@github.com:engcleber10-del/aurion-bim.git
```

The repo is persisted at:

```text
/content/drive/MyDrive/AurionCloud/repos/aurion-bim/
```

Existing clones are updated with `git fetch`, `git checkout main`, and `git pull --ff-only`. Local changes are not discarded automatically.

## Preview

`scripts/colab/start_preview.sh` installs missing Node dependencies, starts the Vite preview on port `3000`, saves logs to Drive, and prints the Colab proxy URL.

## Validation

`scripts/colab/validate_workspace.sh` runs:

- `npm ci`
- `npm run build`
- `npx tsc --noEmit`
- `npm test`
- `npm run playwright`
- `npm run build:demo`

The runtime report is written to:

```text
/content/drive/MyDrive/AurionCloud/reports/persistent_workspace_validation.md
```
