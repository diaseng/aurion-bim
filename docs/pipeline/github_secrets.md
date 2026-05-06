# GitHub Secrets

GitHub is the source of truth for source code and pipeline definitions. Secret values must live only in GitHub Actions secrets, local environment variables, or platform secret stores.

Do not commit real values to `.env`, `.env.example`, notebooks, workflow files, docs, or deploy folders.

## Required For HF Deploy

Configure these in the GitHub repository before enabling automatic Hugging Face deployment:

| Name | GitHub location | Purpose |
| --- | --- | --- |
| `HF_TOKEN` | Repository secret | Authenticates `huggingface_hub` for Space upload. |
| `AURION_HF_REPO_ID` | Repository variable | Target Space id, for example `<owner>/<space>`. |

## Optional

| Name | GitHub location | Purpose |
| --- | --- | --- |
| `AURION_DEMO_MODE` | Repository variable | Optional flag for demo-specific runtime behavior. |
| `AURION_BUILD_ID` | Repository variable | Optional external build/release identifier. |

## Local Development

Use `.env` locally when needed. `.env` and `.env.*` are ignored by Git, except `.env.example`.

```bash
cp .env.example .env
```

Leave secret values blank in `.env.example`.

## Rotation

Rotate `HF_TOKEN` immediately if it is ever printed in logs, pasted into an issue, committed by mistake, or shared outside the authorized maintainer group.
