# Aurion BIM — Chat Handoff for Sprint 122

## Purpose

This document is the handoff report for continuing the Aurion BIM project in a new ChatGPT conversation and proceeding with Sprint 122 using the cloud-first pipeline.

## Current classification

```text
CANONICAL_DOCS_LOCK_COMPLETE
READY_FOR_COLAB_VSCODE_PIPELINE
```

The next target classification is:

```text
READY_FOR_SPRINT_122_COLAB_VSCODE_HF
```

This target requires validating the full operational loop:

```text
VSCode Web in Colab → Codex implementation → validation → commit/push GitHub → HF update/package
```

## Official repository

```text
GitHub: https://github.com/engcleber10-del/aurion-bim.git
Repo: engcleber10-del/aurion-bim
Branch: main
Source of truth: GitHub
```

## Canonical pipeline decisions

```text
GitHub = source of truth
Google Colab = execution/runtime
/content/aurion-bim-runtime = clean execution clone
Google Drive / AurionCloud = persistence, cache, state and reports
VSCode Web / code-server = remote IDE
Cloudflare Tunnel = official tunnel method
Codex = implementation agent inside VSCode Web
ChatGPT = strategic copilot, sprint author and auditor
Local LLM = analysis and prompt-preparation layer
Hugging Face = public demo derived from real product build
Android = lightweight command and monitoring layer
```

## Critical rule

```text
DEMO IS NOT A SEPARATE PRODUCT.
HF demo must be a derived build of the real product.
No parallel demo.
No HF-only patch.
No local-only source of truth.
```

## Canonical files already locked

```text
docs/reports/colab_vscode_cloudflare_pipeline_report.md
docs/pipeline/aurion_pipeline_roadmap.md
docs/roadmap/aurion_master_roadmap.md
prompts/operational/codex_colab_master_rules.md
docs/ai/minerva_training_roadmap.md
docs/bim/aurion_element_creator.md
docs/integrations/3d_warehouse_strategy.md
```

## Recent canonical commits

```text
9a0b145 docs: record Colab VSCode Cloudflare pipeline decision
9c014e4 docs: add Codex Colab master rules
5c9207e docs: lock canonical pipeline roadmap
583cb75 docs: update aurion master roadmap canonically
5657d9b docs: lock Minerva training roadmap canonically
e359505 docs: lock Aurion Element Creator canonically
f7dcff9 docs: lock 3D Warehouse asset strategy canonically
```

## Cloudflare Tunnel decision

Cloudflare Tunnel is now the official method to open VSCode Web/code-server inside Colab.

Fallback order:

```text
1. Cloudflare Tunnel
2. Colab native proxy
3. LocalTunnel
4. VSCode local only as emergency
```

Reason:

```text
Colab native proxy produced unstable redirects/404.
LocalTunnel returned security gate and 503.
Cloudflare Tunnel successfully opened the VSCode Web UI.
```

## Official Colab paths

```text
/content/aurion-bim-runtime
```

is the clean execution clone.

```text
/content/drive/MyDrive/AurionCloud
```

is persistence/cache/state/reports.

Do not run standard build/test/Codex work directly from the Drive clone unless a sprint explicitly requires it.

## Always start VSCode Web in Colab with Cloudflare

Run this from a Colab cell:

```bash
%cd /content/aurion-bim-runtime

!pkill -f code-server || true
!pkill -f cloudflared || true
!pkill -f "lt --port" || true

!wget -q -O /usr/local/bin/cloudflared https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64
!chmod +x /usr/local/bin/cloudflared
!cloudflared --version

!nohup code-server \
  --bind-addr 0.0.0.0:8093 \
  --auth none \
  --disable-telemetry \
  /content/aurion-bim-runtime \
  > /content/code-server-8093.log 2>&1 &

!sleep 5

!nohup cloudflared tunnel --url http://127.0.0.1:8093 \
  > /content/cloudflared-8093.log 2>&1 &

!sleep 12

!echo "===== CODE SERVER LOG ====="
!tail -n 40 /content/code-server-8093.log

!echo "===== CLOUDFLARE LOG ====="
!cat /content/cloudflared-8093.log

!echo "===== URL ====="
!grep -o 'https://[-a-zA-Z0-9.]*trycloudflare.com' /content/cloudflared-8093.log | tail -n 1
```

Open the printed `trycloudflare.com` URL in the browser.

## Initial checks inside VSCode Web terminal

After opening VSCode Web, run:

```bash
pwd
git status --short
git log --oneline --decorate -8
git remote -v
```

Expected:

```text
pwd = /content/aurion-bim-runtime
branch = main
origin = https://github.com/engcleber10-del/aurion-bim.git or authenticated equivalent
```

If lockfiles are dirty due to prior npm/Rollup repair, run:

```bash
git restore package-lock.json frontend/package-lock.json
git status --short
```

No sprint should start with unexplained dirty state.

## Validation gates before Sprint 122

Run:

```bash
npm run build
npx tsc --noEmit
npm test
npm run build:demo
npm run playwright
```

Previous Colab validation already showed Playwright passing:

```text
3 tests passed
- demo_flow.spec.ts
- sprint121_sheet_system.spec.ts
- vesta_wall_polyline.spec.ts
```

## Sprint 122 target

Sprint 122 should start from:

```text
prompts/sprint122_colab_vscode_pdf_print.md
```

Expected theme:

```text
AURION BIM — SPRINT 122
PDF / PRINT / SHEET PERSISTENCE / HF UPDATE
MODE: COLAB + VSCode Web + Cloudflare Tunnel + Codex
```

Core goals:

```text
1. persist custom sheets
2. export PDF/print from sheet system
3. title block templates
4. HF package/update from product build
5. reports under docs/reports
6. validation in Colab runtime
```

## Required Codex rules for Sprint 122

Codex must:

```text
- work only in the real repository
- not create a parallel demo
- not hardcode tokens
- not commit secrets
- begin with git status and git fetch
- read canonical pipeline docs
- generate sprint reports
- run validation
- commit/push to origin/main or create a PR if safer
- run/package HF update if secrets exist
```

## Required reports for Sprint 122

```text
docs/reports/sprint122_initial_audit.md
docs/reports/sprint122_pdf_print_implementation.md
docs/reports/sprint122_sheet_persistence.md
docs/reports/sprint122_validation.md
docs/reports/sprint122_hf_update.md
docs/reports/sprint122_final.md
```

## HF rule

Expected runtime variables:

```text
HF_TOKEN
AURION_HF_REPO_ID=cadeng/aurion-bim-demo
```

Command after approved sprint:

```bash
bash scripts/colab/hf_update_after_sprint.sh
```

If variables are missing, classify as:

```text
NEEDS_SECRET
```

This is not a hidden failure.

## Local LLM / Minerva direction

Local LLM and Minerva are support layers only.

```text
Local LLM = summarize logs, prepare prompts, inspect reports, support RAG
Minerva = future grounded internal Aurion assistant
Codex = implementation agent
ChatGPT = strategic auditor and sprint generator
```

Do not give secrets to local LLMs.

## Next chat opening instruction

Paste this handoff into the new chat and say:

```text
Vamos continuar o Aurion BIM no Sprint 122. Use este handoff como fonte de verdade do pipeline. Primeiro gere o prompt Sprint 122 para Codex no VSCode Web do Colab, depois vamos validar execução e HF.
```
