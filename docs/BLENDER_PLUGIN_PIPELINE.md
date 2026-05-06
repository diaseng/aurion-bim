# Blender Plugin Pipeline

## Scope

- Bonsai / IfcOpenShell: IFC import-export, BIM metadata, OpenBIM bridge.
- Sverchok: procedural family generation, configurable geometry graphs, repeatable parametric assets.
- BlenderGIS: terrain context, DEM / GeoTIFF alignment, projected image workflows.

## SAFE MODE

- Current environment has no Blender binary on PATH, so Sprint 48 uses template-backed and trimesh-parametric fallbacks.
- The pipeline remains compatible with future Blender headless execution; job folders and generated metadata are already emitted.

## Intended Usage

- real catalog family generation
- landscape/context asset generation
- terrain triangulation and projected satellite studies
- future solar/shadow and energy simulation support
