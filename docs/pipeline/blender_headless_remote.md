# Blender Headless Remote

Blender jobs should run from the cloned repository root and write outputs to relative artifact folders.

## Colab

Use:

```text
notebooks/aurion_blender_headless.ipynb
```

The notebook installs Blender, clones the repo, runs environment verification, and executes:

```bash
python tools/blender/run_blender_headless.py --root . --out artifacts/blender_headless
```

## Local Or Runner

```bash
export BLENDER_EXE=blender
python tools/blender/verify_blender_environment.py
python tools/blender/run_blender_headless.py --root . --out artifacts/blender_headless
```

Windows:

```cmd
set BLENDER_EXE=blender
python tools\blender\verify_blender_environment.py
python tools\blender\run_blender_headless.py --root . --out artifacts\blender_headless
```

Reports should be written under `docs/reports`; generated `.glb`, screenshots, and temporary outputs should go under `artifacts/`.
