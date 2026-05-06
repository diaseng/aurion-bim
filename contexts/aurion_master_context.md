# Aurion BIM Master Context

Aurion BIM is a cloud-first BIM product for real architectural design, model governance, documentation, validation, and public demo distribution.

## Product Vision

Aurion BIM must behave as a real product first. The real source code, data rules, UI behavior, validation logic, and documentation live in this GitHub repository. Public demos, Colab jobs, LLM reasoning, and Blender automation are derived support layers. They must never become separate products.

The target operating model is:

- GitHub is the source of truth.
- Colab is the remote execution environment.
- Codex is the implementation agent.
- ChatGPT is the strategic orchestrator.
- Android is a lightweight command terminal.
- Hugging Face is the public showcase.

## Canonical Modules

Canonical product work must happen in the real repository modules:

- `frontend/`: real user interface and Vesta workstation.
- `backend/`: backend services and orchestration surfaces.
- `apps/`: engine applications and module-specific services.
- `engines/`: domain engines, including Vesta and related BIM modules.
- `aurion_data/`: canonical sample/runtime data when versioned.
- `catalog/`: versioned generated/catalog assets already accepted as source data.
- `deploy/`: deployment and demo packaging assets.
- `tools/`: automation, smoke tests, generation helpers, and Blender support.
- `scripts/`: reproducible local, CI, Colab, deploy, and dev commands.
- `docs/`, `prompts/`, `contexts/`, and `rag/`: memory and orchestration layers.

## 2D/3D Rule

Editing mode is 2D. All authoritative user edits must be represented in the central project model.

3D mode is visualization only. 3D output can preview, render, export, and validate geometry, but it cannot become a separate editing source or duplicate canonical geometry.

## ProjectStore Rule

`frontend/src/state/projectStore.ts` is the central UI state source for project behavior unless a later sprint explicitly moves state through a documented migration. New view, sheet, and documentation behavior must derive from the central model rather than duplicating geometry or model data.

## Vesta Priority

Vesta is the highest-priority module. Sprint 121 focuses on the View System and Sheet System around Vesta:

- configurable views;
- detail levels;
- visibility settings;
- sheets that reference views;
- title block preparation;
- future PDF/print layout export.

## Hugging Face Demo Rule

The Hugging Face demo is a derived public build from the real product. It may use public mock/demo data, but fixes must be implemented in the real product source first. The HF package must not contain tokens, private engines, private secrets, or a parallel implementation.

## Colab-First Pipeline

Colab is the daily runner for setup, validation, heavy LLM support, Blender headless jobs, BIM validation, and HF packaging/publishing. Scripts must use relative paths and must not depend on `C:/Users`, OneDrive, or local machine state.

## Next Sprint

Next sprint: Sprint 121, `121_view_sheet_system`.

Classification target: READY FOR CLOUD-FIRST SPRINT 121.
