# Sprint 121 Sheet System

Date: 2026-05-06

## Implemented

- Added sheet/prancha primitives in `frontend/src/modules/shared/viewSheetSystem.ts`.
- Added `AURION_DEFAULT_TITLE_BLOCK`.
- Added paper definitions for:
  - `A4`
  - `A3`
  - `A2`
  - `A1`
- Added orientations:
  - `portrait`
  - `landscape`
- Added viewport metadata:
  - `id`
  - `viewId`
  - `x`
  - `y`
  - `width`
  - `height`
  - `scale`
  - `title`
  - `showTitle`
  - `crop`
  - `locked`

## Title block

Default title block fields:

- project name
- sheet name
- sheet number
- scale
- date
- revision
- author
- module
- notes

Validated combinations:

- `A4 landscape`
- `A3 landscape`

## Renderer

Implemented `renderSheet2D(sheet, views, documentation)`.

Renderer output includes:

- paper background primitive
- margin primitive
- title block primitive
- viewport primitive
- view preview primitive
- viewport title/scale labels

3D views are represented as derived image previews, not as simultaneous 3D canvas editing inside the sheet.

## UI

Implemented:

- `VestaSheetDocumentationPanel.tsx` for the Vesta auxiliary workspace panel.
- A compact Sprint 121 documentation panel in `VestaPlanCanvas.tsx` for the public/demo workspace surface.
- Buttons:
  - `Nova prancha`
  - `Adicionar view a prancha`
- Controls:
  - paper size
  - orientation
  - viewport scale
  - view selection
- Preview:
  - A3/A4 style sheet preview
  - viewport count and title block preview

## No geometry duplication

Sheets store only view references and graphic metadata. They do not store BIM geometry.

## Classification

READY FOR CONSISTENCY VALIDATION
