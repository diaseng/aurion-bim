# Sprint Prompt - 3D Warehouse Import

## Objective

Implement a controlled asset import pipeline for user-provided SketchUp/3D Warehouse style assets.

## Required Reading

- `docs/integrations/3d_warehouse_strategy.md`
- `docs/integrations/asset_import_pipeline.md`
- `docs/integrations/asset_license_policy.md`
- `docs/3d/optimization_strategy.md`

## Scope

- metadata extraction
- license gate
- conversion stubs
- proxy and thumbnail generation hooks
- Family/Type registration
- catalog preview integration

## Rules

- do not commit imported protected assets
- do not bypass license metadata
- no HF publication of unclear assets
