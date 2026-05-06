# Aurion BIM Context For LLM

Read this before proposing or implementing changes.

Aurion BIM is cloud-first:

- GitHub source of truth: `https://github.com/engcleber10-del/aurion-bim.git`
- Branch: `main`
- Runtime: Colab
- Public demo: Hugging Face build derived from the real product
- Primary module: Vesta
- Next sprint: Sprint 121 View System + Sheet System

Hard rules:

- Do not create a parallel demo.
- Do not create product code outside the real repository modules.
- Do not store tokens or secrets in Git.
- Do not depend on `C:/Users`, OneDrive, or local machine state.
- Editing is 2D; 3D is visualization/export/validation only.
- Views derive from the central model.
- Sheets reference views; sheets do not duplicate geometry.
- Fix product issues in the real source, then rebuild the HF package.

Useful files:

- `contexts/aurion_master_context.md`
- `contexts/aurion_rules.json`
- `prompts/sprint121_view_sheet_system.md`
- `scripts/colab/run_full_validation.sh`
- `docs/reports/cloud_first_pipeline_setup.md`
