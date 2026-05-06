# Hugging Face Deploy From GitHub

The Hugging Face demo is a derived build of the real frontend. It must not contain parallel product code, secrets, local env files, tokens, or private credentials.

## Package Demo

```bash
bash scripts/ci/package_hf.sh
```

The script builds `frontend/` in demo mode and copies the generated `dist` into `deploy/hf_space_publish/dist` when available, otherwise `deploy/hf_demo/dist`.

## Publish Demo

```bash
export AURION_HF_REPO_ID="<user-or-org>/<space-name>"
export HF_TOKEN="<token-from-secret-store>"
bash scripts/deploy/publish_hf.sh
```

Windows:

```cmd
set AURION_HF_REPO_ID=<user-or-org>/<space-name>
set HF_TOKEN=<token-from-secret-store>
scripts\deploy\publish_hf.cmd
```

In GitHub Actions, set:

- Secret: `HF_TOKEN`
- Variable: `AURION_HF_REPO_ID`

The workflow is `.github/workflows/hf_deploy.yml`.

## Safety

The package script refuses secret-like files such as `.env`, `.pem`, `.key`, `*token*`, and `*secret*` inside the target demo folder.
