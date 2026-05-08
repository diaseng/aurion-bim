# Aurion Pipeline Roadmap

## Principles

- GitHub is the source of truth.
- Colab Persistent VSCode is the default workstation.
- HF demo is a derived public showcase.
- Every sprint produces documentation under `docs/reports/`.
- No parallel demo, no parallel product, no committed secrets.
- GitHub Actions can help, but must not be a required manual gate.

## Sprint Order

1. Open Colab Persistent Workspace.
2. Run `git pull --ff-only origin main`.
3. Read `contexts/aurion_master_context.md`.
4. Read `contexts/aurion_rules.json`.
5. Read this roadmap and the current sprint prompt.
6. Execute the sprint with Codex.
7. Run validation.
8. Generate reports.
9. Commit and push.
10. Build the demo.
11. Package and publish HF when secrets exist.
12. Update roadmap and progress reports.

## Before Sprint

- Confirm branch `main`.
- Confirm `origin` points to `https://github.com/engcleber10-del/aurion-bim.git` or the SSH equivalent.
- Confirm clean working tree.
- Pull latest `origin/main`.
- Confirm Colab persistent scripts are present.

## During Sprint

- Touch real product code first.
- Keep docs and prompts aligned with implementation.
- Avoid local-only paths and machine-specific assumptions.
- Do not introduce secrets, downloaded protected assets, or generated heavy outputs.

## Validation

- `npm run build`
- `npx tsc --noEmit`
- `npm test`
- `npm run playwright`
- `npm run build:demo`
- `bash scripts/colab/validate_workspace.sh` in Colab

## Publication

- Run `bash scripts/colab/hf_update_after_sprint.sh`.
- If `HF_TOKEN` and `AURION_HF_REPO_ID` exist, publish.
- If secrets are missing, keep the package and classify `NEEDS_SECRET`.

## Closure

No sprint closes without:

- initial audit report
- implementation report
- validation report
- HF update report
- final report
- commit pushed to `origin/main`
