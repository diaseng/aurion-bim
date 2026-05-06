# Sprint 121 Consistency Validation

Date: 2026-05-06

## Implemented checker

Function:

`validateSheetConsistency(model, views, sheets)`

Location:

`frontend/src/modules/shared/viewSheetSystem.ts`

## Validations

- `viewId` exists.
- Every sheet viewport references a valid view.
- View and viewport scales use a valid `1:n` format.
- `paperSize` is one of `A4`, `A3`, `A2`, `A1`.
- Sheet orientation is valid.
- Views and sheets do not carry duplicated geometry keys.
- `sourceModelRevision` matches the central model revision.
- Each professional view can be regenerated from the Vesta documentation engine contract.

## Error handling

Inconsistencies call:

`console.error("SHEET INCONSISTENCY", details)`

The UI renders a lightweight consistency badge and does not throw or block the workspace.

## Tests

Added/updated tests for:

- creating plan views
- creating section views
- creating A3 sheets
- adding views to sheets
- title block defaults
- 2D sheet rendering
- missing view references
- invalid paper sizes
- invalid scales
- duplicated sheet geometry
- model revision changes and regenerated views

## Classification

READY FOR LOCAL VALIDATION
