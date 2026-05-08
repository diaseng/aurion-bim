# Minerva RAG Plan

## Index Scope

- `contexts/aurion_master_context.md`
- `contexts/aurion_rules.json`
- `docs/roadmap`
- `docs/pipeline`
- `docs/reports`
- `prompts`
- selected BIM schema docs

## Manifest

`rag/minerva/index_manifest.json` tracks every source path, document type, refresh date, and sensitivity classification.

## Retrieval Behavior

- Prefer current roadmap and sprint reports over older summaries.
- Cite source files in answers.
- Mark uncertain answers as uncertain.
- Refuse to infer secrets or credentials.

## Colab Flow

1. Pull latest `origin/main`.
2. Refresh manifest.
3. Build local vector or keyword index.
4. Run evaluation prompts.
5. Save non-sensitive summaries to `rag/minerva/sprint_summaries.md`.
