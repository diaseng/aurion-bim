# AURION BIM — 3D WAREHOUSE / EXTERNAL ASSET INTEGRATION STRATEGY

## Canonical status

`WAREHOUSE_INTEGRATION_CANONICAL_LOCKED`

Sprint: `123`

## Mission

Aurion supports controlled external asset ingestion to accelerate catalog growth while preserving licensing, authorship, performance, UX and BIM consistency.

## Core rule

```text
external asset != canonical BIM object
```

Imported geometry is reference content until normalized and reviewed.

## Source policy

Allowed sources may include:

- user-owned SketchUp assets;
- user-created assets;
- licensed third-party libraries;
- internally generated Blender assets;
- demo-safe curated assets.

Never redistribute protected content without permission.

## Supported ecosystems

Current / target ecosystems:

- SketchUp 3D Warehouse
- internal curated libraries
- Blender-generated libraries
- future manufacturer libraries
- future furniture/equipment libraries

## Licensing rules

Mandatory:

- preserve provenance;
- preserve source metadata;
- store license notes;
- mark origin;
- block redistribution when prohibited;
- human review for ambiguous cases.

Rule:

```text
unverified license = blocked asset
```

## Conversion pipeline

External geometry ingestion pipeline:

```text
import
→ inspect
→ license check
→ normalize
→ optimize
→ proxy
→ thumbnail
→ metadata
→ catalog registration
→ optional family conversion
```

## Candidate formats

- SKP (tool bridge)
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
- origin normalization;
- viewport suitability.

Generate:

- lightweight viewport proxy;
- thumbnail;
- catalog metadata.

Rule:

```text
heavy source asset must not degrade product UX
```

## BIM rules

Imported geometry is not automatically BIM.

To become Aurion-native BIM content it must:

- map to a Family/Type schema;
- receive metadata;
- receive category assignment;
- define hosting behavior when needed;
- pass validation;
- integrate with Saturno/Mercurio expectations where relevant.

## Module usage mapping

### Lares

Strong use:

- sofas
- beds
- cabinets
- decor
- kitchen references

### Naiade

Strong use:

- pool accessories
- exterior furniture
- leisure assets

### Flora

Potential:

- vegetation proxies

### Stadium

Potential:

- sports/urban reference assets

## Blender integration

Blender headless is the preferred optimization bridge for:

- conversion;
- decimation;
- thumbnail rendering;
- proxy generation;
- cleanup;
- batch normalization.

## Mercurio integration

Mercurio may handle:

- format bridges
- interoperability metadata
- export/import compatibility rules

## Minerva integration

Minerva may:

- suggest categorization
- detect missing metadata
- propose family conversion mapping
- flag licensing review

Minerva never becomes licensing authority.

## HF demo rules

Demo assets allowed only when:

- legally valid
- optimized
- isolated from private core concerns
- clearly marked as demo assets

## Expected outputs

```text
assets/imports/
assets/proxies/
assets/thumbnails/
catalogs/imported_assets.json
docs/integrations/asset_ingestion_pipeline.md
```

## Acceptance criteria

Canonical integration requires:

- provenance tracking
- license validation
- optimization pipeline
- metadata normalization
- proxy generation
- optional family conversion workflow
