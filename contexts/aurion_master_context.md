# AURION BIM — MASTER CONTEXT

Canonical status: `MASTER_CONTEXT_SCOPE_SYNCED`
Sprint: `123`

Aurion BIM is a cloud-first, AI-native BIM product for architectural design, model governance, documentation, validation, rendering assistance, interoperability and public demo distribution.

## Product vision

Aurion BIM must behave as a real product first. The real source code, data rules, UI behavior, validation logic and documentation live in this GitHub repository. Public demos, Colab jobs, LLM reasoning, Blender automation, Render AI and Spaces are derived support layers. They must never become separate source-of-truth products.

Strategic target:

```text
professional BIM
+ simpler UX than traditional BIM
+ AI-assisted workflows
+ cloud-first execution
+ mobile-controlled pipeline
```

## Absolute operating model

```text
GitHub = source of truth
Colab = remote execution environment
VSCode Web = official IDE
Codex = implementation agent
ChatGPT = strategic orchestrator/auditor
Android = lightweight command terminal
Hugging Face = public showcase
Minerva = Aurion AI assistant
Local/Colab AI = support layer for token economy and analysis
```

## Product source-of-truth rule

```text
real product = source of truth
HF demo = derived build
no parallel demo
no parallel Colab codebase
```

All fixes must happen in the real product source before they appear in HF or auxiliary Spaces.

## Canonical modules

### Core project modules

- Vesta — architecture, plan authoring, walls, openings, floors, stairs, roofs, ABNT documentation.
- Lares — interiors, furniture, kitchens, cabinetry, ceiling/gesso, floor pagination, lighting study, materials.
- Naiade — pools, natural pools, bio pools, artificial lakes, organic pools, beach areas, spas, decks, water features.
- Topos — terrain, topography, levels, slope, implantation, platforms, retaining contexts.

### Engineering modules

- Jupiter — electrical, circuits, outlets, panels, lighting.
- Netuno — plumbing, water, sewage, drainage, fixtures.
- Vulcano — structure, beams, columns, foundations, retaining walls.

### Intelligence/interoperability modules

- Saturno — quantities, budget, SINAPI/mock costs, estimates.
- Mercurio — IFC, DWG/DXF, Revit, Twinmotion, Unity, Unreal, SketchUp/3D Warehouse and export layer.
- Minerva — AI assistant, RAG, norms, municipal documents, sketches, QA, prompt preparation and user assistance.

### Expansion modules

- Flora — landscaping, Brazilian plants, species, biomes and vegetation maps.
- Stadium — parks, clubs, squares, courts, arenas, playgrounds and urban equipment.
- Apolo — solar, orientation, panels, irradiation and solar studies.
- Render AI — Stable Diffusion/free render pipeline, upscaling, images, thumbnails and humanized outputs.

## Canonical repository layers

Canonical product work must happen in the real repository modules:

- `frontend/`: real user interface and workstations.
- `backend/`: backend services and orchestration surfaces.
- `apps/`: engine applications and module-specific services.
- `engines/`: domain engines and BIM modules.
- `aurion_data/`: canonical sample/runtime data when versioned.
- `catalog/` and `catalogs/`: versioned catalog assets accepted as source data.
- `families/`: BIM family/type assets when present.
- `deploy/`: deployment and demo packaging assets.
- `tools/`: automation, smoke tests, generation helpers and Blender support.
- `scripts/`: reproducible local, CI, Colab, deploy and dev commands.
- `docs/`, `prompts/`, `contexts/`, `rag/`: memory and orchestration layers.

## 2D/3D rule

Editing mode is 2D. All authoritative user edits must be represented in the central project model.

3D mode is visualization only. 3D output can preview, render, export and validate geometry, but it cannot become a separate editing source or duplicate canonical geometry.

## ProjectStore / BimModel rule

`ProjectStore` / `BimModel` is the central source for project behavior. New view, sheet, documentation, rendering, cost and export behavior must derive from the central model rather than duplicating geometry or model data.

## Family / Type / Instance rule

Aurion follows:

```text
Family = reusable definition
Type = parameterized variation
Instance = placed project object
```

Every element must integrate with the central model, levels, documentation and export metadata when relevant.

## Vesta priority

Vesta remains the highest-priority authoring module because it defines the user's first product perception and the base model for other modules.

Priority stack:

1. Vesta + central BIM model.
2. Lares + Naiade + Saturno demo value.
3. Topos + Flora + Apolo spatial intelligence.
4. Jupiter + Netuno + Vulcano engineering depth.
5. Mercurio interoperability.
6. Minerva/RAG and Render AI.
7. marketplace/asset/family ecosystem.

## Hugging Face Spaces rule

### Product demo Space

The HF product demo is a derived public build from the real product. It may use public mock/demo data, but fixes must be implemented in the real product source first.

The demo must evolve toward:

- update every relevant sprint;
- guided user test;
- feedback endpoint;
- UX metrics;
- smoke validation;
- version report.

### Freelancer AI Space

A separate mobile-first Space may exist for AI project generation for freelancers.

Rule:

```text
auxiliary Space can support workflows but must not fork private BIM core
```

## Minerva rule

Minerva assists the project and the product.

Minerva may:

- read repository context;
- prepare Codex prompts;
- audit BIM consistency;
- read norms and municipal documents;
- assist Caixa/MCMV informational workflows;
- interpret sketches and drafts;
- help with user/project generation;
- support Render AI prompts.

Minerva does not replace human review, engineering responsibility, legal responsibility, banking approval or municipal authority.

## IA local / Colab Assist Layer

Every Codex prompt should include:

```text
IA LOCAL / COLAB ASSIST LAYER
Antes de gastar contexto no Codex:
- usar IA local leve para resumir logs, reduzir contexto, apontar arquivos prováveis e preparar plano curto;
- usar IA local pesada/Colab GPU quando a tarefa exigir análise profunda, RAG, comparação extensa, geração BIM ou revisão arquitetural;
- enviar ao Codex apenas contexto filtrado, arquivos alvo, critérios de aceite e testes;
- objetivo: economizar tokens e evitar prompts gigantes.
```

## Colab-first pipeline

Colab is the daily runner for setup, validation, heavy LLM support, Blender headless jobs, BIM validation and HF packaging/publishing. Scripts must use relative paths and must not depend on `C:/Users`, OneDrive or local machine state.

## Next sprint direction

Current documentation lock target:

```text
Sprint 123 — Canonical Scope Lock / Documentation Lock
```

Following sprint sequence:

- Sprint 124 — HF Spaces + User Test System.
- Sprint 125 — Minerva Research + Architecture.
- Sprint 126 — Render AI + Textures + Plant Styles.
- Sprint 127 — Module Benchmark Deep Research.
- Sprint 128 — Lares / Naiade / Stadium Expansion Planning.
- Sprint 129 — Maps + Flora + Solar + Topos.
- Sprint 130 — Interoperability Export Layer.
