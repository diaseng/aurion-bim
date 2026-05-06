# Aurion BIM

Aurion BIM is a BIM platform with frontend authoring, backend orchestration, engine modules, remote QA, and Hugging Face demo packaging.

## Remote-First Contract

- GitHub is the source of truth.
- Local machines are editing/runtime environments only.
- Colab is an auxiliary remote execution environment.
- Hugging Face Spaces receives derived demo builds only.
- Scripts must resolve paths from the repository root and must not depend on a user-specific local path.

## Quick Start

```bash
git clone <repo>
cd aurion_bim
npm install
npm run build
npm test
```

For local development:

```bash
scripts/dev/start_local.sh
scripts/dev/stop_local.sh
```

On Windows:

```cmd
scripts\dev\start_local.cmd
scripts\dev\stop_local.cmd
```

## Validation

```bash
npm run build
npx tsc --noEmit
npm test
npx playwright test
```

CI wrappers are available in `scripts/ci/`:

```bash
bash scripts/ci/build.sh
bash scripts/ci/test.sh
bash scripts/ci/playwright.sh
bash scripts/ci/package_hf.sh
```

## Repository Layout

- `frontend/` - Vite/React frontend.
- `backend/` - backend boundary placeholder for future extracted services.
- `apps/` - Python application modules and backend orchestrator.
- `docs/` - product, architecture, pipeline, and validation docs.
- `tests/` - Python tests and integration validation.
- `deploy/` - deployment targets, including Hugging Face demo folders.
- `scripts/` - local, CI, and deploy automation.
- `tools/` - developer and generation tools.
- `notebooks/` - Colab remote execution notebooks.

## Environment

Copy `.env.example` to `.env` locally when needed. Never commit `.env`, tokens, private credentials, generated logs, `node_modules`, `dist`, `build`, or runtime artifacts.

## Pipeline Docs

- `docs/pipeline/github_remote_development.md`
- `docs/pipeline/colab_remote_development.md`
- `docs/pipeline/hf_deploy_from_github.md`
- `docs/pipeline/blender_headless_remote.md`
