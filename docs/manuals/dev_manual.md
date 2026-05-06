# Developer Manual

## Launch

- launchers: `run_aurion.cmd`, `run_aurion_full.cmd`
- runtime supervisor: `scripts/run_local_saas.ps1`
- logs: `logs/runtime.*.log`
- runtime state: `logs/runtime.*.state.json`
- core naming spine: `apps/core/module_registry.py`
- request security: `apps/core/http_security.py`
- licensing: `apps/licensing/*`
- viewer performance: `frontend/src/components/viewer/*`
- frontend test setup: `frontend/src/test/setup.ts`

## Sprint 76 shell contract

The shell now shares active UI state through `frontend/src/state/workspaceShellStore.ts`:

- active ribbon action
- active ribbon section
- canvas HUD
- selection summary for the global inspector

This state is fed only by real workspaces:

- `frontend/src/modules/shared/VestaPlanCanvas.tsx`
- `frontend/src/modules/shared/DisciplineWorkspace.tsx`

Do not introduce fake summary providers or parallel shell states.

## Frontend shell files

- `frontend/src/app/modulePresentation.ts`
- `frontend/src/components/layout/Header.tsx`
- `frontend/src/components/layout/Sidebar.tsx`
- `frontend/src/components/layout/MainPanel.tsx`
- `frontend/src/components/layout/PropertiesPanel.tsx`
- `frontend/src/components/layout/ConsolePanel.tsx`
- `frontend/src/components/hub/DisciplineCard.tsx`

## Branding

Official assets are consumed from the legal branding repository and copied into the frontend:

- source repo: `aurion-bim-legal-clone`
- public assets:
  - `frontend/public/branding/*`
  - `frontend/public/branding/modules/*`
  - `frontend/public/branding/avatars/*`

If a module does not have a dedicated asset in `branding_assets/02_icons_modules`, use the closest official suite/platform asset from the same repo. Do not add invented placeholders.

## Console dock rule

`ConsolePanel` must not show hard-coded fake quantities or fake budget totals. Runtime, pipeline and logs are acceptable. If real totals are not wired, the dock must stay contextual instead of simulated.

## Validation baseline

- `python -m compileall`
- `python -m py_compile`
- `python tools/pytest_sharded_gate.py --all-formal --cross-cutting --timeout 600`
- `python tools/pytest_sharded_gate.py --segment <segment> --timeout 600`
- `npx tsc --noEmit`
- `npx vitest run`

## Formal pytest segments

- `unit`
- `integration`
- `e2e`
- `platform`
- `slow`
- `frontend-coupled`

The authoritative Python gate remains the segmented runner, not a blind root-level `pytest -q`.

## Sprint 85

### Shared files that now carry more product weight

- `frontend/src/modules/catalog/CatalogPanel.tsx`
- `frontend/src/modules/viewer/ElementInspectorPanel.tsx`
- `frontend/src/modules/shared/DisciplineWorkspace.tsx`
- `frontend/src/components/layout/Sidebar.tsx`

### Safe-mode rules preserved

- no engine rewrite
- no duplicated shell per module
- catalog depth only comes from real registry/spec data
- gaps remain explicit when the runtime does not yet expose dedicated families

## Sprint 87

### New shell contract

- `frontend/src/state/appStore.ts` now owns workspace views, active view kind, active scale and catalog authoring selection
- `frontend/src/types/index.ts` now defines `WorkspaceViewDescriptor` and `CatalogAuthoringSelection`
- `frontend/src/components/layout/Header.tsx`, `Sidebar.tsx`, `MainPanel.tsx` and `PropertiesPanel.tsx` now consume the same view/scale/catalog state

### Vesta-specific hardening

- `frontend/src/modules/shared/VestaPlanCanvas.tsx` now syncs real views to shell state, reacts to scale and persists catalog metadata in wall creation
- `frontend/src/modules/VestaModule.tsx` now passes the effective `revisionId` to `DisciplineWorkspace`
- `frontend/src/modules/viewer/ElementInspectorPanel.tsx` now preserves draft stability during editing instead of resetting on transient element refresh

### Browser testing

- `tests/e2e/test_sprint87_browser_flow.mjs` is the new browser validation baseline for Sprint 87
- it covers Hub -> Vesta -> catalog-first authoring -> selected element edit -> view/scale -> Jupiter -> Vesta publish -> Mercurio export
- known SAFE MODE noise is filtered only for:
  - `GET /projects/<id>/latest` before first publish
  - `GET /abnt/module-matrix` when ABNT proxy is disabled locally

## Sprint 88

### Shell contract additions

- `frontend/src/app/AppShell.tsx` and `frontend/src/app/workspaceExperience.ts` now preserve browser/properties visibility by default outside manual focus mode
- `frontend/src/components/layout/Header.tsx` now groups tabs by canonical taxonomy and keeps project/revision/view/scale context visible
- `frontend/src/components/layout/Sidebar.tsx` now acts as the suite-level BIM navigation tree, not just a passive navigator
- `frontend/src/components/layout/PropertiesPanel.tsx` now surfaces standards/cost/publish context more centrally

### Module presentation rules

- `frontend/src/app/modulePresentation.ts` remains the canonical shell source for strong-module ribbons and public naming
- scaffold modules remain honest-minimal even when they are visible in the taxonomy
- commercialization changes must stay in shell language and navigation unless a real backend/persistence path exists

### Validation additions

- browser flow now also asserts technical browser visibility and technical catalog visibility after opening `Jupiter`
- keep filtering only the known SAFE MODE local noise already documented in Sprint 87

## Sprint 89

### Reliability-first implementation

- `apps/backend_orchestrator/proxy_utils.py` centraliza respostas estruturadas para falhas de upstream
- `apps/backend_orchestrator/proxy_vesta.py` e `apps/backend_orchestrator/app.py` agora distinguem `503`, `504` e `502` em vez de mascarar tudo como 500
- `frontend/src/modules/ProductHubModule.tsx` e `frontend/src/components/hub/ProjectEntryWorkbench.tsx` nao devem abrir Vesta em fallback oculto

### Shared revision/state files

- `frontend/src/modules/shared/WorkspaceStatePanel.tsx`
- `frontend/src/modules/shared/revisionWorkspace.ts`
- `frontend/src/modules/shared/revisionContext.ts`
- `frontend/src/modules/shared/DisciplineWorkspace.tsx`

### Sprint 89 browser validation set

- `tests/e2e/test_sprint89_vesta_reliability_flow.mjs`
- `tests/e2e/test_sprint89_revision_guided_flow.mjs`
- `tests/e2e/test_sprint87_browser_flow.mjs` reused as stronger publish/export proof for Sprint 89

### Validation executed on 2026-04-09

- `python -m compileall apps tests tools -q`
- `python -m py_compile apps/backend_orchestrator/proxy_utils.py apps/backend_orchestrator/proxy_vesta.py apps/backend_orchestrator/app.py`
- `frontend\\node_modules\\.bin\\tsc --noEmit`
- `frontend\\node_modules\\.bin\\vitest run`
- focused `pytest` for proxy hardening and Vesta launch-candidate surfaces

### Known local noise still allowed in browser validation

- `GET /abnt/module-matrix` when the ABNT proxy is disabled locally

Do not broaden this ignore list casually. Vesta 500 and brand-new revision 404 noise were fixed in product code and should stay fixed.

## Sprint 92

### Shared workspace command contract

- `frontend/src/app/workspaceCommands.ts` is now the shared command path for ribbon/palette workspace actions
- `frontend/src/components/layout/MainPanel.tsx` and `frontend/src/components/layout/PropertiesPanel.tsx` must stay aligned on this same command path
- `frontend/src/components/layout/PropertiesPanel.test.tsx` protects the new inspector quick-action contract

### Desktop workstation hardening

- `tools/desktop_runtime/launcher.py` now writes `logs/desktop/desktop_launcher.latest.json`
- `run_aurion_desktop.cmd` is now expected to surface operator-facing paths before launch
- `tools/desktop_runtime/setup_app.py` now records launcher/update/operator-guide paths in the install manifest

### Sprint 92 artifact generators

- `tools/generate_sprint92_reports.py` generates the audit/productization/cross-check reports
- `tests/e2e/harvest_sprint92_screenshots.mjs` captures the Sprint 92 screenshot set and writes the screenshot index
