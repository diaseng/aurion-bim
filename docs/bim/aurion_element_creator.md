# AURION BIM — ELEMENT CREATOR / FAMILIES CANONICAL ARCHITECTURE

## Canonical status

`ELEMENT_CREATOR_CANONICAL_LOCKED`

Sprint: `123`

## Mission

Aurion Element Creator is the canonical BIM authoring system for creating Aurion-native Families, Types, and Instances in an Aurion-adapted BIM workflow.

This is not merely an asset importer. It is a core BIM authoring layer.

## Core concepts

```text
Family = reusable definition
Type = parameterized variation
Instance = placed project object
```

The system must integrate with the parametric dependency engine and central model.

## Core principle

```text
single BIM model
multiple derived views
parametric propagation
family → type → instance
```

No isolated module-local authorial state.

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

## Canonical categories

Architecture:
- walls
- doors
- windows
- floors
- stairs
- roofs

Interiors:
- furniture
- cabinetry
- fixtures

Exterior:
- pools
- spas
- decks
- water features

Terrain:
- terrain modifiers
- platforms
- excavation zones

Structure:
- columns
- beams
- foundations
- retaining walls

MEP:
- electrical fixtures
- plumbing fixtures

Landscape:
- vegetation
- biomes

Energy:
- solar systems

## Hosting rules

Examples:

- door → hosted by wall
- window → hosted by wall
- solar panel → roof/support
- fixture → appropriate host when required

Rule:

```text
if host required and unavailable → insertion blocked with user feedback
```

## Levels integration

Every instance must belong to a level.

Rule:

```text
no orphan instance without level
```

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

- host relationships;
- dependency graph integration;
- automatic propagation;
- project validation hooks.

Phase 4:

- AI-assisted family generation;
- template-based authoring;
- rule suggestions;
- marketplace/import bridges.

## Validation rules

Every family must be validated for:

- required parameters;
- invalid formulas;
- broken constraints;
- missing previews;
- missing metadata;
- invalid hosting;
- Saturno compatibility;
- Mercurio export mapping;
- documentation behavior.

## Saturno integration

Families/types may expose:

- unit costs
- composition references
- quantity rules

Rule:

```text
Saturno consumes BIM metadata, not duplicated ad-hoc values
```

## Mercurio integration

Families/types expose export mapping:

- IFC class
- generic export category
- interoperability metadata

## Minerva integration

Minerva may:

- suggest family schemas
- detect missing metadata
- help QA family consistency
- prepare implementation prompts

Minerva never becomes canonical storage.

## External assets

External assets allowed only after:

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

## Acceptance criteria

Canonical readiness requires:

- family/type/instance architecture
- ProjectStore integration
- dependency propagation
- host validation
- level assignment
- documentation compatibility
- Saturno compatibility
- Mercurio compatibility
