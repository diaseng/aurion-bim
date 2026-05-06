# Aurion BIM v1.0.0 Release Notes

## Release scope

Aurion BIM v1.0.0 release candidate consolidates the SAFE MODE SaaS surface for:

- `Vesta`, `Vulcano`, `Netuno`, `Jupiter`, `Naiade`
- `Mercurio`, `Saturno`
- `Topos`, `Urban`, `Flora`
- `Lares`, `Apolo`, `Stadium`
- `Athena`, `Minerva`
- collaboration, collaborative review, BIM library, admin and onboarding

## Architecture snapshot

- FastAPI orchestration and project contracts mounted from `apps/backend_orchestrator/app.py`
- Discipline engines and services implemented under `apps/**`
- React + Vite frontend under `frontend/`
- SAFE MODE storage under `aurion_data/`
- Production GLB library under `aurion_data/bim_library/`

## Main capabilities

- Project creation, revisions, federation and review loops
- IFC import, GLB conversion and viewer opening
- Architectural authoring and viewer-safe scene primitives
- Budgeting and SINAPI workflows
- Terrain, urban, landscape, interiors, solar and sports flows
- AI analysis, issue detection, suggestions and safe model application
- Presence, locks, comments, approvals and assignment
- Local startup scripts for backend, frontend and combined run
- Release candidate example projects for house, small building and urban block walkthroughs

## Validation performed for the release candidate

- Frontend TypeScript validation passed with `npx tsc --noEmit`
- Frontend production build passed with `npm run build`
- Canonical endpoint extraction and test gate were rerun as part of RC preparation
- Installation, getting started and first-project guides were aligned to the current workspace
