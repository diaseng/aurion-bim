# Aurion BIM User Workflows

Generated: 2026-03-09

End-to-end user workflows for the SaaS product.

## Primary Workflow: Complete BIM Project

Create Project
↓
Import Terrain (Topos)
↓
Draw Walls (Vesta)
↓
Add Doors/Windows (Vesta)
↓
Generate Slabs (Vesta)
↓
Add Structural Elements (Vulcano)
↓
Add MEP Systems (Netuno)
↓
Add Landscaping (Flora)
↓
Run Energy Simulation (Vulcano)
↓
Generate Budget (Saturno)
↓
Export IFC (Mercurio)

## Workflow: Architectural Design

Start New Project
↓
Define Levels (Vesta)
↓
Create Families (Vesta)
↓
Draw Walls (Vesta)
↓
Place Doors/Windows (Vesta)
↓
Add Slabs/Roofs (Vesta)
↓
Auto-Generate Floor Plan (Vesta)
↓
Validate Ergonomics (Lares)
↓
Export DWG (Mercurio)

## Workflow: Structural Engineering

Import Architectural Model (Mercurio)
↓
Add Columns (Vulcano)
↓
Add Beams (Vulcano)
↓
Add Foundations (Vulcano)
↓
Run Structural Analysis (Vulcano)
↓
Generate Quantities (Saturno)
↓
Update Budget (Saturno)

## Workflow: MEP Design

Import Architectural Model (Mercurio)
↓
Design Plumbing (Netuno)
↓
Design HVAC (Netuno)
↓
Design Electrical (Netuno)
↓
Run System Simulation (Vulcano)
↓
Validate Compliance (Minerva)
↓
Generate Specifications (Saturno)

## Workflow: Landscaping

Import Terrain (Topos)
↓
Add Trees/Plants (Flora)
↓
Design Irrigation (Flora)
↓
Add Hardscaping (Flora)
↓
Calculate Water Usage (Saturno)
↓
Generate Maintenance Schedule (Chronos)

## Workflow: Sports Facility

Define Court Dimensions (Stadium)
↓
Add Markings (Stadium)
↓
Add Equipment (Stadium)
↓
Design Lighting (Apolo)
↓
Calculate Costs (Saturno)
↓
Generate Construction Docs (Mercurio)

## Workflow: Solar Integration

Analyze Roof Geometry (Vesta)
↓
Design PV System (Apolo)
↓
Calculate Energy Production (Apolo)
↓
Integrate with Electrical (Netuno)
↓
Run Financial Analysis (Saturno)

## Workflow: AI-Assisted Design

Describe Project Requirements (Minerva)
↓
Generate Initial Layout (Minerva)
↓
Refine with Constraints (Vesta)
↓
Validate with Simulations (Vulcano)
↓
Optimize for Cost (Saturno)

## Workflow: Cost Estimation

Import Model (Mercurio)
↓
Classify Elements (Minerva)
↓
Apply SINAPI Codes (Saturno)
↓
Calculate Quantities (Saturno)
↓
Generate Budget Report (Saturno)
↓
Compare Alternatives (Minerva)

## Workflow: Project Review

Load Project
↓
Check Legal Compliance (Legal)
↓
Review Simulations (Vulcano)
↓
Validate Budget (Saturno)
↓
Generate Final Report (Hermes)
↓
Export Documentation (Mercurio)
## Workflow: Create Project -> Import IFC -> Open/Edit Model (Sprint 1, 2026-03-10)

1. Create project (core)
- `create_project(project_id, name, description)`
- Validation: rejects empty `project_id` and empty `name`.

2. Import IFC (Mercurio)
- Preferred endpoint: `POST /mercurio/importIFC`
- Compatible endpoint: `POST /mercurio/import/ifc`
- Validations:
  - rejects empty IFC payload
  - rejects payload without IFC signature
- Response includes:
  - `import_id`
  - `manifest`
  - `next` with payload suggestion for Vesta open step

3. Open imported model (Vesta)
- Endpoint: `POST /vesta/scene/from_mercurio_import`
- Input: `import_id`, optional `project_id`, optional `level_id`
- Validation: rejects imports without supported entities (`IfcWall`, `IfcSlab`, `IfcDoor`, `IfcWindow`).
- Response includes `created_counts`, `supported_entities`, and `next` edit guidance.

4. Edit model (Vesta)
- Basic edit endpoint: `POST /vesta/walls/update`
- Smoke-validated as stable after import/open.

5. Offline smoke coverage
- `tests/integration/test_flow_create_import_open_edit.py`
- Covers valid flow and invalid payload rejection path.

## Workflow: Offline Hardening Gate (Sharded) - Sprint 2

Run order for local safe validation:

1. Compile check
- `python -m compileall apps tests tools -q`

2. Orchestration minimum contract check
- `python -m pytest tests/integration/test_orchestration_entrypoints_contract.py -q`

3. Sharded suite execution
- `python tools/pytest_sharded_gate.py --timeout 300 --include-unit --include-integration`

4. Optional monolithic run (best effort)
- `python -m pytest --ignore=tests/_experimental -q`

If step 4 does not conclude, use shard results as operational gate and fix failing shards incrementally.

## Workflow: Admin Panel (Sprint 6, 2026-03-10)

1. Acessar Admin UI
- Abrir frontend com painel admin habilitado (`?panel=admin`) no shell atual.

2. Login administrativo
- Informar token em `AdminLogin`.
- Token salvo em sessao curta local (session storage).

3. Carregar dashboard
- `GET /admin/system/health`
- `GET /admin/metrics/basic`
- Exibir status geral, orchestrator e metricas basicas.

4. Consultar engines
- `GET /admin/engines`
- Exibir lista de engines e status.

5. Consultar projetos
- `GET /admin/projects`
- Exibir lista de projetos (`project_id`, `name`, `created_at`, `status`).

6. Tratamento de autenticacao
- Sem token: bloquear tela admin e manter login.
- `401` do backend: limpar sessao admin local e retornar para login com mensagem amigavel.

## Workflow: User Onboarding (Sprint 7, 2026-03-10)

1. Abrir Aurion pela primeira vez
- `ModuleRouter` detecta first-run via estado local de onboarding.
- Wizard inicial e exibido automaticamente.

2. Welcome
- `OnboardingWelcome` apresenta o fluxo inicial.

3. Criar primeiro projeto
- `OnboardingCreateProject`
- Endpoint:
  - `POST /projects`
- Resultado:
  - `project_id` para encadear as proximas etapas.

4. Importar modelo IFC exemplo
- `OnboardingImportSample`
- Endpoint:
  - `POST /mercurio/importIFC`
- Fonte do sample:
  - `frontend/public/samples/latest.ifc`
- Fallback:
  - IFC inline minimo quando o sample estatico nao estiver acessivel.

5. Abrir no editor
- `OnboardingOpenEditor`
- Endpoint:
  - `POST /vesta/scene/from_mercurio_import`
- Resultado:
  - onboarding marcado como concluido
  - fluxo redirecionado para modulo/editor `vesta`.

6. Persistencia do onboarding
- Estado salvo em `localStorage`:
  - `firstRun`
  - `currentStep`
  - `completed`
- Depois de concluido:
  - onboarding nao abre automaticamente em novas execucoes.

## Workflow: AI Project Proposal + Layout Optimization (Sprint 10, 2026-03-10)

1. Gerar proposta inicial de projeto (AI)
- Funcao:
  - `apps.ai.project_generator.generate_project`
- Contrato de entrada (canonico):
  - `project_type`
  - `constraints`
  - `requirements`
- Saida:
  - `status=generated`
  - `proposal`
  - `warnings`

2. Validar proposta e ajustar requisitos
- Revisar `proposal.rooms`, `proposal.floors`, `proposal.elements_estimate`.
- Ajustar `constraints`/`requirements` e gerar novamente para manter previsibilidade.

3. Otimizar layout (AI)
- Funcao:
  - `apps.ai.layout_optimizer.optimize_floorplan`
- Contrato de entrada (canonico):
  - `project_id`
  - `layout`
  - `constraints`
  - `goals`
- Saida:
  - `status=optimized`
  - `layout`
  - `score`
  - `warnings`

4. Consumir resultado no fluxo de modelagem
- Layout otimizado segue para fluxos Vesta/disciplinas conforme pipeline existente.
- Em modo SAFE, o otimizador usa heuristica deterministica (sem IA externa).

5. Limites atuais
- Sem integracao com provedores LLM externos.
- Sem algoritmo avancado de otimizacao multiobjetivo neste sprint.

## Workflow: SaaS Product Hub Entry (Sprint 18, 2026-03-11)

1. Open product shell
- Default frontend module loads Product Hub (`hub`).
- Optional route forcing via query param: `?panel=hub`.

2. Review licensing shell
- Hub loads licensing shell from `/licensing/shell` when available.
- If unavailable, fallback local licensing snapshot is applied.

3. Inspect disciplines
- User reviews discipline cards:
  - Arquitetura, Orcamento, IFC, MEP, Simulacao, Paisagismo, Terreno, Interiores, Solar, Esportes.
- Each card shows status, plan availability, and suggested action.

4. Execute CTA
- `Iniciar projeto`: opens mapped module when available (e.g., Vesta/Saturno/Mercurio).
- `Ativar modulo`: registers local activation intent in shell mode.
- `Assinar`: opens shell message for commercial flow preparation.

5. Compare plans
- User checks trial/starter/pro/enterprise summary and lite comparison table.

6. Current limits
- No real checkout.
- No real billing provider integration.
- No definitive entitlement activation in this sprint.

## Workflow: Branded SaaS Product Hub Entry (Sprint 19, 2026-03-11)

1. Open Product Hub
- User enters Product Hub (`hub`) after onboarding or via `?panel=hub`.

2. Branding render
- UI loads official icon/logo/hero from `frontend/public/branding/*`.
- If an asset fails, fallback visuals are shown without blocking flow.

3. Review commercial shell
- User sees discipline cards, promotions, plan cards, and plan comparison.
- Licensing shell remains local-safe (trial/starter/pro/enterprise contract).

4. Review institutional/legal block
- Product ownership, contact email, and proprietary notice are displayed.
- Official presence links are shown only when confirmed.
- Legal/commercial links are surfaced as prepared when no public URL is confirmed.

5. Continue product action
- User can initiate module flow (e.g., Vesta/Saturno/Mercurio) or choose commercial CTA.

6. Current limits
- Billing, checkout, and definitive entitlement activation remain pending.

## Workflow: Product Hub Licensing API Integration (Sprint 21, 2026-03-11)

1. Open Product Hub
- User opens `hub` panel from default shell or `?panel=hub`.

2. Load canonical licensing status
- Frontend calls `GET /licensing/status`.
- If available, Product Hub renders backend plan/trial/entitlements.
- If unavailable or disabled, fallback local snapshot is applied.

3. Start trial from Hub
- Trial CTA calls `POST /licensing/trial/start`.
- Frontend refreshes with `GET /licensing/status` after mutation.

4. Upgrade/update plan from Hub
- Plan CTA calls `POST /licensing/plan/update`.
- Frontend refreshes with `GET /licensing/status`.

5. Discipline entitlement guard
- Discipline action can validate entitlement via `POST /licensing/check`.
- UI resolves to:
  - modulo incluido
  - iniciar trial
  - atualizar plano
  - modulo indisponivel

6. Tenant fallback policy
- If no tenant context is available in frontend shell, requests use `tenant_default`.
- Multi-tenant tenant resolution remains pending.

7. Current limits
- No billing provider integration in runtime.
- No Asaas checkout flow in this sprint.

## Workflow: Product Hub -> Asaas Billing -> Licensing (Sprint 22, 2026-03-11)

1. User selects commercial CTA in Product Hub
- `Assinar` or `Atualizar plano` triggers billing session request.

2. Checkout session creation
- Frontend calls `POST /billing/checkout/session`.
- Backend creates/reuses customer and checkout id.
- License state is marked `pending_payment`.

3. User is redirected to checkout URL
- Product Hub opens `checkout_url` in a new browser tab/window when available.

4. Webhook updates billing outcome
- Asaas sends webhook to `POST /billing/webhooks/asaas` (or `/webhooks/asaas` alias).
- Backend applies idempotent processing and updates canonical license state.

5. Licensing status refresh
- Frontend reloads `GET /licensing/status`.
- Commercial state is rendered as:
  - `trial`
  - `pending_payment`
  - `active_subscription`
  - `inactive`

6. Fallback policy
- If `ENABLE_ASAAS_BILLING=false` or billing call fails:
  - Product Hub keeps flow operable through licensing fallback behavior.
  - `/licensing/status` remains canonical source for UI state.

7. Current limits
- No advanced webhook signature/antifraud handling in this sprint.
- No complete refund/reconciliation orchestration.
- No full tenant account model beyond safe defaults.

## Workflow: Hugging Face Spaces Public Demo (Sprint 23, 2026-03-11)

1. Open public demo package
- Deploy `demo/hf_space/` to a Hugging Face Static Space.
- Demo runs as static frontend only.

2. View branded landing
- User sees official logo/icon/hero and product message.
- Legal/commercial note is shown with official contact.

3. Choose discipline (mock)
- User selects one discipline card.
- UI marks whether current selected plan unlocks that discipline.

4. Choose plan (mock)
- User selects trial/starter/pro/enterprise card.
- Discipline availability and summary update locally.

5. Run onboarding preview (mock)
- User executes simulated chain:
  - criar projeto
  - importar IFC
  - abrir editor
- Result panel explains expected behavior in full product runtime.

6. Final CTA
- User can choose:
  - instalar localmente
  - solicitar trial
  - abrir backend oficial

7. Current limits
- No backend calls.
- No billing/checkout/webhook integration.
- No real BIM processing in the public demo.
