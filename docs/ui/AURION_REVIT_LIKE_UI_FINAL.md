# AURION REVIT LIKE UI FINAL

## Sprint 76 layout

- top ribbon
- left project browser
- center 2D/3D editor canvas
- right properties inspector
- bottom status dock
- tool options distributed between ribbon, inspector and module-specific panels
- technical modules reuse a shared browser/inspector semantics
- canvas remains the main visual surface
- official module icons come from the legal branding repository

## ASCII layout

```text
+------------------------------------------------------------------------------------------------------+
| Header / Project / Tenant / Licensing / Active module                                                |
+------------------------------------------------------------------------------------------------------+
| Dynamic Ribbon by workflow                                                                            |
+----------------------------+------------------------------------------------------+------------------+
| Project Browser tree       | Canvas / Viewer                                       | Inspector        |
| - Projeto                  | - module overlay                                      | - selection      |
| - Vistas                   | - origin / grid / snap / highlight                    | - dimensions     |
| - Famílias                 | - 2D or 3D                                            | - material       |
| - Disciplinas              | - ghost preview / grips / transform                   | - constraint     |
| - Execução                 | - cross-module authoring or execution viewer          | - cost/compliance|
| - Documentação             |                                                      |                  |
+----------------------------+------------------------------------------------------+------------------+
| Status Dock / HUD / Pipeline / Logs                                                                    |
+------------------------------------------------------------------------------------------------------+
```

## Navigation architecture

- Product Hub -> project -> Vesta remains the main authoring entry.
- Technical modules reuse the same viewer/editor contract.
- Technical modules now also reuse the same browser/inspector semantics even when actions stay module-owned.
- Saturno closes cost and Mercurio anchors IFC/federation.
- Atlas/Chronos/Hermes/Gaia/Hephaestus stay visible as platform browsers, not hidden engines.
- The left browser now shows the canonical flow from Hub through technical modules, execution modules and Saturno.

## Browser and inspector semantics

- Browser sections should communicate:
  - views
  - families
  - discipline context
  - execution handoff
- Inspector should communicate:
  - selected element
  - technical context
  - safe contextual actions or a read-only note when persistence belongs to a real module form
  - shell HUD and selection summary when the active module provides them
- Apolo may keep its direct contract forms, but it should still follow the same browser/inspector semantics as Jupiter, Netuno, Vulcano and Lares.

## Sprint 76 module specifics

- `Lares`
  - summary source should prefer `layout-context`
  - browser must expose rooms, cabinetry, circulation and collision state
  - inspector should expose room context, materials, finishes and clearance state
- `Apolo`
  - browser must expose alignment, strings, inverter groups, performance and Saturno link
  - forms may stay direct, but they must reflect roof alignment and topology fields
  - inspector should expose string, roof face, support, inverter group and cost link
- `Atlas`, `Chronos`, `Hermes`, `Gaia`, `Hephaestus`
  - stay registry-driven
  - avoid fake workflow canvases
  - show role, upstream and downstream handoff clearly

## Sprint 85

### Suite-wide hardening

- browser tree now names envelope, MEP, interiors and outdoor families more explicitly
- CatalogPanel behaves as family browser + technical/commercial registry
- Inspector shows BIM identity, classification and technical material/performance context
- shared workspaces communicate catalog coverage before the operator dives into forms

### Important caveat

- Vesta still runs in a stronger minimal canvas mode than the other shared workspaces
- this keeps it fast and editor-first, but catalog/front-of-house visibility is still stronger in the non-minimal shared modules

## Sprint 87

### Final shell posture

- Aurion now reads as a BIM workstation rather than a cluster of technical panels
- tabs, ribbon, project browser, properties palette and status bar now carry active module, active view and active scale coherently

### Core interaction model

- `catalog first -> draw -> inspect/edit -> publish/export`
- `floor plan / 3D / section / elevation`
- `1:25 / 1:50 / 1:75 / 1:100 / 1:200 / custom`
- `manual publish -> revision -> Mercurio export -> federation`

### Canonical launch language

- `Vesta` = arquitetura
- `Vulcano` = estrutural
- `Jupiter` = eletrica
- `Netuno` = hidraulica / MEP
- `Saturno` = orcamento 5D / SINAPI
- `Mercurio` = IFC / interoperabilidade
- `Flora` = paisagismo
- `Topos` = terreno
- `Lares` = interiores
- `Naiade` = piscinas e spas
- `Stadium` = esportivo
- `Apolo` = solar fotovoltaico
- `Minerva` = IA / copiloto operacional

### Final honesty rules

- no fake live federation
- no fake deep UI for scaffold modules
- no engine rewrite hidden behind shell polish
- no scale pretending to be full sheet automation where it is not yet real

## Sprint 88

### Workstation completion

- browser and properties stay open by default, which makes the suite feel closer to commercial BIM software during real work
- module tabs are grouped by canonical taxonomy instead of reading as a flat switcher
- revision, view and scale context are persistent across header, browser, palette and status

### Browser and palette centrality

- the left side is now a real project browser with discipline-specific trees
- the right side is now a real operational palette for view/scale plus BIM metadata, standards, cost and handoff context

### Strong module posture

- ribbons now map more tightly to strong-module task language
- outdoor, interior and technical modules inherit the same workstation dignity as Vesta
- Mercurio, Saturno and Minerva stay specialized instead of being forced into fake family-authoring roles

### Sprint 88 rules

- no browser tree should imply backend entities that do not exist
- no editable field should appear unless persistence is real or already established in SAFE MODE
- publish/federation messaging must always remain explicit and manual

## Sprint 89

### Runtime-state language

- strong workspaces now share one visible state grammar:
  - `loading`
  - `ready_to_author`
  - `needs_publish_revision`
  - `needs_catalog_selection`
  - `no_selection`
  - `backend_unavailable`
  - `validation_warning`
  - `real_error`

- these states can appear in workflow, canvas, browser and palette surfaces, so the shell always explains what is missing

### Vesta launch honesty

- Product Hub must enter Vesta with a real scene or stop with a real error
- no fake contingency canvas
- no repeating Vesta toast loop standing in for recovery

### Revision-aware workstation posture

- `Vulcano`, `Jupiter`, `Netuno`, `Lares`, `Mercurio`, and `Saturno` should foreground publish/revision prerequisites instead of exposing only raw "no revisions found"
- manual publish remains the canonical bridge between authoring and downstream federation/export

### Product language preserved

- Vesta remains the main commercial anchor
- Mercurio remains export/interoperability, not fake family authoring
- the suite should read as a reliable BIM workstation first, then as a polished shell
