# Aurion BIM Product Sprints

Generated: 2026-03-09

Sprints for missing functionalities to achieve 100% SaaS readiness.

## Sprint: Implement Legal Endpoints

**Feature:** Legal acceptance and documentation access

**Files to create:**
- apps/backend_orchestrator/legal.py
- Update apps/backend_orchestrator/app.py to include legal routes

**Tests:**
- tests/test_legal.py

**Documentation:**
- Update docs/FEATURE_COMPLETENESS_REPORT.md

## Sprint: Implement Project Management

**Feature:** Full CRUD for projects

**Files to create:**
- apps/backend_orchestrator/projects.py
- Update apps/backend_orchestrator/app.py
- Update apps/frontend/app.py for project UI

**Tests:**
- tests/test_projects.py

**Documentation:**
- docs/PROJECT_MANAGEMENT.md

## Sprint: Enhance Vesta Advanced Features

**Feature:** Auto-generate floor plans, update elements, copy levels

**Files to create:**
- Update apps/vesta/engine_vesta_app.py with new endpoints
- apps/vesta/floorplan_generator.py

**Tests:**
- tests/test_vesta_advanced.py

**Documentation:**
- Update apps/vesta/README.md

## Sprint: Implement Vulcano Columns

**Feature:** Create structural columns

**Files to create:**
- Update apps/vulcano/engine_vulcano_app.py with /pilares endpoint
- apps/vulcano/structural_elements.py

**Tests:**
- tests/test_vulcano_columns.py

**Documentation:**
- docs/VULCANO_MODULE.md (update)

## Sprint: Implement Flora Module

**Feature:** Landscaping elements (trees, plants, irrigation)

**Files to create:**
- apps/flora/engine_flora_app.py
- apps/flora/schemas.py
- apps/flora/store.py

**Tests:**
- tests/test_flora.py

**Documentation:**
- docs/FLORA_MODULE.md

## Sprint: Implement Stadium Module

**Feature:** Sports facilities (courts, arenas)

**Files to create:**
- apps/stadium/engine_stadium_app.py
- apps/stadium/schemas.py
- apps/stadium/store.py

**Tests:**
- tests/test_stadium.py

**Documentation:**
- docs/STADIUM_MODULE.md

## Sprint: Implement Lares Module

**Feature:** Interior design and ergonomics

**Files to create:**
- apps/lares/engine_lares_app.py
- apps/lares/schemas.py
- apps/lares/store.py

**Tests:**
- tests/test_lares.py

**Documentation:**
- docs/lares_MODULE.md

## Sprint: Implement Topos Module

**Feature:** Terrain editing and topography

**Files to create:**
- apps/topos/engine_topos_app.py
- apps/topos/schemas.py
- apps/topos/store.py

**Tests:**
- tests/test_topos.py

**Documentation:**
- docs/TOPOS_MODULE.md

## Sprint: Implement Apolo Module

**Feature:** Solar/photovoltaic systems

**Files to create:**
- apps/apolo/engine_apolo_app.py
- apps/apolo/schemas.py
- apps/apolo/store.py

**Tests:**
- tests/test_apolo.py

**Documentation:**
- docs/APOLO_MODULE.md

## Sprint: Add SINAPI Meta Endpoint

**Feature:** SINAPI metadata access

**Files to create:**
- Update apps/saturno/engine_saturno_app.py with /meta endpoint

**Tests:**
- tests/test_sinapi_meta.py

**Documentation:**
- Update docs/SATURNO_MODULE.md

## Sprint: User Workflows Design

**Feature:** End-to-end user workflows

**Files to create:**
- docs/USER_WORKFLOWS.md

**Tests:**
- N/A

**Documentation:**
- docs/USER_WORKFLOWS.md

## Sprint: UX Layer Validation

**Feature:** Ensure UI for all features

**Files to create:**
- Update apps/frontend/app.py with full UI

**Tests:**
- Manual testing

**Documentation:**
- docs/UX_VALIDATION.md

## Sprint: Product Hardening

**Feature:** Add validations, error handling, permissions

**Files to create:**
- Update all apps/ with validations
- libs/common/validation.py

**Tests:**
- tests/test_validations.py

**Documentation:**
- docs/SECURITY_AND_VALIDATION.md

## Sprint: Test Generation

**Feature:** Unit, integration, smoke tests

**Files to create:**
- tests/ for all modules
- tools/smoke_tests.py

**Tests:**
- All new tests

**Documentation:**
- docs/TESTING_GUIDE.md

## Sprint: Full Product Pipeline

**Feature:** End-to-end pipeline

**Files to create:**
- tools/smoke_full_product_pipeline.py

**Tests:**
- tests/test_full_pipeline.py

**Documentation:**
- docs/FULL_PRODUCT_PIPELINE.md

## Sprint: Update Master Documentation

**Feature:** Update AURION_MASTER_DEV_DOCUMENT.md

**Files to create:**
- Update docs/AURION_MASTER_DEV_DOCUMENT.md

**Tests:**
- N/A

**Documentation:**
- docs/AURION_MASTER_DEV_DOCUMENT.md

## Sprint: Create User Guide

**Feature:** User documentation

**Files to create:**
- docs/USER_GUIDE.md

**Tests:**
- N/A

**Documentation:**
- docs/USER_GUIDE.md

## Sprint: Final Validation

**Feature:** Compile, test, validate

**Files to create:**
- Run validation scripts

**Tests:**
- All tests pass

**Documentation:**
- docs/FINAL_VALIDATION_REPORT.md
## Sprint: Orchestration Minimum Contract Hardening (SAFE MODE)

**Feature:** Reduce ambiguity across orchestrator entrypoints without architectural merge.

**Files created:**
- `tests/integration/test_orchestration_entrypoints_contract.py`
- `tools/pytest_sharded_gate.py`

**Files updated:**
- `apps/orchestrator_app.py`
- `apps/orchestrator/orchestrator_app.py`
- `apps/backend_orchestrator/app.py`

**Deliverables:**
- Compatibility aliases for engine health contracts (`/api/health/engines`, `/registry/health`)
- Minimal contract tests across the three entrypoints
- Offline sharded validation strategy and runner

**Out of scope (explicit):**
- Merging the three orchestrators
- Full project payload contract unification
- Broad routing architecture rewrite

## Sprint: Test Hardening + Canonical Project Contract (SAFE MODE)

**Feature:** Close remaining backend hardening gaps with minimal changes.

**Files updated (core):**
- `apps/orchestrator_app.py`
- `apps/orchestrator/orchestrator_app.py`
- `apps/backend_orchestrator/app.py`
- `apps/core/contracts.py`
- `apps/core/project_model.py`

**Files updated (test hardening):**
- `apps/poseidon/engine_poseidon_app.py`
- `apps/hephaestus/engine_hephaestus_app.py`
- `apps/athena/engine_athena_app.py`
- `apps/apollo/engine_apollo_app.py`
- `apps/project/tasks.py`
- `apps/project/workflow.py`
- `tests/integration/test_orchestration_entrypoints_contract.py`

**Deliverables:**
- Canonical minimum contract for `POST /projects` adopted across three entrypoints.
- Legacy payload compatibility maintained.
- Broken shards repaired (`m-r`, `t-z`) without architecture refactor.
- Sharded gate now fully passing in local offline execution.

**Operational status:**
- `python tools/pytest_sharded_gate.py --timeout 300 --include-unit --include-integration` -> PASS in all shards.
- Monolithic `pytest --ignore=tests/_experimental -q` still exceeds operational timeout budget.

**Out of scope (explicit):**
- Merging entrypoints into a single orchestrator.
- Broad routing/persistence architecture redesign.

## Sprint: Admin Panel Foundation (SAFE MODE)

**Feature:** Create backend administrative API foundation for productization.

**Files created:**
- `apps/admin/admin_app.py`
- `tests/integration/test_admin_panel_basic.py`

**Files updated:**
- `docs/AURION_MASTER_DEV_DOCUMENT.md`
- `docs/FEATURE_COMPLETENESS_REPORT.md`
- `docs/PRODUCT_SPRINTS.md`

**Deliverables:**
- Administrative aggregation endpoints:
  - `GET /admin/system/health`
  - `GET /admin/engines`
  - `GET /admin/projects`
  - `GET /admin/metrics/basic`
- Data aggregation reused from orchestrator/project services (no architecture refactor).
- Offline integration coverage for all admin endpoints.

**Operational status:**
- `python -m compileall apps tests tools -q` -> PASS
- `python tools/pytest_sharded_gate.py --timeout 300 --include-unit --include-integration` -> PASS

**Out of scope (explicit):**
- Full Admin UI implementation.
- Entrypoint consolidation/refactor.
- External observability stack integration (Prometheus/Grafana runtime).

## Sprint: Admin Authentication + Access Control (SAFE MODE)

**Feature:** Add minimal authentication layer for administrative endpoints.

**Files created:**
- `apps/core/admin_auth.py`
- `tests/integration/test_admin_auth.py`

**Files updated:**
- `apps/admin/admin_app.py`
- `tests/integration/test_admin_panel_basic.py`
- `docs/AURION_MASTER_DEV_DOCUMENT.md`
- `docs/FEATURE_COMPLETENESS_REPORT.md`
- `docs/PRODUCT_SPRINTS.md`

**Deliverables:**
- Admin token validation using environment variable:
  - `AURION_ADMIN_TOKEN`
- Required header for `/admin/*`:
  - `Authorization: Bearer <token>`
- Protected endpoints:
  - `GET /admin/system/health`
  - `GET /admin/engines`
  - `GET /admin/projects`
  - `GET /admin/metrics/basic`
- Integration tests for unauthorized and authorized access.

**Operational status:**
- `python -m compileall apps tests tools -q` -> PASS
- `python tools/pytest_sharded_gate.py --timeout 300 --include-unit --include-integration` -> PASS

**Out of scope (explicit):**
- Full user/role management system.
- OAuth/JWT integration.
- Broad auth refactor across non-admin APIs.

## Sprint: Admin UI Foundation (SAFE MODE)

**Feature:** Build minimum Admin Panel UI consuming stable admin backend contracts.

**Files created:**
- `frontend/src/api/admin.ts`
- `frontend/src/state/adminSession.ts`
- `frontend/src/components/admin/AdminLogin.tsx`
- `frontend/src/components/admin/AdminDashboard.tsx`
- `frontend/src/components/admin/AdminEngines.tsx`
- `frontend/src/components/admin/AdminProjects.tsx`
- `frontend/src/components/admin/BasicMetricsCard.tsx`
- `frontend/src/components/admin/index.ts`
- `frontend/src/modules/AdminModule.tsx`
- `frontend/src/modules/AdminModule.test.tsx`

**Files updated:**
- `frontend/src/modules/index.ts`
- `frontend/src/app/ModuleRouter.tsx`
- `frontend/src/types/index.ts`
- `frontend/src/state/appStore.ts`
- `frontend/src/api/index.ts`
- `docs/AURION_MASTER_DEV_DOCUMENT.md`
- `docs/FEATURE_COMPLETENESS_REPORT.md`
- `docs/PRODUCT_SPRINTS.md`
- `docs/USER_WORKFLOWS.md`

**Deliverables:**
- Minimal admin login UX via bearer token.
- Dashboard view with system health + basic metrics.
- Engines view with engine status list.
- Projects view with project summary list.
- Frontend handling for missing token and backend `401` (session clear + login redirect UX).

**Operational status:**
- `python -m compileall apps tests tools -q` -> PASS
- `python tools/pytest_sharded_gate.py --timeout 300 --include-unit --include-integration` -> PASS

**Out of scope (explicit):**
- Full RBAC and user management.
- Admin audit logs UX.
- Backend contract expansion for pagination/filtering.

## Sprint: User Onboarding Flow (SAFE MODE)

**Feature:** Implement first-run onboarding wizard for initial user activation.

**Files created:**
- `frontend/src/modules/OnboardingModule.tsx`
- `frontend/src/components/onboarding/OnboardingWelcome.tsx`
- `frontend/src/components/onboarding/OnboardingCreateProject.tsx`
- `frontend/src/components/onboarding/OnboardingImportSample.tsx`
- `frontend/src/components/onboarding/OnboardingOpenEditor.tsx`
- `frontend/src/components/onboarding/index.ts`
- `frontend/src/state/onboardingState.ts`
- `frontend/src/api/onboarding.ts`
- `frontend/src/modules/OnboardingModule.test.tsx`
- `frontend/public/samples/latest.ifc`

**Files updated:**
- `frontend/src/modules/index.ts`
- `frontend/src/app/ModuleRouter.tsx`
- `frontend/src/types/index.ts`
- `frontend/src/api/index.ts`
- `docs/AURION_MASTER_DEV_DOCUMENT.md`
- `docs/USER_WORKFLOWS.md`
- `docs/PRODUCT_SPRINTS.md`

**Deliverables:**
- First-run detection and onboarding wizard flow:
  - Welcome
  - Create first project
  - Import sample IFC
  - Open model in editor
- Local onboarding persistence (`localStorage`) with:
  - `firstRun`
  - `currentStep`
  - `completed`
- Reuse of sample IFC model from repository for onboarding import.

**Operational status:**
- `python -m compileall apps tests tools -q` -> PASS
- `python tools/pytest_sharded_gate.py --timeout 300 --include-unit --include-integration` -> PASS

**Out of scope (explicit):**
- Workspace/tenant provisioning overhaul.
- Multi-user onboarding or RBAC changes.
- Engine/backend contract redesign.

## Sprint: Plugin Marketplace UI Foundation (SAFE MODE)

**Feature:** Build minimum Plugin Marketplace UI without changing plugin runtime internals.

**Files created:**
- `frontend/src/api/plugins.ts`
- `frontend/src/components/marketplace/PluginList.tsx`
- `frontend/src/components/marketplace/PluginCard.tsx`
- `frontend/src/components/marketplace/PluginDetails.tsx`
- `frontend/src/components/marketplace/PluginInstallButton.tsx`
- `frontend/src/components/marketplace/index.ts`
- `frontend/src/modules/MarketplaceModule.tsx`
- `frontend/src/modules/MarketplaceModule.test.tsx`

**Files updated:**
- `frontend/src/modules/index.ts`
- `frontend/src/app/ModuleRouter.tsx`
- `frontend/src/types/index.ts`
- `frontend/src/api/index.ts`
- `frontend/src/components/layout/Sidebar.tsx`
- `docs/AURION_MASTER_DEV_DOCUMENT.md`
- `docs/FEATURE_COMPLETENESS_REPORT.md`
- `docs/PRODUCT_SPRINTS.md`

**Deliverables:**
- Marketplace module integrated in shell/module routing.
- Plugin discovery list and detail rendering.
- Basic install and execute actions wired through frontend API client.
- Safe fallback stubs when plugin backend endpoints are unavailable.
- Focused frontend tests for list/install/execute flows.

**Operational status:**
- `python -m compileall apps tests tools -q` -> pending execution in this sprint validation step.
- `python tools/pytest_sharded_gate.py --timeout 300 --include-unit --include-integration` -> pending execution in this sprint validation step.

**Out of scope (explicit):**
- Plugin runtime refactor.
- Backend plugin contract redesign.
- External marketplace integrations.

## Sprint: Plugin HTTP Contracts + Marketplace Backend Integration (SAFE MODE)

**Feature:** Connect Marketplace UI to real backend contracts with minimal stable plugin endpoints.

**Files created:**
- `apps/plugins/http_contracts.py`
- `tests/integration/test_plugins_contract.py`

**Files updated:**
- `apps/backend_orchestrator/app.py`
- `apps/orchestrator_app.py`
- `apps/orchestrator/orchestrator_app.py`
- `frontend/src/api/plugins.ts`
- `frontend/src/modules/MarketplaceModule.tsx`
- `frontend/src/components/marketplace/PluginCard.tsx`
- `frontend/src/components/marketplace/PluginDetails.tsx`
- `docs/AURION_MASTER_DEV_DOCUMENT.md`
- `docs/FEATURE_COMPLETENESS_REPORT.md`
- `docs/PRODUCT_SPRINTS.md`

**Deliverables:**
- Canonical plugin HTTP contracts:
  - `GET /plugins/list`
  - `POST /plugins/install`
  - `POST /plugins/execute`
- Canonical payload/response shape with legacy payload compatibility (`name` alias).
- Shared plugin contract integration service reusing current runtime modules.
- Marketplace frontend API now consumes real `/plugins/*` endpoints with fallback as contingency.
- Focused backend integration tests for plugin contract behavior.

**Operational status:**
- `python -m compileall apps tests tools -q` -> PASS
- `python -m pytest tests/integration/test_plugins_contract.py -q` -> PASS
- `python tools/pytest_sharded_gate.py --timeout 300 --include-unit --include-integration` -> pending final gate execution in this sprint closeout.

**Out of scope (explicit):**
- Persistent plugin installation database.
- Full marketplace monetization/lifecycle.
- Advanced sandbox/runtime redesign.

## Sprint: AI Layout Improvements (SAFE MODE)

**Feature:** Harden existing AI generation/optimization modules with deterministic offline contracts.

**Files created:**
- `apps/ai/layout_optimizer.py`
- `tests/unit/test_ai_project_generator.py`
- `tests/unit/test_ai_layout_optimizer.py`
- `tests/integration/test_ai_contracts.py`

**Files updated:**
- `apps/ai/project_generator.py`
- `docs/AURION_MASTER_DEV_DOCUMENT.md`
- `docs/FEATURE_COMPLETENESS_REPORT.md`
- `docs/PRODUCT_SPRINTS.md`
- `docs/USER_WORKFLOWS.md`

**Deliverables:**
- Canonical project generator contract with lightweight alias normalization.
- Canonical layout optimizer contract with deterministic score and warnings.
- Legacy compatibility preserved for existing request/response patterns.
- Focused offline tests for valid/invalid payload, determinism, and minimal integration.

**Operational status:**
- `python -m pytest tests/unit/test_ai_project_generator.py tests/unit/test_ai_layout_optimizer.py tests/integration/test_ai_contracts.py tests/test_project_generator.py tests/test_ai_layout.py -q` -> PASS
- `python -m compileall apps tests tools -q` -> pending final validation run.
- `python tools/pytest_sharded_gate.py --timeout 300 --include-unit --include-integration` -> pending final validation run.

**Out of scope (explicit):**
- External LLM/provider integration.
- Advanced optimization engines.
- Broad AI architecture refactor.

## Sprint: Simulation Engine Refinement (SAFE MODE)

**Feature:** Harden existing urban simulation engines with deterministic canonical contracts.

**Files created:**
- `tests/unit/test_city_model.py`
- `tests/unit/test_urban_metrics.py`
- `tests/unit/test_energy_district.py`

**Files updated:**
- `apps/urban/city_model.py`
- `apps/urban/urban_metrics.py`
- `apps/urban/energy_district.py`
- `docs/AURION_MASTER_DEV_DOCUMENT.md`
- `docs/FEATURE_COMPLETENESS_REPORT.md`
- `docs/PRODUCT_SPRINTS.md`

**Deliverables:**
- Canonical city model contract:
  - input: `project_id`, `geometry`, `metadata`
  - output: `status`, `city_model`, `warnings`
- Canonical urban metrics contract:
  - input: `project_id`, `city_model`
  - output: `density`, `floor_area_ratio`, `open_space_ratio`
- Canonical energy district contract:
  - input: `project_id`, `buildings`
  - output: `energy_demand`, `peak_load`, `warnings`
- Payload validation and safe fallback behavior added.
- Deterministic outputs for offline testability.
- Legacy urban entrypoints preserved for backward compatibility.

**Operational status:**
- `python -m pytest tests/unit/test_city_model.py tests/unit/test_urban_metrics.py tests/unit/test_energy_district.py tests/test_urban_simulation.py -q` -> PASS
- `python -m compileall apps tests tools -q` -> PASS
- `python tools/pytest_sharded_gate.py --timeout 300 --include-unit --include-integration` -> PASS

**Out of scope (explicit):**
- Advanced simulation algorithms and calibration pipelines.
- Backend entrypoint consolidation/refactor.
- External services or cloud integrations.

## Sprint: Simulation HTTP Endpoints + Workflow Integration (SAFE MODE)

**Feature:** Expose canonical urban simulation endpoints and connect to project workflow.

**Files created:**
- `apps/urban/http_contracts.py`
- `tests/integration/test_simulation_contract.py`
- `tests/integration/test_simulation_workflow.py`

**Files updated:**
- `apps/backend_orchestrator/app.py`
- `apps/orchestrator_app.py`
- `apps/orchestrator/orchestrator_app.py`
- `docs/AURION_MASTER_DEV_DOCUMENT.md`
- `docs/FEATURE_COMPLETENESS_REPORT.md`
- `docs/PRODUCT_SPRINTS.md`

**Deliverables:**
- Canonical simulation endpoints exposed:
  - `GET /simulation/city-model`
  - `POST /simulation/urban-metrics`
  - `POST /simulation/energy-district`
- Shared simulation HTTP adapter to reuse existing urban engines without duplicating logic.
- Predictable validation and error mapping in HTTP layer.
- Workflow integration coverage:
  - `POST /projects` -> `GET /simulation/city-model` -> `POST /simulation/urban-metrics` -> `POST /simulation/energy-district`

**Operational status:**
- `python -m pytest tests/integration/test_simulation_contract.py tests/integration/test_simulation_workflow.py -q` -> PASS
- `python -m compileall apps tests tools -q` -> PASS
- `python tools/pytest_sharded_gate.py --timeout 300 --include-unit --include-integration` -> PASS

**Out of scope (explicit):**
- Complex multi-step simulation orchestration pipelines.
- Broad orchestrator architecture merge/refactor.
- External/cloud simulation services.

## Sprint: RBAC + Admin Audit Layer (SAFE MODE)

**Feature:** Add minimal administrative RBAC and audit logging across admin/plugin/simulation actions.

**Files created:**
- `apps/core/rbac.py`
- `tests/unit/test_rbac.py`
- `tests/integration/test_admin_audit.py`

**Files updated:**
- `apps/core/admin_auth.py`
- `apps/core/audit.py`
- `apps/admin/admin_app.py`
- `apps/backend_orchestrator/app.py`
- `apps/orchestrator_app.py`
- `apps/orchestrator/orchestrator_app.py`
- `docs/AURION_MASTER_DEV_DOCUMENT.md`
- `docs/FEATURE_COMPLETENESS_REPORT.md`
- `docs/PRODUCT_SPRINTS.md`

**Deliverables:**
- Role-permission matrix with `admin`, `operator`, `viewer`.
- Canonical permission check function: `check_permission(role, action)`.
- Role-aware admin authentication with action-level authorization.
- Dedicated admin audit stream with required fields:
  - `timestamp`, `endpoint`, `actor`, `action`, `status`
- Audit integration in:
  - `/admin/*`
  - `/plugins/*`
  - `/simulation/*`

**Operational status:**
- `python -m pytest tests/unit/test_rbac.py tests/integration/test_admin_audit.py tests/integration/test_admin_auth.py tests/integration/test_admin_panel_basic.py tests/integration/test_plugins_contract.py tests/integration/test_simulation_contract.py tests/integration/test_simulation_workflow.py -q` -> PASS
- `python -m compileall apps tests tools -q` -> PASS
- `python tools/pytest_sharded_gate.py --timeout 300 --include-unit --include-integration` -> PASS

**Out of scope (explicit):**
- Full user-management and identity provider integration.
- Token issuance/rotation service.
- Complex policy engine (ABAC/relation-based).

## Sprint: Deploy Readiness + Runtime Hardening (SAFE MODE)

**Feature:** Consolidate runtime health/readiness probes and add basic deploy observability.

**Files created:**
- `apps/core/feature_flags.py`
- `apps/core/runtime_metrics.py`
- `tests/integration/test_runtime_health.py`
- `tests/integration/test_feature_flags.py`

**Files updated:**
- `apps/core/config.py`
- `apps/orchestrator_app.py`
- `apps/backend_orchestrator/app.py`
- `apps/orchestrator/orchestrator_app.py`
- `docs/AURION_MASTER_DEV_DOCUMENT.md`
- `docs/FEATURE_COMPLETENESS_REPORT.md`
- `docs/PRODUCT_SPRINTS.md`

**Deliverables:**
- Consolidated runtime endpoint:
  - `GET /system/health` with `status`, `uptime`, `engines`, `plugins`, `simulation`
- New readiness probe:
  - `GET /system/ready`
  - checks core modules, RBAC, audit logger, plugin registry
- New basic metrics endpoint:
  - `GET /system/metrics/basic`
  - `request_count`, `error_count`, `active_plugins`, `simulation_runs`
- Environment config support with safe fallback for:
  - `AURION_ENV`, `AURION_ADMIN_TOKEN`, `AURION_AUDIT_PATH`, `AURION_FEATURE_FLAGS`
- Feature flags support:
  - `ENABLE_AI`, `ENABLE_SIMULATION`, `ENABLE_PLUGINS` (all default `True`)

**Operational status:**
- `python -m pytest tests/integration/test_runtime_health.py tests/integration/test_feature_flags.py tests/test_system_health.py tests/integration/test_plugins_contract.py tests/integration/test_simulation_contract.py tests/integration/test_simulation_workflow.py -q` -> PASS
- `python -m compileall apps tests tools -q` -> PASS
- `python tools/pytest_sharded_gate.py --timeout 300 --include-unit --include-integration` -> PASS

**Out of scope (explicit):**
- Distributed telemetry/metrics stack (Prometheus/OpenTelemetry pipeline).
- Automatic orchestration deployment scripts.
- Full production SLO alerting layer.

## Sprint: Enterprise Deployment Hardening (SAFE MODE)

**Feature:** Harden runtime/deploy operations for enterprise baseline without changing main API contracts.

**Files created:**
- `apps/core/backup.py`
- `tests/unit/test_feature_flags_env.py`
- `tests/integration/test_runtime_metrics_history.py`
- `tests/integration/test_admin_audit_read.py`
- `tests/integration/test_backup_basics.py`

**Files updated:**
- `apps/core/config.py`
- `apps/core/runtime_metrics.py`
- `apps/core/audit.py`
- `apps/admin/admin_app.py`
- `apps/backend_orchestrator/app.py`
- `apps/orchestrator/orchestrator_app.py`
- `apps/orchestrator_app.py`
- `docs/AURION_MASTER_DEV_DOCUMENT.md`
- `docs/FEATURE_COMPLETENESS_REPORT.md`
- `docs/PRODUCT_SPRINTS.md`

**Deliverables:**
- Environment rollout policy for feature flags:
  - `AURION_ENV` normalized to `dev|staging|prod`
  - override precedence: defaults -> `AURION_FEATURE_FLAGS` -> `AURION_FEATURE_FLAGS_<ENV>`
- Runtime metrics history added (rotating in-memory samples) with endpoint:
  - `GET /system/metrics/history`
- Audit operational hardening:
  - daily jsonl rotation preserved
  - retention policy (`AURION_AUDIT_RETENTION_DAYS`)
  - filtered admin read endpoint:
    - `GET /admin/audit/logs` (`actor`, `action`, `status`, `limit`)
- Backup baseline:
  - `POST /admin/system/backup`
  - local snapshot for config, retained audit logs, runtime metrics history

**Operational status:**
- `python -m compileall apps tests tools -q` -> PASS
- `python tools/pytest_sharded_gate.py --timeout 300 --include-unit --include-integration` -> PASS

**Out of scope (explicit):**
- Full restore workflow and disaster-recovery automation.
- Distributed observability backend.
- Full multi-tenant identity/auth redesign.

## Sprint: Recovery + Operations Hardening (SAFE MODE)

**Feature:** Complete minimum operational recovery cycle with restore, retention tasks, and integrity checks.

**Files created:**
- `apps/core/maintenance.py`
- `tests/integration/test_backup_restore.py`
- `tests/integration/test_maintenance_rotation.py`
- `tests/integration/test_integrity_check.py`

**Files updated:**
- `apps/core/backup.py`
- `apps/core/runtime_metrics.py`
- `apps/core/config.py`
- `apps/admin/admin_app.py`
- `apps/backend_orchestrator/app.py`
- `apps/orchestrator/orchestrator_app.py`
- `apps/orchestrator_app.py`
- `docs/AURION_MASTER_DEV_DOCUMENT.md`
- `docs/FEATURE_COMPLETENESS_REPORT.md`
- `docs/PRODUCT_SPRINTS.md`

**Deliverables:**
- Backup manifest hardened:
  - required `backup_manifest.json`
  - `timestamp`, `aurion_version`, `files`, `checksum`
- Restore baseline added:
  - `restore_backup(path)` in `apps/core/backup.py`
  - admin endpoint `POST /admin/system/restore`
- Maintenance tasks added:
  - `rotate_audit_logs()`
  - `rotate_backups()`
  - `cleanup_metrics_history()`
- Integrity endpoint added:
  - `GET /system/integrity`

**Operational status:**
- `python -m compileall apps tests tools -q` -> PASS
- `python tools/pytest_sharded_gate.py --timeout 300 --include-unit --include-integration` -> PASS

**Out of scope (explicit):**
- Full disaster-recovery orchestration and state replay beyond operational artifacts.
- External backup storage providers and distributed schedulers.

## Sprint: SaaS Product Hub + Licensing Shell (SAFE MODE)

**Feature:** First commercial shell for discipline selection and plan/licensing visibility.

**Files created:**
- `frontend/src/modules/ProductHubModule.tsx`
- `frontend/src/modules/ProductHubModule.test.tsx`
- `frontend/src/modules/productHubConfig.ts`
- `frontend/src/components/hub/DisciplineCard.tsx`
- `frontend/src/components/hub/SubscriptionCard.tsx`
- `frontend/src/components/hub/PromotionBanner.tsx`
- `frontend/src/components/hub/PlanComparisonLite.tsx`
- `frontend/src/components/hub/index.ts`
- `frontend/src/api/licensing.ts`
- `frontend/src/state/licensingState.ts`

**Files updated:**
- `frontend/src/app/ModuleRouter.tsx`
- `frontend/src/components/layout/Sidebar.tsx`
- `frontend/src/state/appStore.ts`
- `frontend/src/modules/index.ts`
- `frontend/src/types/index.ts`
- `frontend/src/api/index.ts`
- `docs/AURION_MASTER_DEV_DOCUMENT.md`
- `docs/FEATURE_COMPLETENESS_REPORT.md`
- `docs/PRODUCT_SPRINTS.md`
- `docs/USER_WORKFLOWS.md`

**Deliverables:**
- Product Hub module with discipline cards and CTA shell.
- Plan cards, promotions, and lightweight comparison table.
- Licensing shell fallback contract (`trial|starter|pro|enterprise`).
- Navigation integration preserving existing module access.

**Out of scope:**
- Real checkout/billing flow.
- Asaas integration.
- Final entitlement activation and multi-tenant licensing.

## Sprint: Branding + Legal Integration for SaaS Product Hub (SAFE MODE)

**Feature:** Apply official brand identity and legal/commercial surface to Product Hub frontend shell.

**Files created:**
- `frontend/src/theme/aurionBrand.ts`
- `frontend/public/branding/aurion_bim_logo_principal.png`
- `frontend/public/branding/aurion_bim_icon.png`
- `frontend/public/branding/site_hero_aurion_bim.png`

**Files updated:**
- `frontend/src/modules/ProductHubModule.tsx`
- `frontend/src/modules/ProductHubModule.test.tsx`
- `frontend/src/components/hub/DisciplineCard.tsx`
- `frontend/src/components/hub/SubscriptionCard.tsx`
- `frontend/src/components/layout/Header.tsx`
- `frontend/src/components/layout/Sidebar.tsx`
- `docs/AURION_MASTER_DEV_DOCUMENT.md`
- `docs/FEATURE_COMPLETENESS_REPORT.md`
- `docs/PRODUCT_SPRINTS.md`
- `docs/USER_WORKFLOWS.md`

**Deliverables:**
- Centralized branding tokens and legal metadata.
- Official logo/icon/hero integrated with fallback-safe behavior.
- Legal/commercial footer block and official links surface.
- Product Hub prepared for future checkout/licensing integration.

**Out of scope:**
- real checkout
- real billing (Asaas)
- definitive license activation backend

## Sprint: Frontend Licensing Integration (SAFE MODE)

**Feature:** Connect Product Hub frontend shell to canonical backend licensing API with safe fallback.

**Files created:**
- `frontend/src/api/licensing.test.ts`

**Files updated:**
- `frontend/src/api/licensing.ts`
- `frontend/src/state/licensingState.ts`
- `frontend/src/modules/ProductHubModule.tsx`
- `frontend/src/components/hub/DisciplineCard.tsx`
- `frontend/src/components/hub/SubscriptionCard.tsx`
- `frontend/src/components/hub/PlanComparisonLite.tsx`
- `frontend/src/modules/ProductHubModule.test.tsx`
- `docs/AURION_MASTER_DEV_DOCUMENT.md`
- `docs/FEATURE_COMPLETENESS_REPORT.md`
- `docs/PRODUCT_SPRINTS.md`
- `docs/USER_WORKFLOWS.md`

**Deliverables:**
- Frontend licensing API switched to:
  - `GET /licensing/status`
  - `POST /licensing/trial/start`
  - `POST /licensing/plan/update`
  - `POST /licensing/check`
- Product Hub state now includes:
  - `plan`, `trial_active`, `days_remaining`, `licensed_modules`, `entitlements`, `loading`, `error`
- Trial and plan upgrade CTAs now trigger backend calls and then refresh license status.
- Fallback policy preserved for unavailable/disabled licensing API.

**Out of scope:**
- Asaas integration
- checkout flow
- full tenant-aware licensing orchestration

## Sprint: Asaas Checkout + Billing Wiring (SAFE MODE)

**Feature:** First real commercial billing wiring using Asaas contracts, preserving `/licensing/*` as canonical commercial/licensing state.

**Files created:**
- `apps/licensing/asaas_client.py`
- `apps/licensing/billing_service.py`
- `apps/licensing/billing_store.py`
- `tests/integration/test_billing_asaas_contract.py`
- `tests/integration/test_billing_webhook_flow.py`
- `data/billing_events.json`

**Files updated:**
- `apps/licensing/license_model.py`
- `apps/licensing/licensing_store.py`
- `apps/licensing/licensing_service.py`
- `apps/licensing/licensing_contracts.py`
- `apps/core/config.py`
- `apps/core/feature_flags.py`
- `apps/backend_orchestrator/app.py`
- `frontend/src/api/licensing.ts`
- `frontend/src/state/licensingState.ts`
- `frontend/src/modules/ProductHubModule.tsx`
- `frontend/src/api/licensing.test.ts`
- `docs/AURION_MASTER_DEV_DOCUMENT.md`
- `docs/FEATURE_COMPLETENESS_REPORT.md`
- `docs/PRODUCT_SPRINTS.md`
- `docs/USER_WORKFLOWS.md`

**Deliverables:**
- New billing endpoints:
  - `POST /billing/checkout/session`
  - `POST /billing/subscriptions/create`
  - `GET /billing/subscriptions/current`
  - `POST /billing/webhooks/asaas` (and alias `/webhooks/asaas`)
- `ENABLE_ASAAS_BILLING` feature flag added and enforced.
- Local webhook idempotency storage for duplicate event protection.
- Product Hub checkout trigger wired to backend billing flow.
- Licensing status now carries commercial status fields (`payment_status`, `commercial_status`, external ids, billing cycle).

**Out of scope:**
- anti-fraud and advanced payment risk handling
- full refunds lifecycle
- full multi-tenant billing/accounting model

## Sprint: Hugging Face Spaces Basic Demo (SAFE MODE)

**Feature:** Public static demo package for Hugging Face Spaces Free, isolated from production runtime/backend.

**Strategy selected:**
- Static Space (`sdk: static`) for lowest operational risk and zero backend dependency.

**Files created:**
- `demo/hf_space/README.md`
- `demo/hf_space/index.html`
- `demo/hf_space/styles.css`
- `demo/hf_space/app.js`
- `demo/hf_space/data/demo_copy.json`
- `demo/hf_space/data/disciplines.json`
- `demo/hf_space/data/plans.json`
- `demo/hf_space/data/license_state.json`
- `demo/hf_space/data/workflow.json`
- `demo/hf_space/data/legal_info.json`
- `demo/hf_space/assets/branding/aurion_bim_logo_principal.png`
- `demo/hf_space/assets/branding/aurion_bim_icon.png`
- `demo/hf_space/assets/branding/site_hero_aurion_bim.png`
- `docs/HF_SPACES_DEMO_GUIDE.md`

**Files updated:**
- `docs/AURION_MASTER_DEV_DOCUMENT.md`
- `docs/FEATURE_COMPLETENESS_REPORT.md`
- `docs/PRODUCT_SPRINTS.md`
- `docs/USER_WORKFLOWS.md`

**Deliverables:**
- Public landing + product hub visualization in a standalone static package.
- Mock flow with 4 steps:
  - escolher disciplina
  - escolher plano
  - simular onboarding
  - CTA final (trial/contato/install local)
- Official branding/legal contact and links surfaced with deterministic local data.
- Space publication metadata documented in package README and guide.

**Out of scope:**
- backend runtime integration
- checkout real / Asaas real
- webhook real
- BIM engine execution in Space

## Sprint: Performance, Memory and 3D Optimization Hardening (SAFE MODE)

**Feature:** Incremental hardening for CPU/memory usage and 3D pipeline efficiency before launch.

**Files created:**
- `tools/performance_resource_audit.py`
- `tools/analyze_3d_assets.py`
- `tests/unit/test_performance_resource_audit.py`
- `tests/unit/test_analyze_3d_assets.py`
- `docs/3D_OPTIMIZATION_POLICY.md`
- `docs/PERFORMANCE_AND_RESOURCE_REPORT.md`

**Files updated:**
- `frontend/src/components/viewer/BIMViewer.tsx`
- `frontend/src/components/viewer/Scene3D.tsx`
- `frontend/src/components/viewer/Camera.tsx`
- `frontend/src/components/viewer/Grid.tsx`
- `docs/AURION_MASTER_DEV_DOCUMENT.md`
- `docs/FEATURE_COMPLETENESS_REPORT.md`
- `docs/PRODUCT_SPRINTS.md`

**Deliverables:**
- Viewer resource cleanup hardened:
  - animation loop cancellation
  - dispose paths for geometry/material/texture
  - visibility-aware rendering
- Adaptive quality fallback:
  - high/balanced/low profile
  - pixel ratio and shadow policy by scene density
- Lightweight proxy rendering:
  - `InstancedMesh` path for repeated element proxies
- Offline audit tooling:
  - CPU/memory benchmark report
  - 3D asset catalog + naming/profile analysis
- Canonical docs for performance and 3D optimization strategy.

**Out of scope:**
- no API contract changes
- no full viewer rewrite
- no advanced LOD streaming system
- no Blender pipeline refactor

## Sprint: Final Benchmarks + 3D Observability + Quality Gates (SAFE MODE)

**Feature:** Continuous 3D observability and final launch performance gates without backend contract changes.

**Files created:**
- `frontend/src/components/viewer/ViewerMetricsOverlay.tsx`
- `tools/final_benchmark_suite.py`
- `tools/check_performance_budgets.py`
- `tests/unit/test_viewer_metrics.py`
- `tests/unit/test_asset_quality_gate.py`
- `tests/unit/test_performance_budgets.py`

**Files updated:**
- `frontend/src/components/viewer/BIMViewer.tsx`
- `frontend/src/components/viewer/viewerMetrics.ts`
- `frontend/src/components/viewer/index.ts`
- `tools/analyze_3d_assets.py`
- `docs/AURION_MASTER_DEV_DOCUMENT.md`
- `docs/FEATURE_COMPLETENESS_REPORT.md`
- `docs/PRODUCT_SPRINTS.md`
- `docs/3D_OPTIMIZATION_POLICY.md`
- `docs/PERFORMANCE_AND_RESOURCE_REPORT.md`

**Deliverables:**
- Dev-only viewer metrics overlay and sampled telemetry (`frameTime`, `fps`, `drawCalls`, scene counts, quality level).
- Final benchmark suite for:
  - `project_crud`
  - `ifc_parse_small`
  - `ifc_parse_medium`
  - `viewer_init`
  - `scene_render_baseline`
- Asset analyzer with:
  - per-category budgets
  - naming enforcement (`*_proxy|*_full|*_hero`)
  - severity (`ok|warn|fail`)
- Consolidated budget gate report (`tools/check_performance_budgets.py`) ready for future CI wiring.

**Out of scope:**
- no full distributed telemetry platform
- no broad migration of all legacy asset filenames in this sprint
- no viewer architecture rewrite

## Sprint: Discipline Functionality Audit (SAFE MODE)

**Feature:** Deep audit of SaaS functionality at user-action level per discipline with backend/frontend traceability.

**Files created:**
- `docs/DISCIPLINE_FUNCTIONALITY_AUDIT.md`

**Files updated:**
- `docs/AURION_MASTER_DEV_DOCUMENT.md`
- `docs/FEATURE_COMPLETENESS_REPORT.md`
- `docs/PRODUCT_SPRINTS.md`

**Deliverables:**
- Discipline discovery across backend/frontend/docs:
  - Vesta, Mercurio, Saturno, Urban, Flora, Topos, Lares, Stadium, Apolo, AI/Simulation, Plugins, Projects/Federation.
- Consolidated functionality matrix by user action with status:
  - `OK`
  - `PARTIAL`
  - `INTERNAL`
  - `MISSING`
- Source traceability for each action:
  - backend module
  - endpoint
  - frontend interface (if any)
- Critical launch gap analysis for BIM SaaS:
  - parametric stairs
  - parametric roof UX completion
  - BIM basic library UX integration
  - procedural landscaping
  - advanced parametric editing UX
  - multi-user collaboration
  - AI workflow productization
- Launch-priority backlog split into P0/P1/P2.

**Out of scope:**
- no API contract changes
- no endpoint removal
- no mass refactor
- no external dependency additions
- no docker or external services
- no licensing/billing behavior changes

## Sprint: Core BIM + Infra Predial Productization (SAFE MODE)

**Feature:** Productize canonical backend capabilities into real user flows for Vesta, Vulcano, Netuno, Jupiter and Naiade.

**Files created:**
- `apps/netuno/engine_netuno_app.py`
- `apps/jupiter/engine_jupiter_app.py`
- `apps/naiade/engine_naiade_app.py`
- `frontend/src/components/index.ts`
- `frontend/src/modules/shared/scenePrimitives.ts`
- `frontend/src/modules/shared/DisciplineWorkspace.tsx`
- `frontend/src/modules/shared/configHelpers.ts`
- `frontend/src/modules/VulcanoModule.tsx`
- `frontend/src/modules/NetunoModule.tsx`
- `frontend/src/modules/JupiterModule.tsx`
- `frontend/src/modules/NaiadeModule.tsx`
- `tests/unit/test_vesta_stairs.py`
- `tests/unit/test_vulcano_structural.py`
- `tests/unit/test_netuno_hydraulic.py`
- `tests/unit/test_jupiter_electrical.py`
- `tests/unit/test_naiade_water_features.py`
- `aurion_data/bim_library/core_bim_infra_predial/README.md`
- `aurion_data/bim_library/core_bim_infra_predial/catalog.json`

**Files updated:**
- `apps/vesta/engine_vesta_app.py`
- `apps/vulcano/engine_vulcano_app.py`
- `frontend/src/modules/VestaModule.tsx`
- `frontend/src/modules/index.ts`
- `frontend/src/app/ModuleRouter.tsx`
- `frontend/src/components/layout/Sidebar.tsx`
- `frontend/src/modules/productHubConfig.ts`
- `frontend/src/types/index.ts`
- `frontend/src/components/viewer/BIMViewer.tsx`
- `docs/codex/GERADO/fastapi_endpoints.json`
- `docs/codex/GERADO/engines_endpoints.md`
- `docs/AURION_MASTER_DEV_DOCUMENT.md`
- `docs/FEATURE_COMPLETENESS_REPORT.md`
- `docs/PRODUCT_SPRINTS.md`
- `docs/DISCIPLINE_FUNCTIONALITY_AUDIT.md`

**Tests:**
- `python -m compileall apps tests tools -q`
- `python tools/pytest_sharded_gate.py --timeout 300 --include-unit --include-integration`

**Documentation:**
- update `docs/AURION_MASTER_DEV_DOCUMENT.md`
- update `docs/FEATURE_COMPLETENESS_REPORT.md`
- update `docs/PRODUCT_SPRINTS.md`
- update `docs/DISCIPLINE_FUNCTIONALITY_AUDIT.md`

**Deliverables:**
- Vesta user flow for walls, doors, windows, slabs, roofs and stairs using real endpoints.
- Vulcano user flow for columns, beams and foundations.
- Netuno user flow for pipes, reservoirs, pumps and hydraulic connections.
- Jupiter user flow for conduits, cables, panels, outlets, lights and basic SPDA.
- Naiade user flow for pools, spas and water features with safe hooks to Netuno/Jupiter/Saturno.
- Minimum BIM library catalog under `aurion_data/bim_library/core_bim_infra_predial` with naming policy `_proxy`, `_full`, `_hero`.

**Out of scope:**
- no server auto-start
- no docker
- no external services
- no broad licensing/billing redesign
- no engine parallelization outside canonical contracts

## Sprint: Mercurio + Saturno Productization (SAFE MODE)

**Feature:** Productize the canonical Mercurio and Saturno flows already present in `apps/**` into validated SaaS user journeys, keeping backend contracts intact.

**Files updated:**
- `apps/mercurio/engine_mercurio_app.py`
- `apps/saturno/engine_saturno_app.py`
- `tests/unit/test_saturno_budget_flow.py`
- `tests/integration/test_saturno_sinapi_ui_contract.py`
- `docs/AURION_MASTER_DEV_DOCUMENT.md`
- `docs/FEATURE_COMPLETENESS_REPORT.md`
- `docs/PRODUCT_SPRINTS.md`
- `docs/DISCIPLINE_FUNCTIONALITY_AUDIT.md`
- `docs/SAAS_FUNCTIONALITY_MATRIX.md`

**Tests:**
- `python -m compileall apps tests tools -q`
- `python tools/pytest_sharded_gate.py --timeout 300 --include-unit --include-integration`

**Deliverables:**
- Mercurio minimum user flow exposed and validated:
  - importar IFC
  - gerar/mostrar manifest
  - converter para GLB proxy
  - abrir no viewer via Vesta
  - criar revisao
  - acionar publish/load
  - solicitar export IFC
- Saturno minimum user flow exposed and validated:
  - carregar cena Vesta
  - gerar quantitativos/orcamento minimo
  - buscar itens SINAPI
  - abrir composicoes/custo
  - acionar publish/load
- Safe-mode runtime hardening for dynamic FastAPI/Pydantic loading in Mercurio/Saturno tests.
- Documentation refresh aligned to canonical endpoints and real frontend surfaces.

**Out of scope:**
- no endpoint removal
- no contract rewrite for Mercurio/Saturno
- no new dependencies
- no server auto-start
- no docker
- no fake federation workflow beyond existing backend support

## Sprint: Federation + Revisions + BIM Library Integration (SAFE MODE)

**Feature:** Productize the canonical federation, revision and BIM library capabilities already present in `apps/**`, without inventing parallel contracts.

**Files updated:**
- `apps/core/contracts.py`
- `apps/core/revisions.py`
- `apps/core/federation.py`
- `apps/orchestrator/orchestrator_app.py`
- `apps/mercurio/engine_mercurio_app.py`
- `apps/saturno/engine_saturno_app.py`
- `apps/vesta/engine_vesta_app.py`
- `frontend/src/types/index.ts`
- `frontend/src/modules/shared/scenePrimitives.ts`
- `frontend/src/modules/shared/federationScene.ts`
- `frontend/src/modules/shared/DisciplineWorkspace.tsx`
- `frontend/src/components/viewer/BIMViewer.tsx`
- `frontend/src/api/index.ts`
- `frontend/src/api/projects.ts`
- `frontend/src/api/vesta.ts`
- `frontend/src/modules/MercurioModule.tsx`
- `frontend/src/modules/SaturnoModule.tsx`
- `frontend/src/modules/VestaModule.tsx`
- `tests/unit/test_revision_system.py`
- `tests/integration/test_federation_flow.py`
- `tests/integration/test_bim_library_picker.py`
- `tests/integration/test_saturno_budget_history.py`
- `docs/DISCIPLINE_FUNCTIONALITY_AUDIT.md`
- `docs/SAAS_FUNCTIONALITY_MATRIX.md`
- `docs/AURION_MASTER_DEV_DOCUMENT.md`
- `docs/FEATURE_COMPLETENESS_REPORT.md`
- `docs/PRODUCT_SPRINTS.md`

**Tests:**
- `python -m compileall apps tests tools -q`
- `python tools/pytest_sharded_gate.py --timeout 300 --include-unit --include-integration`

**Deliverables:**
- unified federation surface:
  - load published models
  - merge discipline payloads
  - view federation
  - switch disciplines
- unified revision system:
  - `revision_id`
  - `project_id`
  - `discipline`
  - `timestamp`
  - `delta_payload`
- Saturno budget versioning:
  - `budget_snapshot`
  - `quantities`
  - `sinapi_refs`
  - `total_cost`
- BIM library integration:
  - picker in `VestaModule`
  - placements persisted through Vesta endpoints
  - GLB assets rendered in `BIMViewer`
- Mercurio GLB hardening:
  - enriched proxy output
  - IFC metadata sidecar
  - static artifact serving

**Out of scope:**
- no endpoint removal
- no contract rewrite
- no heavy external conversion pipeline
- no new dependencies
- no server auto-start
- no docker
- no fake multiuser collaboration flow

## Sprint: Topos + Urban + Flora Productization (SAFE MODE)

**Feature:** Productize the canonical Topos, Urban and Flora capabilities already present in `apps/**` into real SaaS user flows, without inventing parallel contracts.

**Files created:**
- `frontend/src/api/urban.ts`
- `frontend/src/modules/shared/environmentScene.ts`
- `frontend/src/modules/ToposModule.tsx`
- `frontend/src/modules/UrbanModule.tsx`
- `frontend/src/modules/FloraModule.tsx`
- `tests/unit/test_topos_terrain.py`
- `tests/unit/test_urban_frontend_contract.py`
- `tests/unit/test_flora_landscape.py`
- `tests/integration/test_topos_urban_flora_flow.py`

**Files updated:**
- `apps/urban/city_model.py`
- `apps/topos/engine_topos_app.py`
- `apps/flora/engine_flora_app.py`
- `apps/orchestrator/orchestrator_app.py`
- `apps/backend_orchestrator/app.py`
- `frontend/src/modules/shared/DisciplineWorkspace.tsx`
- `frontend/src/components/viewer/BIMViewer.tsx`
- `frontend/src/types/index.ts`
- `frontend/src/modules/index.ts`
- `frontend/src/app/ModuleRouter.tsx`
- `frontend/src/modules/productHubConfig.ts`
- `frontend/src/components/layout/Sidebar.tsx`
- `frontend/src/api/index.ts`
- `docs/AURION_MASTER_DEV_DOCUMENT.md`
- `docs/FEATURE_COMPLETENESS_REPORT.md`
- `docs/PRODUCT_SPRINTS.md`
- `docs/DISCIPLINE_FUNCTIONALITY_AUDIT.md`
- `docs/SAAS_FUNCTIONALITY_MATRIX.md`

**Tests:**
- `python -m compileall apps tests tools -q`
- `python tools/pytest_sharded_gate.py --timeout 300 --include-unit --include-integration`

**Deliverables:**
- Topos user flow:
  - criar/editar terreno
  - criar escavacao
  - visualizar proxies topograficos no viewer
- Urban user flow:
  - gerar city model
  - calcular metricas urbanas
  - calcular energia distrital
  - visualizar resumo ligado ao `project_id`
- Flora user flow:
  - cadastrar/editar vegetacao
  - cadastrar irrigacao
  - cadastrar terreno paisagistico
  - visualizar paisagismo no viewer
- Shared viewer integration for:
  - terreno
  - elementos urbanos
  - vegetacao e paisagismo
- Shared workspace hardening for canonical payloads without fixed `items` shape and without delete-only assumptions.

**Out of scope:**
- no DEM/contour ingestion contract
- no walkability or multi-scenario UI
- no procedural landscaping pipeline
- no new dependencies
- no server auto-start
- no docker
- no fake federation or fake terrain/urban contracts

## Sprint: Lares + Apolo + Stadium Productization (SAFE MODE)

**Feature:** Productize the canonical Lares, Apolo and Stadium capabilities already present in `apps/**` into real SaaS user flows, without inventing parallel contracts.

**Files created:**
- `frontend/src/api/apolo.ts`
- `frontend/src/modules/LaresModule.tsx`
- `frontend/src/modules/ApoloModule.tsx`
- `frontend/src/modules/StadiumModule.tsx`
- `tests/unit/test_lares_interior.py`
- `tests/unit/test_apolo_solar.py`
- `tests/unit/test_stadium_sports.py`
- `tests/integration/test_lares_apolo_stadium_flow.py`

**Files updated:**
- `apps/lares/engine_lares_app.py`
- `apps/apolo/engine_apolo_app.py`
- `apps/stadium/engine_stadium_app.py`
- `frontend/src/types/index.ts`
- `frontend/src/api/index.ts`
- `frontend/src/modules/index.ts`
- `frontend/src/app/ModuleRouter.tsx`
- `frontend/src/components/layout/Sidebar.tsx`
- `frontend/src/modules/productHubConfig.ts`
- `frontend/src/components/viewer/BIMViewer.tsx`
- `frontend/src/modules/shared/environmentScene.ts`
- `docs/AURION_MASTER_DEV_DOCUMENT.md`
- `docs/FEATURE_COMPLETENESS_REPORT.md`
- `docs/PRODUCT_SPRINTS.md`
- `docs/DISCIPLINE_FUNCTIONALITY_AUDIT.md`
- `docs/SAAS_FUNCTIONALITY_MATRIX.md`

**Tests:**
- `python -m compileall apps tests tools -q`
- `python tools/pytest_sharded_gate.py --timeout 300 --include-unit --include-integration`

**Deliverables:**
- Lares user flow:
  - inserir moveis
  - registrar layouts/analises ergonomicas
  - visualizar interiores no viewer
  - gerar resumo de interiores
- Apolo user flow:
  - criar sistema solar
  - inserir paineis
  - inserir inversores
  - executar simulacao solar
  - visualizar resultados
- Stadium user flow:
  - inserir quadra
  - inserir equipamentos
  - inserir iluminacao esportiva
  - visualizar layout no viewer
- Viewer integration for:
  - moveis
  - paineis solares
  - quadras
  - equipamentos
- Safe-mode backend hardening for dynamic FastAPI/Pydantic loading in Lares, Apolo and Stadium tests.

**Out of scope:**
- no endpoint removal
- no contract rewrite
- no new dependencies
- no server auto-start
- no docker
- no fake procedural interiors/solar/sports flows

## Sprint: AI Workflow Productization (SAFE MODE)

**Feature:** Productize the canonical Athena and Minerva AI workflow already present in `apps/**` into a real SaaS user journey, without inventing parallel contracts.

**Files created:**
- `frontend/src/api/ai.ts`
- `frontend/src/modules/AIModule.tsx`
- `tests/unit/test_ai_workflow.py`
- `tests/integration/test_ai_project_flow.py`

**Files updated:**
- `apps/athena/engine_athena_app.py`
- `apps/minerva/engine_minerva_app.py`
- `frontend/src/api/index.ts`
- `frontend/src/modules/index.ts`
- `frontend/src/app/ModuleRouter.tsx`
- `frontend/src/components/layout/Sidebar.tsx`
- `frontend/src/modules/productHubConfig.ts`
- `frontend/src/components/viewer/BIMViewer.tsx`
- `frontend/src/modules/shared/environmentScene.ts`
- `docs/AURION_MASTER_DEV_DOCUMENT.md`
- `docs/FEATURE_COMPLETENESS_REPORT.md`
- `docs/PRODUCT_SPRINTS.md`
- `docs/DISCIPLINE_FUNCTIONALITY_AUDIT.md`
- `docs/SAAS_FUNCTIONALITY_MATRIX.md`

**Tests:**
- `python -m compileall apps tests tools -q`
- `python tools/pytest_sharded_gate.py --timeout 300 --include-unit --include-integration`

**Deliverables:**
- AI workflow user flow:
  - criar projeto
  - upload IFC
  - abrir modelo no Vesta
  - executar Athena
  - executar Minerva
  - visualizar issues/sugestoes/highlights
  - aplicar correcao segura via `POST /vesta/walls/update`
- Viewer integration for:
  - AI issues
  - AI suggestions
  - AI applied markers
- Safe-mode hardening for Athena/Minerva dynamic loading and deterministic review payload generation.

**Out of scope:**
- no endpoint removal
- no contract rewrite
- no external AI providers or services
- no multi-element autonomous corrections
- no new dependencies
- no server auto-start
- no docker

## Sprint: Collaboration Productization (SAFE MODE)

**Feature:** Productize minimum collaboration for presence, session state and element locks using canonical project-scoped contracts, without building a full realtime editor.

**Files created:**
- `apps/core/collaboration_state.py`
- `apps/core/collaboration_contracts.py`
- `frontend/src/api/collaboration.ts`
- `tests/unit/test_collaboration_locks.py`
- `tests/integration/test_collaboration_flow.py`

**Files updated:**
- `apps/orchestrator/orchestrator_app.py`
- `apps/orchestrator_app.py`
- `apps/backend_orchestrator/app.py`
- `frontend/src/api/index.ts`
- `frontend/src/modules/shared/DisciplineWorkspace.tsx`
- `frontend/src/components/viewer/BIMViewer.tsx`
- `frontend/src/modules/VestaModule.tsx`
- `docs/AURION_MASTER_DEV_DOCUMENT.md`
- `docs/FEATURE_COMPLETENESS_REPORT.md`
- `docs/PRODUCT_SPRINTS.md`
- `docs/DISCIPLINE_FUNCTIONALITY_AUDIT.md`
- `docs/SAAS_FUNCTIONALITY_MATRIX.md`

**Tests:**
- `python -m compileall apps tests tools -q`
- `python tools/pytest_sharded_gate.py --timeout 300 --include-unit --include-integration`

**Deliverables:**
- Collaboration user flow:
  - registrar presenca por projeto/modulo
  - mostrar usuarios ativos
  - mostrar ultimo editor e timestamp
  - adquirir/liberar lock de parede e elemento BIM
  - avisar quando outro usuario estiver editando
- Shared viewer/workspace integration for:
  - active users
  - lock ownership
  - editing warning
  - last editor state
- Safe-mode persistence for project-scoped collaboration state without external services.

**Out of scope:**
- no websocket/realtime editor completo
- no comentarios inline
- no aprovacoes/workflows colaborativos
- no new dependencies
- no server auto-start
- no docker

## Sprint: BIM Library Real Assets (SAFE MODE)

**Feature:** Replace placeholder BIM library binaries with deterministic Blender-generated GLBs while preserving the existing Vesta catalog contract, naming policy and viewer integration.

**Files created:**
- `aurion_data/bim_library/catalog.json`
- `tools/blender/generate_bim_library_asset.py`
- `tools/blender/generate_bim_library_assets.py`
- `tests/unit/test_bim_library_assets.py`
- new generated GLBs under:
  - `aurion_data/bim_library/core_bim_infra_predial/vesta/furniture/*`
  - `aurion_data/bim_library/core_bim_infra_predial/vesta/sanitary/*`

**Files updated:**
- `aurion_data/bim_library/core_bim_infra_predial/catalog.json`
- generated GLBs refreshed under:
  - `aurion_data/bim_library/core_bim_infra_predial/vesta/doors/*`
  - `aurion_data/bim_library/core_bim_infra_predial/vesta/windows/*`
  - `aurion_data/bim_library/core_bim_infra_predial/vesta/stairs/*`
  - `aurion_data/bim_library/core_bim_infra_predial/vulcano/beams/*`
  - `aurion_data/bim_library/core_bim_infra_predial/vulcano/columns/*`
  - `aurion_data/bim_library/core_bim_infra_predial/netuno/pumps/*`
  - `aurion_data/bim_library/core_bim_infra_predial/jupiter/lights/*`
  - `aurion_data/bim_library/core_bim_infra_predial/jupiter/outlets/*`
  - `aurion_data/bim_library/core_bim_infra_predial/naiade/pools/*`
- `docs/AURION_MASTER_DEV_DOCUMENT.md`
- `docs/FEATURE_COMPLETENESS_REPORT.md`
- `docs/PRODUCT_SPRINTS.md`

**Tests:**
- `pytest tests/unit/test_bim_library_assets.py tests/integration/test_bim_library_picker.py -q`
- `python -m compileall apps tests tools -q`
- `python tools/pytest_sharded_gate.py --timeout 300 --include-unit --include-integration`

**Deliverables:**
- Blender headless pipeline for deterministic library generation.
- Real `_proxy`, `_full` and `_hero` GLBs with distinct complexity levels.
- Runtime catalog preserved at `aurion_data/bim_library/core_bim_infra_predial/catalog.json`.
- New furniture and sanitary families added without changing viewer code or backend contracts.
- Compatibility validation through the existing Vesta library picker/integration flow.

**Out of scope:**
- no backend contract changes
- no viewer changes
- no external asset services
- no manufacturer-specific licensed catalogs
- no server auto-start
- no docker

## Sprint: Collaborative Review Productization (SAFE MODE)

**Feature:** Productize project-scoped collaborative review using canonical project/revision contracts, without building full realtime editing or parallel review services.

**Files created:**
- `apps/core/review_state.py`
- `apps/core/review_contracts.py`
- `frontend/src/api/reviews.ts`
- `tests/unit/test_review_comments.py`
- `tests/unit/test_review_approvals.py`
- `tests/integration/test_collaborative_review_flow.py`

**Files updated:**
- `apps/orchestrator/orchestrator_app.py`
- `apps/orchestrator_app.py`
- `apps/backend_orchestrator/app.py`
- `frontend/src/api/index.ts`
- `frontend/src/modules/shared/DisciplineWorkspace.tsx`
- `frontend/src/components/viewer/BIMViewer.tsx`
- `docs/AURION_MASTER_DEV_DOCUMENT.md`
- `docs/FEATURE_COMPLETENESS_REPORT.md`
- `docs/PRODUCT_SPRINTS.md`
- `docs/DISCIPLINE_FUNCTIONALITY_AUDIT.md`
- `docs/SAAS_FUNCTIONALITY_MATRIX.md`

**Tests:**
- `pytest tests/unit/test_review_comments.py tests/unit/test_review_approvals.py tests/integration/test_collaborative_review_flow.py -q`
- `python -m compileall apps tests tools -q`
- `python tools/pytest_sharded_gate.py --timeout 300 --include-unit --include-integration`

**Deliverables:**
- Review user flow:
  - listar reviews por projeto/revisao/disciplina
  - comentar com `revision_id`, `discipline` e `element_id`
  - atribuir revisao
  - aprovar
  - pedir mudancas
  - resolver comentario
- Shared workspace/viewer integration for:
  - cards de review por disciplina
  - status pendente/aprovado/com mudancas
  - highlights seguros no viewer quando `element_id` existe na revisao
  - resumo de comentarios abertos/resolvidos
- Safe-mode persistence for project-scoped review state without new database services.

**Out of scope:**
- no websocket/realtime editor completo
- no nova infraestrutura de banco
- no comentarios threaded/mentions
- no new dependencies
- no server auto-start
- no docker

## Sprint: Clash Detection + Coordination Engine (SAFE MODE)

**Feature:** Productize revision-aware coordination on top of the Sprint 39 discipline snapshots, without introducing a full geometry solver or refactoring the existing engines.

**Files created:**
- `apps/core/coordination_contracts.py`
- `frontend/src/api/coordination.ts`
- `tests/unit/test_clash_detection.py`
- `tests/unit/test_clash_classification.py`
- `tests/integration/test_coordination_engine_flow.py`

**Files updated:**
- `apps/core/clash_detection.py`
- `apps/orchestrator/orchestrator_app.py`
- `apps/orchestrator_app.py`
- `apps/backend_orchestrator/app.py`
- `frontend/src/api/index.ts`
- `frontend/src/modules/shared/DisciplineWorkspace.tsx`
- `frontend/src/components/viewer/BIMViewer.tsx`
- `frontend/src/modules/ElectricalModule.tsx`
- `frontend/src/modules/HydraulicModule.tsx`
- `frontend/src/modules/StructuralModule.tsx`
- `frontend/src/modules/InteriorModule.tsx`
- `docs/AURION_MASTER_DEV_DOCUMENT.md`
- `docs/FEATURE_COMPLETENESS_REPORT.md`
- `docs/PRODUCT_SPRINTS.md`
- `docs/DISCIPLINE_FUNCTIONALITY_AUDIT.md`
- `docs/SAAS_FUNCTIONALITY_MATRIX.md`

**Tests:**
- `pytest tests/unit/test_clash_detection.py tests/unit/test_clash_classification.py tests/integration/test_coordination_engine_flow.py -q`
- `python -m compileall apps tests tools -q`
- `python tools/pytest_sharded_gate.py --timeout 300 --include-unit --include-integration`
- `frontend/node_modules/.bin/tsc --noEmit`

**Deliverables:**
- canonical SAFE MODE clash detection for:
  - `electrical x structural`
  - `hydraulic x structural`
  - `hydraulic x electrical`
  - `interior x structural`
- clash model with:
  - `clash_id`
  - `severity`
  - `status`
  - `source/target` discipline + element binding
  - revision-aware persistence
- shared workspace/viewer integration for:
  - `Coordination / Clashes` panel
  - filters by discipline, severity and status
  - viewer focus on source + target
  - `Open in Review`
  - `Resolve`
  - `Ignore`

**Out of scope:**
- no full geometry boolean solver
- no automatic background rerun
- no websocket/realtime coordination feed
- no refactor of existing discipline engines

## Sprint: Aurion BIM v1.0 Release Candidate Preparation (SAFE MODE)

**Feature:** Prepare the existing productized suite for a v1.0 release candidate with no new modules and no backend contract expansion.

**Files created:**
- `examples/README.md`
- `examples/house_project/**`
- `examples/small_building/**`
- `examples/urban_block/**`
- `tests/unit/test_release_candidate_assets.py`

**Files updated:**
- `scripts/start_backend.py`
- `scripts/start_frontend.sh`
- `scripts/run_aurion_local.sh`
- `docs/INSTALL.md`
- `docs/GETTING_STARTED.md`
- `docs/FIRST_PROJECT.md`
- `docs/AURION_MASTER_DEV_DOCUMENT.md`
- `docs/FEATURE_COMPLETENESS_REPORT.md`
- `docs/PRODUCT_SPRINTS.md`
- `RELEASE_NOTES_v1.md`
- `LAUNCH_CHECKLIST.md`

**Validation target:**
- verify TypeScript compiler availability
- run `npx tsc --noEmit`
- run `npm run build`
- regenerate canonical endpoint artifacts
- rerun compile and sharded test gate

**Deliverables:**
- verified frontend build path for the existing React/Vite app
- startup scripts with minimal dependency checks
- copyable release candidate example projects for:
  - house
  - small building
  - urban block
- installation, getting-started and first-project documentation aligned to the current repo
- release notes, version file and launch checklist aligned to v1.0.0 RC

**Out of scope:**
- no new discipline modules
- no backend contract changes
- no new dependencies beyond the existing frontend workspace install
- no automatic server startup during validation
- no docker workflow

## Sprint: Asaas Billing Productization (SAFE MODE)

**Feature:** Productize Brazil-first recurring billing with Asaas while preserving `/licensing/status` as the canonical licensing state consumed by the Product Hub.

**Files created:**
- `apps/licensing/billing_model.py`
- `tests/unit/test_asaas_billing.py`
- `tests/integration/test_asaas_subscription_flow.py`
- `tests/integration/test_billing_licensing_link.py`

**Files updated:**
- `apps/licensing/license_model.py`
- `apps/licensing/licensing_service.py`
- `apps/licensing/asaas_client.py`
- `apps/licensing/billing_service.py`
- `apps/licensing/billing_store.py`
- `apps/licensing/licensing_contracts.py`
- `frontend/src/api/licensing.ts`
- `frontend/src/state/licensingState.ts`
- `frontend/src/modules/ProductHubModule.tsx`
- `frontend/src/modules/productHubConfig.ts`
- `frontend/src/modules/ProductHubModule.test.tsx`
- `docs/AURION_MASTER_DEV_DOCUMENT.md`
- `docs/FEATURE_COMPLETENESS_REPORT.md`
- `docs/PRODUCT_SPRINTS.md`
- `docs/SAAS_FUNCTIONALITY_MATRIX.md`

**Endpoints/product surface:**
- billing lifecycle now covers:
  - `POST /billing/checkout/session`
  - `POST /billing/subscriptions/create`
  - `POST /billing/subscriptions/cancel`
  - `GET /billing/subscriptions/current`
  - `POST /billing/webhooks/asaas`
- billing model now carries:
  - `plan_id`
  - `billing_cycle`
  - `amount`
  - `currency`
  - `status`
  - `external_subscription_id`
  - `external_customer_id`
  - `trial_active`
  - `next_due_date`
- Product Hub now exposes:
  - cycle selector for `monthly`, `quarterly`, `yearly`
  - commercial status shell for `trial`, `active_subscription`, `overdue`, `canceled`
  - cancel action
  - plan switch via checkout flow on the selected cycle

**Validation:**
- `pytest tests/unit/test_asaas_billing.py tests/integration/test_asaas_subscription_flow.py tests/integration/test_billing_licensing_link.py -q`
- `python -m compileall apps tests tools -q`
- `python tools/pytest_sharded_gate.py --timeout 300 --include-unit --include-integration`
- `frontend/node_modules/.bin/tsc --noEmit`

**Out of scope / remaining gaps:**
- no card-tokenized checkout capture inside Aurion; payment still follows the Asaas hosted flow
- no dunning/retry orchestration beyond webhook-driven status transitions
- no fiscal/document workflow for NFS-e or PJ-specific invoicing automation
- `apps/billing/` legacy helpers remain partial and are not the canonical commercial path

## Sprint: Product Polish - Viewer UX + Catalog + Engine Intelligence (SAFE MODE)

**Feature:** elevate the revision-aware discipline shells from functional engine surfaces into a more sellable product layer with direct editing, catalog placement and visible engine intelligence.

**Files created:**
- `apps/catalog/__init__.py`
- `apps/catalog/catalog_store.py`
- `apps/catalog/catalog_service.py`
- `apps/catalog/catalog_contracts.py`
- `apps/core/analysis_service.py`
- `apps/core/analysis_contracts.py`
- `apps/core/element_service.py`
- `apps/core/element_contracts.py`
- `frontend/src/api/catalog.ts`
- `frontend/src/modules/catalog/CatalogPanel.tsx`
- `frontend/src/modules/viewer/ElementInspectorPanel.tsx`
- `tests/unit/test_catalog.py`
- `tests/unit/test_element_update.py`
- `tests/unit/test_engine_analysis.py`
- `tests/integration/test_catalog_to_viewer_flow.py`

**Files updated:**
- `apps/backend_orchestrator/app.py`
- `apps/orchestrator_app.py`
- `apps/orchestrator/orchestrator_app.py`
- `frontend/src/api/disciplineEngines.ts`
- `frontend/src/api/index.ts`
- `frontend/src/components/viewer/BIMViewer.tsx`
- `frontend/src/modules/shared/DisciplineWorkspace.tsx`
- `frontend/src/modules/shared/scenePrimitives.ts`
- `frontend/src/modules/shared/environmentScene.ts`
- `frontend/src/modules/HydraulicModule.tsx`
- `frontend/src/modules/StructuralModule.tsx`
- `frontend/src/modules/InteriorModule.tsx`
- `docs/AURION_MASTER_DEV_DOCUMENT.md`
- `docs/FEATURE_COMPLETENESS_REPORT.md`
- `docs/PRODUCT_SPRINTS.md`
- `docs/SAAS_FUNCTIONALITY_MATRIX.md`

**Endpoints/product surface:**
- `GET /catalog/items`
- `GET /catalog/items/{item_id}`
- `POST /projects/{project_id}/revisions/{revision_id}/elements/update`
- `GET /projects/{project_id}/revisions/{revision_id}/analysis/electrical`
- `GET /projects/{project_id}/revisions/{revision_id}/analysis/hydraulic`
- `GET /projects/{project_id}/revisions/{revision_id}/analysis/structural`
- Product surface now includes:
  - viewer picking and direct editing
  - element inspector panel
  - drag-and-drop catalog placement
  - analysis panel with warnings and highlights
  - automatic viewer coloring for `normal`, `warning`, `error`

**Validation:**
- `pytest tests/unit/test_catalog.py tests/unit/test_element_update.py tests/unit/test_engine_analysis.py tests/integration/test_catalog_to_viewer_flow.py -q`
- `python -m compileall apps tests tools -q`
- `python tools/pytest_sharded_gate.py --timeout 300 --include-unit --include-integration`
- `npm.cmd exec tsc -- --noEmit`

**Out of scope / remaining gaps:**
- no exact world-space placement or advanced snapping solver
- no release-grade catalog CMS/backoffice
- no deep structural/electrical/hydraulic solvers beyond SAFE MODE heuristics

## Sprint: Unified Catalog + Blender Pipeline Foundation (SAFE MODE)

**Feature:** replace the Sprint 43 code-backed catalog shell with a unified, versionable catalog registry that can absorb real BIM library assets and future Blender/IFC sources without breaking the current viewer/workspace flow.

**Files created:**
- `apps/catalog/catalog_models.py`
- `apps/catalog/catalog_registry.py`
- `tools/blender/catalog_asset_job.py`
- `tools/blender/catalog_batch_generate.py`
- `aurion_data/bim_library/unified_catalog_registry.json`
- `tests/unit/test_catalog_registry.py`
- `tests/unit/test_blender_pipeline_foundation.py`
- `tests/integration/test_catalog_asset_registration.py`
- `tests/integration/test_catalog_drop_persistence.py`

**Files updated:**
- `apps/catalog/__init__.py`
- `apps/catalog/catalog_store.py`
- `apps/catalog/catalog_service.py`
- `apps/catalog/catalog_contracts.py`
- `apps/engines/common.py`
- `apps/engines/electrical/service.py`
- `apps/engines/hydraulic/service.py`
- `apps/engines/interior/service.py`
- `apps/engines/structural/service.py`
- `frontend/src/api/catalog.ts`
- `frontend/src/modules/catalog/CatalogPanel.tsx`
- `frontend/src/modules/shared/DisciplineWorkspace.tsx`
- `frontend/src/modules/shared/scenePrimitives.ts`
- `frontend/src/modules/shared/environmentScene.ts`
- `frontend/src/modules/ElectricalModule.tsx`
- `frontend/src/modules/HydraulicModule.tsx`
- `frontend/src/modules/StructuralModule.tsx`

**Catalog architecture delivered:**
- Unified runtime contract still exposed through:
  - `GET /catalog/items`
  - `GET /catalog/items/{item_id}`
- Each item now supports:
  - `item_id`
  - `name`
  - `category`
  - `discipline`
  - `family_type`
  - `version`
  - `default_parameters`
  - `asset_representations`
  - `preview_asset`
  - `tags`
  - `source_type`
  - `source_ref`
  - `placeholder`
  - `generation_metadata`
- Supported source types:
  - `native`
  - `blender_generated`
  - `ifc_imported`
  - `external_reference`
- Runtime now merges:
  - SAFE MODE legacy catalog items
  - real BIM library manifests under `aurion_data/bim_library/**`
  - overlay registrations in `aurion_data/bim_library/unified_catalog_registry.json`

**Blender pipeline foundation:**
- `tools/blender/catalog_asset_job.py` can:
  - consume an asset spec
  - generate or safely stub `proxy/full/hero` outputs
  - write per-item metadata JSON
  - register the item into the unified catalog
- `tools/blender/catalog_batch_generate.py` runs the same flow for batches.
- Blender remains optional in SAFE MODE:
  - when unavailable, the pipeline falls back to template copies or stub artifacts instead of failing silently

**Viewer/workspace impact:**
- CatalogPanel now exposes:
  - search
  - discipline/category/source filters
  - real vs placeholder status
  - version/source visibility
  - quick presets
  - selected-item parameter preview
- Catalog placement now persists `catalog` metadata inside discipline snapshots so the viewer can resolve registered assets when available and safely fall back to proxies otherwise.
- Existing drag-and-drop, snapping, review and coordination flows stay revision-aware and compatible.

**Validation:**
- `pytest tests/unit/test_catalog_registry.py tests/unit/test_blender_pipeline_foundation.py tests/integration/test_catalog_asset_registration.py tests/integration/test_catalog_drop_persistence.py -q`
- `python -m compileall apps tests tools -q`
- `python tools/pytest_sharded_gate.py --timeout 300 --include-unit --include-integration`
- `npm.cmd exec tsc -- --noEmit` (run from `frontend/`)

**Out of scope / remaining gaps:**
- no marketplace/backoffice authoring flow yet
- no IFC import materialization into the unified catalog beyond structural/source-type readiness
- no exact asset serving pipeline for every preview path; viewer still relies on SAFE MODE fallback when a GLB cannot be loaded
- no intelligent manufacturer-grade families or parametric family editor yet

## Sprint: IFC Ingestion + Engine Rules Expansion (SAFE MODE)

**Feature:** give Aurion a real IFC ingestion foundation and deepen the visible engineering layer without refactoring the existing revision-aware engines.

**Files created:**
- `apps/ifc/__init__.py`
- `apps/ifc/models.py`
- `apps/ifc/service.py`
- `apps/ifc/contracts.py`
- `apps/engines/rules/__init__.py`
- `apps/engines/rules/common.py`
- `apps/engines/rules/electrical.py`
- `apps/engines/rules/hydraulic.py`
- `apps/engines/rules/structural.py`
- `tests/unit/test_ifc_import.py`
- `tests/unit/test_engine_rules_expanded.py`
- `tests/integration/test_ifc_to_snapshot.py`

**Files updated:**
- `apps/catalog/catalog_models.py`
- `apps/core/analysis_service.py`
- `apps/engines/common.py`
- `apps/engines/electrical/service.py`
- `apps/engines/hydraulic/service.py`
- `apps/engines/structural/service.py`
- `apps/engines/interior/service.py`
- `apps/orchestrator/orchestrator_app.py`
- `apps/orchestrator_app.py`
- `apps/backend_orchestrator/app.py`
- `frontend/src/api/disciplineEngines.ts`
- `frontend/src/components/viewer/BIMViewer.tsx`
- `frontend/src/modules/shared/DisciplineWorkspace.tsx`
- `frontend/src/modules/viewer/ElementInspectorPanel.tsx`

**IFC/product surface delivered:**
- `POST /projects/{project_id}/revisions/{revision_id}/ifc/import`
- SAFE MODE IFC ingestion persists:
  - source IFC artifact
  - import manifest
  - imported element counts
  - touched snapshot ids
- Supported IFC classes in this foundation:
  - walls
  - doors
  - windows
  - slabs
  - beams
  - columns
  - light fixtures
  - outlets
  - sanitary terminals
  - pipe segments

**Rules/analysis impact:**
- Added grouped issues and severity counts to the analysis layer.
- Viewer/workspace now expose:
  - stronger severity coloring
  - grouped issue cards
  - richer element highlight metadata

**Validation:**
- `pytest tests/unit/test_ifc_import.py tests/unit/test_engine_rules_expanded.py tests/integration/test_ifc_to_snapshot.py -q`
- `python -m compileall apps tests tools -q`
- `python tools/pytest_sharded_gate.py --timeout 300 --include-unit --include-integration`
- `npm.cmd exec tsc -- --noEmit`

**Out of scope / remaining gaps:**
- no full semantic IFC round-trip authoring yet
- no heavy geometry solver or authoritative IFC geometry reconstruction
- no dedicated import UX/product flow on the frontend in this sprint

## Sprint: Knowledge-driven product expansion (SAFE MODE)

**Feature:** convert real software knowledge from Revit, AltoQi, Promob and Edificius references into SAFE MODE rules, presets, materials and workflow UX.

**Files created:**
- `apps/knowledge/__init__.py`
- `apps/knowledge/pdf_parser.py`
- `apps/knowledge/service.py`
- `apps/knowledge/contracts.py`
- `apps/knowledge/knowledge_rules/default.json`
- `apps/knowledge/knowledge_workflows/default.json`
- `apps/knowledge/knowledge_presets/default.json`
- `apps/ai/materials/__init__.py`
- `apps/ai/materials/service.py`
- `apps/ai/materials/contracts.py`
- `tests/unit/test_knowledge_rules.py`
- `tests/unit/test_parametric_behavior.py`
- `tests/unit/test_catalog_presets_real.py`
- `tests/integration/test_workflow_model_to_analysis.py`

**Files updated:**
- `apps/catalog/catalog_registry.py`
- `apps/catalog/catalog_models.py`
- `apps/core/element_service.py`
- `apps/engines/common.py`
- `apps/engines/interior/service.py`
- `apps/engines/rules/common.py`
- `apps/engines/rules/electrical.py`
- `apps/engines/rules/hydraulic.py`
- `apps/engines/rules/structural.py`
- `apps/orchestrator/orchestrator_app.py`
- `apps/orchestrator_app.py`
- `apps/backend_orchestrator/app.py`
- `frontend/src/api/disciplineEngines.ts`
- `frontend/src/components/viewer/BIMViewer.tsx`
- `frontend/src/modules/shared/DisciplineWorkspace.tsx`
- `frontend/src/modules/catalog/CatalogPanel.tsx`
- `frontend/src/modules/viewer/ElementInspectorPanel.tsx`

**Product surface delivered:**
- `GET /knowledge/summary`
- `GET /knowledge/presets`
- `GET /ai/materials/library`
- knowledge-driven catalog presets/templates for:
  - architecture
  - interiors
  - electrical
  - hydraulic
- richer SAFE MODE parametric behavior:
  - wall-hosted openings
  - multilayer walls
  - roof slope metadata
- workspace continuity upgrades:
  - model -> analyze -> review -> correct strip
  - contextual preset suggestions
  - grouped issue actions and knowledge references

**Validation:**
- `pytest tests/unit/test_knowledge_rules.py tests/unit/test_parametric_behavior.py tests/unit/test_catalog_presets_real.py tests/integration/test_workflow_model_to_analysis.py -q`
- `python -m compileall apps tests tools -q`

**Out of scope / remaining gaps:**
- no full transcript/crawl pipeline for the playlist source
- no full authoring-grade parametric family editor
- no semantic solver-heavy behavior beyond SAFE MODE templates and host logic

## Sprint 44.1 - Exact endpoints + execution tasklist alignment

**Scope applied (SAFE MODE):**
- no new modules
- no broad refactor
- no endpoint breakage
- no billing/licensing redesign

**Delivered:**
- validated the canonical endpoint surface directly against `apps/**`
- added compatibility aliases for:
  - `POST /projects/{project_id}/collaboration/lock`
  - `DELETE /projects/{project_id}/collaboration/lock`
- switched the frontend collaboration client to use the singular canonical lock endpoint
- reduced the primary navigation surface to canonical modules only
- updated Product Hub to show canonical modules, direct go-to-market CTAs and quick demos from real workspace examples

**Validation executed:**
- `python -m compileall apps tests tools -q`
- focused pytest slice for collaboration, hub and canonical navigation
- `python tools/pytest_sharded_gate.py --timeout 300 --include-unit --include-integration`
- `npm.cmd exec tsc -- --noEmit`

**Observed limitation:**
- `python -m pytest -q` timed out after ~30 minutes at ~41% completion in the current environment
## Sprint 44.3

- Viewer GEO: toggles para OSM, satelite, terreno, arvores e agua.
- Topos -> Flora/Naiade: conversoes contextuais ativadas.
- Massing -> Building: Vesta conectado ao endpoint de geracao de edificio.
- Documentation MVP: Vesta conectado a geracao de planta, corte, fachada, prancha e PDF/JSON.
- Go-to-market demo: Product Hub ganhou CTA dedicada para demonstracao.
