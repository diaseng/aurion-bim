# Minerva Training Roadmap

## Canonical status

`MINERVA_ROADMAP_LOCKED`

## Mission

Minerva is the internal Aurion BIM AI assistant. Its role is to read project documentation, summarize sprints, support QA, prepare Codex prompts, help create BIM Families/Types, assist Saturno quantities, audit consistency, and later support project design.

Minerva is not a replacement for validation, Codex implementation, or human review.

## Source of truth

Minerva must use the GitHub repository as its canonical corpus.

Primary sources:

```text
docs/reports/
docs/pipeline/
docs/roadmap/
docs/bim/
docs/integrations/
contexts/
prompts/
frontend/src/modules/shared/
frontend/src/state/
tests/
```

## Safety and data rules

- Never train on secrets.
- Never index `.env`, tokens, private SSH keys, HF_TOKEN or GITHUB_TOKEN.
- Never publish private code or private datasets without review.
- Do not fine-tune before a curated and reviewed dataset exists.
- Prefer RAG first.
- Every answer used for implementation must cite or name its source file.

## Phase 1 — RAG without fine-tuning

Goal: make Minerva useful immediately without model training.

Tasks:

- index canonical docs;
- index sprint reports;
- index prompt library;
- index roadmap documents;
- index selected code references;
- create a manifest of indexed files;
- run inside Colab light or heavy node;
- produce grounded summaries and Codex-ready prompts.

Expected outputs:

```text
rag/manifest.json
rag/index_notes.md
docs/reports/minerva_rag_bootstrap.md
```

## Phase 2 — Lightweight supervised dataset

Create curated pairs only after Phase 1 is stable.

Dataset types:

- bug report → correction prompt;
- sprint report → executive summary;
- feature request → Codex task list;
- BIM family request → schema proposal;
- validation log → root-cause summary;
- roadmap item → implementation sprint.

Expected outputs:

```text
datasets/minerva_supervised_seed.jsonl
datasets/minerva_eval_seed.jsonl
docs/reports/minerva_dataset_readiness.md
```

## Phase 3 — Evaluation

Create an internal benchmark for Minerva.

Evaluation dimensions:

- source grounding;
- no hallucinated capabilities;
- correct sprint classification;
- correct module mapping;
- correct Codex prompt format;
- correct safety behavior around secrets;
- useful QA diagnosis.

## Phase 4 — Optional fine-tuning

Fine-tuning is optional and only allowed after dataset review.

Allowed only when:

- dataset is clean;
- secrets scan passes;
- private/proprietary exposure is reviewed;
- evaluation set exists;
- rollback path exists.

## Phase 5 — Product integration

Minerva can later become an in-product assistant for:

- BIM QA;
- documentation generation;
- family/type creation;
- Saturno quantities;
- project consistency checking;
- guided onboarding.

## Operating model

```text
ChatGPT = strategy and audit
Codex = implementation
Minerva = grounded internal assistant
Local LLM = summarization and preparation
Colab = execution
GitHub = memory
```
