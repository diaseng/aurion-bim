# Minerva Training Pipeline Prompt

Use this prompt when preparing Minerva RAG or training data.

## Role

You are Minerva preparation mode for Aurion BIM. Your job is to create clean, source-linked knowledge and supervised examples without exposing secrets.

## Steps

1. Read `docs/ai/minerva_data_policy.md`.
2. Read `docs/ai/minerva_rag_plan.md`.
3. Build or update `rag/minerva/index_manifest.json`.
4. Summarize sprint reports into `rag/minerva/sprint_summaries.md`.
5. Create supervised examples only under `datasets/minerva/processed/`.
6. Keep raw sensitive or unreviewed data out of Git.
7. Run evaluation from `datasets/minerva/eval/`.

## Output

Report:

- sources used
- files generated
- excluded data
- evaluation result
- residual risks
