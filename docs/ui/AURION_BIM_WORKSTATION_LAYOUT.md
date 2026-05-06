# AURION BIM WORKSTATION LAYOUT

Generated: 2026-04-09

## Product intent

Aurion now uses a BIM workstation layout instead of a tool-panel layout. The shell must feel closer to Revit-class software while preserving Aurion canonical naming and SAFE MODE honesty.

## Canonical shell regions

### Top region

- module tabs
- active project context
- active revision context
- active tool
- active mode
- workspace/focus toggle
- contextual ribbon

### Left region

- Project Browser / navigation tree
- levels
- views
- families
- revisions
- discipline artifacts
- sheets / exports / reviews when relevant

### Center region

- main canvas / viewer
- dominant work area
- optional option bar inside the active workspace
- domain overlays, snaps, selection and feedback

### Right region

- Properties / Inspector
- instance parameters
- type/family selection
- view properties
- BIM metadata
- standards and cost metadata

### Bottom region

- status bar
- selection state
- active view
- active scale
- snap state
- warnings / conflicts / confidence

## ASCII map

```text
+----------------------------------------------------------------------------------------------------------------+
| Module tabs | Project | Revision | Tool | Mode | Focus | Active View | Active Scale                           |
+----------------------------------------------------------------------------------------------------------------+
| Ribbon by canonical module language                                                                          |
+-----------------------------+---------------------------------------------------------------+-------------------+
| Project Browser             | Main Canvas / Viewer                                          | Properties        |
| - Projeto                   | - plan / 3D / section / elevation                             | - instance        |
| - Niveis                    | - authoring feedback                                          | - type/family     |
| - Vistas                    | - domain overlays                                             | - view settings   |
| - Familias                  | - catalog-first drawing                                       | - geometry        |
| - Revisoes                  | - contextual tool state                                       | - BIM metadata    |
| - Sheets / exports          |                                                               | - standards/cost  |
+-----------------------------+---------------------------------------------------------------+-------------------+
| Status | Snap | Selection | View | Scale | Warnings | Solver confidence | Publish / Federation cues             |
+----------------------------------------------------------------------------------------------------------------+
```

## Shell rules

1. Strong backend modules must feel like real workspaces.
2. Scaffold modules must remain minimal and honest.
3. Catalog-first authoring must appear before freehand creation when real family data exists.
4. View and scale must be legible in the shell and in the active workspace.
5. Federation must be shown as publish/export workflow, not live-sync fantasy.

## Canonical naming in the shell

### Nucleo

- Core
- Kernel BIM
- Editor

### Discipline engines

- Vesta
- Vulcano
- Jupiter
- Netuno
- Saturno
- Mercurio
- Flora
- Topos
- Lares
- Naiade
- Stadium
- Apolo / Apollo

### AI and platform layer

- Minerva
- Athena
- Hephaestus
- Atlas
- Chronos
- Hermes
- Gaia
- AI
- Urban
- Plugins
