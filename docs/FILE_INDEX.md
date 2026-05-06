# Aurion BIM — File Index

---

## Top-Level Files
- README.md — Overview and quick start
- requirements.txt — Python dependencies
- aurion_generate_all.py — Generate all pipelines
- aurion_pipeline.py — Main pipeline
- aurion_pipeline_full.py — Full pipeline
- aurion_vesta_full.py — Vesta engine pipeline
- aurion_vesta_revitlike.py — Revit-like pipeline
- batch_create_engines.py — Batch engine creation
- create_all_engines.py — Create all engines
- finish_engines.py — Finalize engines
- validate_engines.py — Engine validation
- smoke_test_parametric.py — Parametric smoke test
- test_engine_endpoints.py — Engine endpoint tests

---

## Key Directories
- apps/ — All core modules (ai, simulation, urban, plugins, project, editor, kernel, auth, billing, metrics, admin, api)
- tests/ — Unit and integration tests for each module
- tools/ — Smoke tests, pipelines, utility scripts
- sdk/ — aurion_sdk.py (Python SDK)
- deploy/docker/ — Dockerfile, docker-compose.yml (deployment)
- docs/ — Documentation (master system, architecture, guides, roadmap, file index)

---

## Documentation Files
- docs/AURION_MASTER_SYSTEM.md — Master system documentation
- docs/ARCHITECTURE_DIAGRAMS.md — Architecture diagrams
- docs/DEPENDENCY_GRAPH.md — Dependency graph
- docs/DEVELOPMENT_GUIDE.md — Development guide
- docs/TESTING_STRATEGY.md — Testing strategy
- docs/DEPLOYMENT_GUIDE.md — Deployment guide
- docs/AURION_ROADMAP.md — Roadmap
- docs/AI_DEVELOPMENT_GUIDE.md — AI continuation guide
- docs/FILE_INDEX.md — File index
- docs/START_HERE.md — Quick start

---

## Module Structure (apps/)
- ai/: layout_generator.py, project_generator.py, layout_optimizer.py
- simulation/: energy_simulation.py, daylight.py, comfort.py
- urban/: city_model.py, urban_metrics.py, energy_district.py
- plugins/: marketplace.py, registry.py, runner.py, sandbox.py
- project/: issues.py, comments.py, tasks.py, workflow.py, dashboard.py
- editor/: commands.py, interface.py, manipulation.py
- kernel/: constraints.py, parametric.py, geometry.py
- auth/: users.py, organizations.py, permissions.py
- billing/: subscriptions.py
- metrics/: usage_metrics.py
- admin/: admin_dashboard.py
- api/: public_api.py

---

## Test Structure (tests/)
- tests/<module>_test.py — Unit tests for each module
- tests/integration_test.py — Integration tests

---

## Tools & Pipelines (tools/)
- smoke_full_platform.py — Full SaaS pipeline test
- smoke_godmode_pipeline.py — Generative pipeline test
- smoke_ai_simulation_pipeline.py — AI/Simulation/MEP pipeline test

---

## SDK
- sdk/aurion_sdk.py — Python SDK for public API

---

## Deployment
- deploy/docker/Dockerfile — Docker build
- deploy/docker/docker-compose.yml — Compose for SaaS deployment

---

## Quick Reference
- For module details, see apps/<module>/
- For tests, see tests/
- For pipelines, see tools/
- For SDK/API, see sdk/
- For deployment, see deploy/docker/
- For documentation, see docs/

---

This file index provides a map for new developers and AI agents to navigate the Aurion BIM repository efficiently.
