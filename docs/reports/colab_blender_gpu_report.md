# Colab Blender GPU Report

Status: planned and versioned.

Output directory:

- `artifacts/blender/`

Expected jobs:

- install Blender when possible;
- run `blender -b`;
- generate catalog thumbnails;
- generate simple parametric furniture;
- generate simple pools/decks;
- export GLTF/GLB.

Failure policy:

Blender failure must be reported but must not block the cloud-first pipeline setup.
