# AURION SYSTEM MAP

```text
Hub / Shell / Ribbon / Browser / Inspector / Status
  -> workspaceShellStore (active action / HUD / selection summary)
  -> Core / Kernel BIM / Editor
  -> Core, Kernel BIM, Editor, Vesta, Saturno, Mercurio, Jupiter, Netuno, Vulcano, Atlas, Chronos, Hermes, Gaia, Hephaestus, Minerva, Athena, AI, Urban, Plugins, Lares, Flora, Topos, Naiade, Stadium, Apolo
  -> licensing / billing / request security
  -> module_registry / compliance / federation / reviews / collaboration
  -> run_aurion.cmd / run_aurion_full.cmd / scripts/run_local_saas.ps1
  -> logs/runtime.*.log / logs/runtime.*.processes.json / logs/runtime.*.state.json
  -> pytest segmented gate: unit / integration / e2e / platform / slow / frontend-coupled
  -> shared browser semantics: views / families / disciplines / execution / documentation
  -> shared inspector semantics: technical context / trust / contextual actions / HUD handoff
```

## Canonical Sprint 76 flow

```text
Hub
  -> Project
  -> Vesta
  -> Jupiter / Netuno / Vulcano / Lares / Apolo / Naiade / Stadium
  -> Atlas / Chronos / Hermes / Gaia / Hephaestus
  -> Saturno
  -> Federation / Documentation
```

## Module roles

- `Lares`
  - room-based interior editing
  - cabinetry and finish context
  - collision and circulation review
- `Apolo`
  - roof-aligned solar modeling
  - string and inverter grouping
  - Saturno-ready cost linkage
- `workspaceShellStore`
  - shared ribbon state
  - shared HUD
  - shared selection summary for the global inspector
- `Atlas`
  - job entry and queue visibility
- `Chronos`
  - dependency and timeline visibility
- `Hermes`
  - event and handoff visibility
- `Gaia`
  - geo provenance and territorial context
- `Hephaestus`
  - heavy compute and artifact visibility

## Sprint 85

```text
Catalog registry
  -> CatalogPanel (family browser / standards / commercial registry)
  -> DisciplineWorkspace (catalog coverage strip + fallback honesty)
  -> ElementInspectorPanel (catalog snapshot -> BIM identity / standards / material / cost)
  -> Sidebar family tree (envelope / MEP / interiors / outdoor)
```

- Vesta remains the canvas reference
- technical/shared workspaces now carry more visible catalog and family semantics
- Saturno and Mercurio remain specialized closeout surfaces
- Topos / Naiade / Stadium / Apolo / Minerva still expose honest gaps instead of fake depth

## Sprint 87

```text
Hub / BIM Workstation Shell
  -> Header (project / revision / tool / mode / active view / active scale)
  -> Ribbon (canonical module language)
  -> Sidebar / Project Browser (views / families / revisions / sheets / exports)
  -> Center workspace (plan / 3D / section / elevation)
  -> Properties / Inspector (instance / type / metadata / standards)
  -> Status / HUD (snap / selection / warnings / confidence)

Vesta
  -> catalog-first wall authoring
  -> wall metadata persistence (family / IFC / SINAPI / LOD / catalog snapshot)
  -> publish manual -> revision -> federation path

Mercurio
  -> import / interoperability / mapping / federation / export

Minerva
  -> ai_review / issues / suggestions / next actions

Strong commercial engines
  -> Vesta / Vulcano / Jupiter / Netuno / Saturno / Mercurio / Flora / Topos / Lares / Naiade / Stadium / Apolo

Honest support surfaces
  -> Atlas / Chronos / Hermes / Gaia / Hephaestus / Athena / Apollo / Urban / Plugins
```

## Sprint 88

```text
Commercial BIM Workstation
  -> Header groups
     -> NÚCLEO: Core / Kernel BIM / Editor
     -> DISCIPLINAS: Vesta / Vulcano / Jupiter / Netuno / Saturno / Mercurio / Flora / Topos / Lares / Naiade / Stadium / Apolo
     -> PLATAFORMA / IA: Minerva / Athena / Hephaestus / Atlas / Chronos / Hermes / Gaia / AI / Urban / Plugins
  -> Left: Project Browser
     -> project / revision / views / discipline tree / publish-federation cues
  -> Center: active workspace
     -> canvas or specialized module surface
  -> Right: Properties palette
     -> view / scale / family / type / standards / cost / publish metadata
  -> Bottom: status strip
     -> snap / selection / active view / active scale / manual publish path

Federation contract
  -> discipline authoring
  -> manual publish
  -> revision context
  -> Mercurio load / refresh / export
  -> optional Minerva guidance
```

## Sprint 92

```text
Shared workspace command path
  -> MainPanel ribbon actions
  -> PropertiesPanel quick actions
  -> workspaceCommands.ts
  -> appStore view/edit/view-kind state
  -> workspaceShellStore ribbon/HUD/interaction state

Local workstation continuation
  -> run_aurion.cmd / run_aurion_full.cmd / run_aurion_desktop.cmd
  -> scripts/run_local_saas.ps1 / scripts/update_aurion.ps1 / scripts/stop_aurion.ps1
  -> tools/desktop_runtime/launcher.py
  -> logs/runtime.*.state.json
  -> logs/desktop/desktop_launcher.latest.json
  -> docs/manuals/local_installer_and_update_flow.md

Sprint 92 evidence pipeline
  -> tools/extract_fastapi_endpoints.py
  -> tools/generate_sprint92_reports.py
  -> tests/e2e/harvest_sprint92_screenshots.mjs
  -> docs/reports/sprint92_*.md / .json
  -> docs/screenshots/sprint92/*
```
