# Aurion Element Creator

## Canonical status

`ELEMENT_CREATOR_ROADMAP_LOCKED`

## Mission

Aurion Element Creator is the canonical BIM authoring system for creating Aurion-native Families, Types, and Instances in a Revit-like but Aurion-adapted workflow.

This is not an asset importer only. It is a core BIM authoring layer.

## Core concepts

```text
Family = reusable definition
Type = parameterized variation
Instance = placed project object
```

The system must integrate with the parametric dependency engine.

## Goals

- create parametric BIM elements;
- define reusable families;
- define types;
- place instances in projects;
- generate 2D symbolic representation;
- generate 3D/proxy representation;
- connect to Saturno costs;
- connect to Mercurio IFC mapping;
- publish to catalogs;
- support validation before release.

## Family editor roadmap

Phase 1:

- schema-driven family definitions;
- parameter metadata;
- category assignment;
- thumbnail generation;
- catalog registration.

Phase 2:

- formulas;
- constraints;
- symbolic 2D previews;
- simplified 3D proxies;
- type generation.

Phase 3:

- host relationships (wall-hosted, floor-hosted etc.);
- dependency graph integration;
- automatic propagation;
- project validation hooks.

Phase 4:

- AI-assisted family generation;
- template-based authoring;
- rule suggestions.

## Validation rules

Every family must be validated for:

- required parameters;
- invalid formulas;
- broken constraints;
- missing previews;
- missing metadata;
- invalid hosting;
- Saturno compatibility;
- Mercurio export mapping.

## External assets

External assets are allowed only after:

- license validation;
- provenance registration;
- optimization;
- proxy generation;
- thumbnail generation;
- metadata normalization.

Imported geometry is not automatically a BIM family.

## Outputs

Expected canonical structures:

```text
families/
catalogs/
assets/proxies/
assets/thumbnails/
docs/bim/family_schema.md
```
