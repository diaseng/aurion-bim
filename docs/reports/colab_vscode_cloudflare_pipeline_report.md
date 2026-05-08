# Colab VSCode Cloudflare Pipeline Report

## Status

Cloudflare Tunnel is now the official tunnel method for the Aurion BIM Colab VSCode workflow.

Current classification: `READY_FOR_COLAB_VSCODE_PIPELINE`.

The final classification `READY_FOR_SPRINT_122_COLAB_VSCODE_HF` is reserved for the moment when the full loop is validated from inside VSCode Web:

1. edit a real repository file;
2. commit and push to GitHub;
3. run build/test/demo validation;
4. package/update the Hugging Face public demo.

## Repository

- Official repository: `https://github.com/engcleber10-del/aurion-bim.git`
- Repository full name: `engcleber10-del/aurion-bim`
- Branch: `main`
- GitHub is the source of truth.

## Official Cloud Workflow

```text
GitHub = source of truth
Google Colab = remote runtime/workstation
/content/aurion-bim-runtime = clean execution clone
Google Drive / AurionCloud = persistence, cache, reports and state
VSCode Web / code-server = remote IDE
Cloudflare Tunnel = official access tunnel
Codex = implementation agent inside VSCode Web
ChatGPT = strategic copilot, sprint author and auditor
Local LLM in Colab = heavy analysis/RAG/support layer
Hugging Face = public demo derived from the real product build
Android = lightweight command and monitoring layer
```

## Frozen Decision

```text
Cloudflare Tunnel = official method for opening VSCode Web/code-server on Colab.
Colab native proxy = fallback only.
LocalTunnel = secondary fallback only.
VSCode local = emergency only.
```

## Why Cloudflare Tunnel Became Official

Observed results during Colab validation:

- Colab native proxy produced unstable redirects and 404 behavior with code-server.
- Port 8080 conflicted with an existing Node process.
- code-server on ports 8090 and 8091 responded locally, but Colab proxy did not reliably open the UI.
- LocalTunnel showed a security gate and later returned `503 - Tunnel Unavailable`.
- Cloudflare Tunnel successfully created a public `trycloudflare.com` URL and the VSCode Web interface loaded.

Therefore, Cloudflare Tunnel is the default method from Sprint 122 onward.

## Official VSCode Web Start Procedure

Run from Colab:

```bash
cd /content/aurion-bim-runtime

pkill -f code-server || true
pkill -f cloudflared || true
pkill -f "lt --port" || true

wget -q -O /usr/local/bin/cloudflared https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64
chmod +x /usr/local/bin/cloudflared
cloudflared --version

nohup code-server \
  --bind-addr 0.0.0.0:8093 \
  --auth none \
  --disable-telemetry \
  /content/aurion-bim-runtime \
  > /content/code-server-8093.log 2>&1 &

sleep 5

nohup cloudflared tunnel --url http://127.0.0.1:8093 \
  > /content/cloudflared-8093.log 2>&1 &

sleep 12

cat /content/cloudflared-8093.log
```

Extract URL:

```bash
grep -o 'https://[-a-zA-Z0-9.]*trycloudflare.com' /content/cloudflared-8093.log | tail -n 1
```

Open the printed `trycloudflare.com` URL in the browser.

## Confirmed Working Example

A Cloudflare quick tunnel was successfully created and registered. Example URL generated during validation:

```text
https://wars-pieces-ultimately-jurisdiction.trycloudflare.com
```

## Runtime Rule

Drive is persistence. `/content` is execution.

```text
/content/drive/MyDrive/AurionCloud/repos/aurion-bim = persistent clone/cache, but not the preferred execution location
/content/aurion-bim-runtime = clean runtime clone used for build/test/Codex work
```

Reason: running directly from Google Drive caused permission/interpreter issues and working tree noise. The runtime clone in `/content` is cleaner and faster.

## Git Hygiene Before Every Sprint

Inside VSCode Web terminal:

```bash
pwd
git status --short
git log --oneline -5
```

Expected working directory:

```text
/content/aurion-bim-runtime
```

Before implementation, clean transient lockfile changes caused by Colab dependency repair:

```bash
git restore package-lock.json frontend/package-lock.json
git status --short
```

No sprint starts with a dirty working tree unless the dirtiness is intentionally part of that sprint.

## Codex Operating Model

Codex is used inside VSCode Web as the implementation agent.

Official flow:

```text
ChatGPT generates the sprint prompt.
The user pastes the sprint into Codex inside VSCode Web.
Codex edits the real repository code.
Codex generates/updates sprint reports.
Codex runs validation.
Codex prepares commit/push.
ChatGPT audits outputs and decides the next step.
```

Codex rules:

```text
Always begin with git status and git fetch/pull.
Always read contexts/aurion_master_context.md when present.
Always read contexts/aurion_rules.json when present.
Always follow docs/pipeline/aurion_pipeline_roadmap.md and docs/roadmap/aurion_master_roadmap.md.
Always modify real product code, not a parallel demo.
Always generate docs/reports/sprintXXX_*.md.
Always validate before commit/push.
Always update/package HF after approved sprint when secrets exist.
```

## Local AI Layer in Colab

Local LLMs in Colab are support tools, not the source of truth.

Approved uses:

```text
summarize long reports
analyze logs
prepare prompts for Codex
auditing/refactor suggestions
RAG over project docs
support Minerva training dataset preparation
analyze BIM families/catalogs/assets
assist asset optimization pipeline
```

Rules:

```text
Local AI does not commit by itself.
Local AI does not publish HF.
Local AI does not replace tests.
Local AI does not receive secrets.
Local AI works over files from the GitHub/Colab runtime.
```

Suggested model families for later notebooks:

```text
Qwen Coder
DeepSeek Coder
Codestral-style coder models
small/quantized GGUF models when suitable
```

## Minerva Direction

Minerva is the future Aurion internal AI assistant.

Scope:

```text
BIM assistant
documentation assistant
QA assistant
sprint summarizer
Codex prompt assistant
family/type creator assistant
Saturno/quantities assistant
project consistency auditor
```

Phases:

```text
1. RAG without fine-tuning
2. supervised lightweight dataset
3. internal evaluation
4. optional fine-tuning only with clean data
5. product integration
```

## Hugging Face Demo Rule

The HF demo is always a derivative of the real product build.

```text
No parallel HF demo code.
No HF-only fixes.
No manual patching outside the product source.
```

Expected variables in Colab runtime:

```text
HF_TOKEN
AURION_HF_REPO_ID=cadeng/aurion-bim-demo
```

Standard command after approved sprint:

```bash
bash scripts/colab/hf_update_after_sprint.sh
```

If secrets are missing, the result should be `NEEDS_SECRET`, not a hidden failure.

## Sprint 122 Entry Criteria

Before Sprint 122:

```bash
git status --short
git restore package-lock.json frontend/package-lock.json
git status --short
npm run build
npx tsc --noEmit
npm test
npm run build:demo
npm run playwright
```

Sprint 122 mode:

```text
AURION BIM — SPRINT 122
PDF / PRINT / SHEET PERSISTENCE / HF UPDATE
MODE: COLAB + VSCode Web + Cloudflare Tunnel + Codex
```

## Current Classification

```text
READY_FOR_COLAB_VSCODE_PIPELINE
```

Pending confirmation before the next classification:

```text
commit/push from VSCode Web
HF update from Colab runtime
```

After both pass:

```text
READY_FOR_SPRINT_122_COLAB_VSCODE_HF
```
