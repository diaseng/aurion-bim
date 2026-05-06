# Sprint 121 View System

Date: 2026-05-06

## Implemented

- Added professional view primitives in `frontend/src/modules/shared/viewSheetSystem.ts`.
- Extended `vestaDocumentationEngine.ts` so every generated package includes:
  - `views`
  - `sourceModelRevision`
  - detail level
  - scale
  - crop region
  - visibility settings
  - style
  - derivation metadata
- Supported view types:
  - `plan`
  - `section`
  - `elevation`
  - `3d`
  - `schedule`
  - `quantity`
- Detail levels:
  - `coarse`
  - `medium`
  - `fine`
- Visibility settings:
  - `walls`
  - `openings`
  - `furniture`
  - `terrain`
  - `annotations`
  - `dimensions`
  - `grids`
  - `levels`

## BIM source-of-truth behavior

- Professional views are metadata only.
- Views reference derived documentation outputs through `derivedFrom`.
- Views do not store walls, doors, windows, furniture, terrain, or raw geometry.
- `projectStore.ts` now exposes professional metadata in `bimModel.views` while still deriving it from the central model/layout state.

## Regeneration behavior

- `regenerateProjectDocumentation()` now passes the central `ProjectStore` revision into the documentation package.
- When the model revision changes, regenerated views receive the new `sourceModelRevision`.
- Tests validate that plan geometry changes in derived documentation while sheets keep stable view references.

## Classification

READY FOR SHEET SYSTEM
