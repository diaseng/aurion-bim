# Proxy System

## Purpose

The proxy system keeps Aurion responsive with complex imported or generated 3D assets.

## Rules

- every heavy asset gets a proxy
- proxy file is referenced by catalog metadata
- full asset remains available for render/export
- Instances reference the same proxy asset
- proxy generation records source and tool metadata

## Proxy Types

- bounding box
- simplified mesh
- billboard for vegetation
- symbolic 3D for BIM objects

## Catalog Integration

Catalog cards use thumbnails. Viewport placement uses proxy. Detailed object inspection may request full geometry.
