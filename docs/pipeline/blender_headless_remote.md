# Blender Headless Remote

Blender jobs should run from the cloned repository root and write outputs to relative artifact folders.

Blender is the heavy Colab runtime for:

- generating thumbnails
- converting assets
- generating proxies
- decimation
- scene cleanup
- fast demo renders
- visual validation

Local absence of Blender must not block product sprint closure. Record `COLAB_HEAVY_VALIDATION_REQUIRED` when heavy asset processing cannot run locally.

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

## Asset Pipeline Stubs

The safe stubs in `tools/asset_pipeline/` prepare the future Blender-backed pipeline:

```bash
python tools/asset_pipeline/generate_proxy.py --input sample.glb --out artifacts/asset_pipeline/sample
python tools/asset_pipeline/decimate_mesh.py --input sample.glb --out artifacts/asset_pipeline/sample --ratio 0.5
python tools/asset_pipeline/optimize_textures.py --input textures --out artifacts/asset_pipeline/sample --max-size 1024
python tools/asset_pipeline/cleanup_scene.py --input sample.glb --out artifacts/asset_pipeline/sample
python tools/asset_pipeline/generate_thumbnail.py --input sample.glb --out artifacts/asset_pipeline/sample
```
