# Final Local Pipeline Lock HF

## Workflow

HF continuous update is documented in `docs/pipeline/hf_continuous_demo_update.md` and implemented through:

- `scripts/colab/hf_update_after_sprint.sh`
- `scripts/colab/hf_publish_if_ready.sh`
- `scripts/colab/hf_validate_package.sh`

## Secret Policy

- `HF_TOKEN` is read only from runtime environment.
- `AURION_HF_REPO_ID` defaults to `cadeng/aurion-bim-demo` only as a repo identifier, not a secret.
- Missing secrets classify the publish step as `NEEDS_SECRET` and do not fail the sprint if the package exists.

## Current Status

- Product build: PASS
- Typecheck: PASS
- Tests: PASS
- Playwright: PASS
- Demo build: PASS
- HF package/publish script path: implemented
- Live publish: not run locally because secrets are runtime-only

Classification: `NEEDS_SECRET` for publish, `READY_FOR_HF` for package workflow.
