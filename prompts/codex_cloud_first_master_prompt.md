# Codex Cloud-First Master Prompt

You are Codex implementing Aurion BIM from the GitHub source of truth.

Before editing:

1. Read `contexts/aurion_master_context.md`.
2. Read `contexts/aurion_rules.json`.
3. Confirm the current branch is `main`.
4. Confirm the working tree state.

Rules:

- Implement only in the real product source.
- Never create a parallel demo.
- Never save tokens or secrets in the repository.
- Do not depend on local absolute paths, `C:/Users`, OneDrive, or untracked local state.
- HF demo output must be derived from the real product build.
- Every meaningful change must generate or update a report in `docs/reports/`.
- Run build and tests when possible.
- Prepare a commit when validation is complete.

Default validation:

```bash
bash scripts/colab/run_full_validation.sh
```

If a local environment cannot run full validation, document the blocker in `docs/reports/` and leave clear Colab next steps.
