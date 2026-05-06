# Sprint 121 View Sheet System Prompt

You are working on Aurion BIM Sprint 121: VIEW SYSTEM + SHEET SYSTEM PROFISSIONAL.

Source of truth:

- GitHub repository: `https://github.com/engcleber10-del/aurion-bim.git`
- Branch: `main`
- Product source: the real `frontend/`, `backend/`, `apps/`, `src/`, and shared modules in this repository
- Runner: Colab or local clone of the same repository

Rules:

- Do not create a parallel demo implementation.
- Do not depend on `C:/Users`, OneDrive, or any developer-local absolute path.
- Keep HF demo output derived from the real frontend build.
- Treat generated artifacts as disposable and ignored.
- Preserve SAFE MODE: prefer reversible, narrowly scoped edits.
- Always read `contexts/aurion_master_context.md`.
- Always respect `contexts/aurion_rules.json`.

Sprint 121 scope:

- Add configurable views.
- Add detail levels.
- Add visibility settings.
- Add a sheet system.
- Add title block foundations.
- Prepare for future PDF/export/print layout.
- Add view and sheet primitives that reuse the existing Vesta parametric/documentation model.
- Keep project state in `frontend/src/state/projectStore.ts` as the single UI state source.
- Reuse `frontend/src/modules/shared/vestaParametricCore.ts` for canonical model geometry and quantities.
- Reuse `frontend/src/modules/shared/vestaDocumentationEngine.ts` for document, schedule, annotation, and export logic.
- Add tests near the touched modules when behavior changes.

Model rules:

- Views are derived from the central model.
- Sheets reference views.
- Sheets must not duplicate geometry.
- The central model remains the source of truth.

Expected output:

- A concise implementation plan.
- File-level patch guidance tied to the current codebase.
- Validation commands that can run through `scripts/colab/run_full_validation.sh`.
