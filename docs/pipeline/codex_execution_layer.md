# Codex Execution Layer

Codex is the implementation agent for Aurion BIM.

Required reads before execution:

- `contexts/aurion_master_context.md`
- `contexts/aurion_rules.json`
- the relevant sprint prompt in `prompts/`

Rules:

- Implement in the real product source.
- Never create a parallel demo.
- Never place secrets in the repository.
- Keep paths relative and Colab-compatible.
- Generate or update a report in `docs/reports/`.
- Run build/tests when possible.
- Prepare a commit after successful validation.

Default validation command:

```bash
bash scripts/colab/run_full_validation.sh
```

If validation cannot run locally, document the exact reason and the Colab command that should be used next.
