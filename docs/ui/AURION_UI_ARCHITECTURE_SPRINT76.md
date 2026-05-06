# AURION UI Architecture Sprint 76

## Objective

Turn the existing real frontend into a BIM product shell that feels commercially coherent, without rewriting engines or creating fake UI.

## Final layout

```text
┌──────────────────────────────────────────────────────────────────────────────┐
│ Header / Tenant / Project / Active module                                   │
├──────────────────────────────────────────────────────────────────────────────┤
│ Dynamic Ribbon by module and workflow                                       │
├───────────────────┬──────────────────────────────────────────────┬───────────┤
│ Project Browser   │                                              │ Inspector │
│ tree              │                CANVAS / VIEWER               │ + module  │
│ views             │                70-80% focus                  │ selection │
│ families          │                                              │ summary   │
│ disciplines       │                                              │           │
├───────────────────┴──────────────────────────────────────────────┴───────────┤
│ Properties / HUD / status / pipeline / snaps / constraints                  │
└──────────────────────────────────────────────────────────────────────────────┘
```

## Screen ratio targets

- canvas column: flexible dominant area
- left browser: `260px` to `300px`
- right inspector: `320px` to `360px`
- top chrome must stay compact enough for the canvas to remain visually primary

## Shell responsibilities

### Header

- keep product identity, tenant/project context and command palette
- show active module with official icon
- keep view switch and panel visibility controls
- avoid becoming a second ribbon

### Ribbon

- one ribbon per active module
- grouped by workflow, not by implementation detail
- active tool highlight must be strong and persistent
- ribbon selection must update:
  - HUD
  - cursor/mode label
  - shell inspector context

### Project Browser

- present a Revit-like tree, not only flat sections
- canonical groups:
  - Projeto
  - Vistas
  - Famílias
  - Disciplinas
  - Execução
  - Documentação
- only show items that connect to real modules or real views

### Canvas / Viewer

- must remain the visual center of gravity
- shared expectations across modules:
  - visible origin
  - clear grid
  - snap cues
  - hover emphasis
  - selection emphasis
  - grip / transform hints
  - contextual overlays

### Inspector

- shell inspector becomes the shared context lens
- module inspector remains the source of editable truth
- shared shell state should expose:
  - selected element name/id
  - dimensions
  - material or finish
  - discipline
  - constraint / trust hint
  - cost/compliance/handoff fields when present

### HUD and status

- replace generic status noise with compact, decision-ready context
- minimum fields:
  - active tool
  - mode
  - measurement
  - constraint
  - current view
  - selection count
  - pipeline / handoff context

## Module branding rules

- use official assets copied from `branding_assets/02_icons_modules`
- when a module-specific icon is not present in the branding repo, use the closest official suite/platform icon from the same repo, never an invented asset
- module cards, ribbon headers, browser highlights and workspace badges should all derive from the same branding map

## Cross-module UX contract

### Vesta

- remains the strongest authoring reference
- shell should expose its tool state, dimensions and constraint state

### Jupiter / Netuno / Vulcano / Lares / Naiade / Stadium

- share the same shell contract:
  - project browser on the left
  - viewer first
  - inspector on the right
  - resource insertion and catalog below or beside the inspector
  - Minerva and analysis as contextual support, not as separate products

### Atlas / Chronos / Hermes / Gaia / Hephaestus

- stay real registry-driven modules
- their role in the pipeline must be visible from the shell
- no fake graphical editor is introduced for them

## Execution pipeline visibility

The shell should show a persistent pipeline narrative:

```text
Hub -> Projeto -> Vesta -> Técnicas -> Atlas -> Chronos -> Hermes -> Saturno -> Federation
```

Rules:

- current module is highlighted
- upstream and downstream stay visible
- wording must communicate handoff, not fake completion

## Competitive absorption applied safely

- Revit:
  - compact browser + properties pairing
  - view-aware status
  - discipline and scale context
- Edificius:
  - suite continuity
  - workflow-first command grouping
- Realtime Landscaping / Promob:
  - catalog-assisted placement
  - wizard/preset thinking close to the viewport
- Hydros / Lumine / QiBuilder:
  - direct technical context
  - capture/snap precision
  - explicit next action

## Non-goals

- no engine rewrites
- no fake 2D/3D tools
- no parallel UI system
- no decorative redesign detached from the real product
