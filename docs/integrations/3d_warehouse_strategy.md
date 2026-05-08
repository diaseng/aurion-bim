# 3D Warehouse Strategy

## Canonical status

`ASSET_IMPORT_STRATEGY_LOCKED`

## Mission

Aurion supports controlled external asset ingestion to accelerate catalog growth while preserving licensing, authorship, performance, and BIM consistency.

## Source policy

Allowed sources may include:

- user-owned SketchUp assets;
- user-created assets;
- licensed third-party libraries;
- internally generated Blender assets.

Never redistribute protected content without permission.

## Licensing rules

Mandatory:

- preserve provenance;
- preserve source metadata;
- store license notes;
- mark origin;
- block redistribution when prohibited.

## Conversion pipeline

External geometry ingestion pipeline:

```text
import → inspect → license check → normalize → optimize → proxy → thumbnail → metadata → catalog registration
```

## Candidate formats

Current / candidate formats:

- SKP (via tooling bridge)
- DAE
- OBJ
- FBX
- GLTF / GLB
- USDZ (future)

## Performance rules

Imported assets must be checked for:

- polygon count;
- texture size;
- missing materials;
- invalid transforms;
- scale normalization;
- origin normalization.

Generate:

- lightweight viewport proxy;
- thumbnail;
- catalog metadata.

## BIM rules

Imported geometry is not automatically BIM.

To become Aurion-native BIM content it must:

- map to a Family/Type schema;
- receive metadata;
- receive category assignment;
- define hosting behavior when needed;
- pass validation.

## Blender integration

Blender headless is the preferred optimization bridge for:

- conversion;
- decimation;
- thumbnail rendering;
- proxy generation;
- cleanup.

## Expected outputs

```text
assets/imports/
assets/proxies/
assets/thumbnails/
catalogs/imported_assets.json
docs/integrations/asset_ingestion_pipeline.md
```
