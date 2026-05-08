# Codex Colab Master Rules

## Source of truth

GitHub is the source of truth. The official repository is `engcleber10-del/aurion-bim` on branch `main`.

The real product code is the only implementation target. The Hugging Face demo is a derived build of the real product, never a parallel product.

## Official runtime

The default development environment is Google Colab running a clean runtime clone at:

```text
/content/aurion-bim-runtime
```

Google Drive is only for persistence, cache, reports and state:

```text
/content/drive/MyDrive/AurionCloud
```

Do not run normal build/test work directly from the Google Drive clone unless a sprint explicitly says so.

## VSCode Web access

Cloudflare Tunnel is the official tunnel method for code-server / VSCode Web in Colab.

Fallback order:

1. Cloudflare Tunnel
2. Colab native proxy
3. LocalTunnel
4. VSCode local only for emergency

## Before every sprint

Run:

```bash
pwd
git status --short
git fetch origin
git log --oneline --decorate -5
git restore package-lock.json frontend/package-lock.json
git status --short
```

A sprint must not start with an unexplained dirty working tree.

## Required context files

Before implementation, read when present:

```text
contexts/aurion_master_context.md
contexts/aurion_context_for_llm.md
contexts/aurion_rules.json
docs/pipeline/aurion_pipeline_roadmap.md
docs/roadmap/aurion_master_roadmap.md
```

## Codex role

Codex is the implementation agent inside VSCode Web. ChatGPT generates and audits sprints. Local LLMs summarize, inspect and prepare context. Codex changes the real repository.

## Hard rules

- Do not create a parallel demo.
- Do not patch only the HF package.
- Do not hardcode tokens.
- Do not commit secrets, `.env`, private SSH keys or access tokens.
- Do not depend on `C:/Users`, OneDrive or any local Windows path in operational scripts.
- Do not start a sprint by expanding scope beyond the prompt.
- Do not skip reports.

## Every sprint must produce

At minimum:

```text
docs/reports/sprintXXX_initial_audit.md
docs/reports/sprintXXX_implementation.md
docs/reports/sprintXXX_validation.md
docs/reports/sprintXXX_hf_update.md
docs/reports/sprintXXX_final.md
```

Use the sprint number or canonical sprint name when no numeric sprint applies.

## Validation standard

Run the strongest available validation for the sprint:

```bash
npm run build
npx tsc --noEmit
npm test
npm run build:demo
npm run playwright
```

For Colab-specific work, also run the relevant `scripts/colab/*` validation script.

## HF demo rule

After an approved sprint:

```bash
bash scripts/colab/hf_update_after_sprint.sh
```

If `HF_TOKEN` or `AURION_HF_REPO_ID` are missing, classify as `NEEDS_SECRET` without hiding the condition.

## Local AI rule

Local LLMs in Colab may summarize reports, inspect logs, prepare prompts, support RAG and help Minerva dataset preparation. They do not commit, publish HF, receive secrets or replace validation.

## Final output expected from Codex

Always return:

- final classification
- commit SHA
- files changed
- validations executed
- HF status
- risks remaining
- next recommended sprint
