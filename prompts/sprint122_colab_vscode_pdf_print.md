# Sprint 122 - PDF / Print / Sheet Persistence / HF Update

Mode: Colab Persistent VSCode.

## Objective

Implement PDF, print, sheet persistence, title block templates, and HF continuous demo update from the real product code.

## Environment

Run inside the persistent Colab workstation:

```bash
cd /content/drive/MyDrive/AurionCloud/repos/aurion-bim
bash scripts/colab/bootstrap_workspace.sh
git pull --ff-only origin main
```

## Required Reading

- `contexts/aurion_master_context.md`
- `contexts/aurion_rules.json`
- `docs/pipeline/aurion_pipeline_roadmap.md`
- `docs/pipeline/sprint_documentation_standard.md`
- `docs/roadmap/sprint_sequence_122_plus.md`

## Scope

- persist custom sheets
- export PDF or print-ready output
- create title block templates
- validate sheet reload behavior
- update demo build from product code
- package HF
- publish HF when `HF_TOKEN` and `AURION_HF_REPO_ID` exist

## Reports

Generate:

- `docs/reports/sprint122_initial_audit.md`
- `docs/reports/sprint122_implementation.md`
- `docs/reports/sprint122_validation.md`
- `docs/reports/sprint122_hf_update.md`
- `docs/reports/sprint122_final.md`

## Validation

Run:

```bash
bash scripts/colab/validate_workspace.sh
bash scripts/colab/hf_update_after_sprint.sh
```

## Commit

Commit and push to `main` only after validation and reports are complete.
