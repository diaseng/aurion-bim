# GitHub Source Of Truth Signoff

Generated: 2026-05-06

## Decision

The current Aurion BIM root was initialized as the official Git source root on branch `main`. Nested repositories are treated as external/local copies and are ignored by the root repo:

- `deploy/hf_space_publish/`
- `aurion-bim-legal-clone/`
- legacy local copies `aurion-bim/` and `aurion-bim-1/`

The root repository must not mix nested repository history or commit nested `.git` folders.

## Main Files Added

- Root npm/CI entrypoint: `package.json`, `package-lock.json`, `tsconfig.json`, `playwright.config.ts`.
- GitHub workflows: `.github/workflows/build.yml`, `.github/workflows/test.yml`, `.github/workflows/playwright.yml`, `.github/workflows/hf_deploy.yml`.
- Remote-first scripts: `scripts/dev/`, `scripts/ci/`, `scripts/deploy/`.
- Colab notebooks: `notebooks/aurion_remote_setup.ipynb`, `notebooks/aurion_blender_headless.ipynb`, `notebooks/aurion_qa_remote.ipynb`.
- Pipeline docs: `docs/pipeline/github_remote_development.md`, `docs/pipeline/colab_remote_development.md`, `docs/pipeline/hf_deploy_from_github.md`, `docs/pipeline/blender_headless_remote.md`, `docs/pipeline/github_secrets.md`.
- Migration report: `docs/reports/github_remote_migration.md`.

## Sanitization

- `.env`, `.env.*`, dependency folders, builds, caches, logs, test outputs, runtime artifacts, nested repos, large IFC/XLSX/ZIP/EXE files, and SINAPI PDFs are ignored.
- Local runtime state under `aurion_data/` was kept out of the initial commit where it represents audit logs, generated events, auth keys, collaboration state, job/artifact output, backups, or per-project budget state.
- Local path scan for workstation-specific Windows/OneDrive paths passed for operational files.
- Secret scan found only variable names, placeholders, environment-variable reads, and test tokens. No real HF token, OpenAI key, password, or credential value was identified.
- Docker Compose password defaults were replaced with required environment variables.

## Validation Already Run

| Command | Status | Notes |
| --- | --- | --- |
| `npm install` | pass | Root workspace install succeeded. |
| `npm run build` | pass | Vite warns about chunks over 500 kB. |
| `npx tsc --noEmit` | pass | Root TypeScript check passed. |
| `npm test` | pass | 31 files, 124 tests passed after fixing quick actions. |
| `npx playwright test` | pass | 2 E2E tests passed. |
| `scripts\deploy\publish_hf.cmd` | pass | HF package built locally; publish skipped because `AURION_HF_REPO_ID` was not set. |
| `bash scripts/ci/package_hf.sh` | not run locally | `bash` is unavailable on this Windows machine; intended for Linux/Colab/GitHub Actions. |

## Known Notes

- `npm install` reported 15 existing npm audit findings: 7 moderate and 8 high. They were not auto-fixed because that can introduce dependency changes outside this Git migration.
- The Hugging Face demo is a derived package. Real publication must happen from GitHub pipeline with `HF_TOKEN` and `AURION_HF_REPO_ID` configured outside the repo.
- GitHub remote URL was not provided in this workspace, so push must wait until `origin` is configured with the official repository URL.
