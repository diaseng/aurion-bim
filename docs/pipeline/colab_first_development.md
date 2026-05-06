# Colab-First Development

## Decision

GitHub Actions is temporarily blocked by billing or spending-limit constraints. Until Actions is available again, GitHub remains the source of truth and Colab is the remote runner.

This means:

- GitHub stores source code, pipeline scripts, prompts, notebooks, and reports.
- Colab clones `main` from GitHub and runs the versioned scripts.
- The Hugging Face package is a derived build from the real frontend, not a parallel demo tree.
- No Colab script may depend on `C:/Users`, OneDrive, or any local workstation path.

## Clone The Private Repo In Colab

Use a notebook cell with `getpass` so the token is not printed:

```python
from getpass import getpass
from pathlib import Path
from urllib.parse import quote
import os
import subprocess

repo = "engcleber10-del/aurion-bim"
target = Path("/content/aurion-bim")
token = getpass("GitHub token (not displayed): ")
clone_url = f"https://x-access-token:{quote(token)}@github.com/{repo}.git"

if target.exists():
    subprocess.run(["git", "-C", str(target), "fetch", "origin"], check=True)
    subprocess.run(["git", "-C", str(target), "checkout", "main"], check=True)
    subprocess.run(["git", "-C", str(target), "pull", "--ff-only", "origin", "main"], check=True)
else:
    subprocess.run(["git", "clone", "--branch", "main", clone_url, str(target)], check=True)

del token, clone_url
os.chdir(target)
```

## Setup

```bash
bash scripts/colab/setup_colab.sh
```

The setup script installs npm dependencies, Python requirements when present, Playwright Chromium, and prepares:

- `docs/reports/`
- `artifacts/colab/`

## Build And Test

```bash
bash scripts/colab/run_build.sh
bash scripts/colab/run_tests.sh
bash scripts/colab/run_playwright.sh
```

Full validation:

```bash
bash scripts/colab/run_full_validation.sh
```

This runs:

- `npm run build`
- `npx tsc --noEmit`
- `npm test`
- `npx playwright test`

## Hugging Face Package

```bash
bash scripts/colab/package_hf.sh
```

The script calls the existing source-of-truth package flow in `scripts/ci/package_hf.sh`. It prepares `deploy/hf_space_publish` or the configured deploy directory from the real frontend build.

Publishing only happens when both variables are set:

```bash
export AURION_HF_REPO_ID="owner/space-name"
export HF_TOKEN="..."
```

If either value is missing, the package is created and publication is skipped.

## Blender Headless

The Colab-ready Blender helpers live in `tools/blender_headless/` and can be run when a Blender executable is available:

```bash
blender -b -P tools/blender_headless/generate_furniture.py -- --output artifacts/colab/blender_headless/furniture.glb
blender -b -P tools/blender_headless/generate_pool.py -- --output artifacts/colab/blender_headless/pool.glb
blender -b -P tools/blender_headless/render_thumbnail.py -- --output artifacts/colab/blender_headless/thumbnail.png
```

## Sprint 121

Use `notebooks/aurion_colab_sprint121.ipynb` after the GitHub audit is clean. The notebook clones `main`, runs full validation, loads the Vesta documentation/state/parametric modules, and writes a reduced prompt to `artifacts/colab/sprint121_reduced_prompt.md`.

Sprint 121 starts from:

- `prompts/sprint121_view_sheet_system.md`
- `frontend/src/modules/shared/vestaDocumentationEngine.ts`
- `frontend/src/state/projectStore.ts`
- `frontend/src/modules/shared/vestaParametricCore.ts`
