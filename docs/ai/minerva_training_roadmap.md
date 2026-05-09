# Minerva Training Roadmap

## Canonical status

`MINERVA_ROADMAP_LOCKED`

Atualização: `CANONICAL_SCOPE_UPDATE_SPRINT_123`

## Mission

Minerva is the internal Aurion BIM AI assistant. Its role is to read project documentation, summarize sprints, support QA, prepare Codex prompts, help create BIM Families/Types, assist Saturno quantities, audit consistency, and later support project design.

Minerva is not a replacement for validation, Codex implementation, human review, professional engineering responsibility, legal review, municipal review, or banking/financial approval.

## Source of truth

Minerva must use the GitHub repository as its canonical corpus.

Primary sources:

```text
docs/reports/
docs/pipeline/
docs/roadmap/
docs/bim/
docs/ai/
docs/integrations/
contexts/
prompts/
frontend/src/modules/shared/
frontend/src/state/
tests/
```

Future external/document corpora must be mirrored through reviewed metadata and manifests before use:

```text
rag/municipal/
rag/abnt_notes/
rag/habitation/
rag/benchmarks/
rag/flora_brasil/
rag/user_sketches/
```

## Safety and data rules

- Never train on secrets.
- Never index `.env`, tokens, private SSH keys, HF_TOKEN or GITHUB_TOKEN.
- Never publish private code or private datasets without review.
- Do not fine-tune before a curated and reviewed dataset exists.
- Prefer RAG first.
- Every answer used for implementation must cite or name its source file.
- Minerva must mark uncertainty when documents are outdated, missing or jurisdiction-specific.
- Minerva must not present financial, legal, engineering or municipal approval guidance as final authority.

## Canonical Minerva roles

### 1. Internal pipeline assistant

- read sprint reports;
- summarize logs;
- prepare Codex prompts;
- reduce token usage;
- identify files likely related to a task;
- write QA checklists;
- generate release notes;
- maintain continuity across Colab/VSCode/HF.

### 2. BIM assistant

- audit ProjectStore/BimModel consistency;
- inspect views, levels, families, types and instances;
- explain constraints and dependency graph behavior;
- support documentation generation;
- support Saturno quantities and cost assumptions;
- support Mercurio export readiness.

### 3. Project generation assistant

- interpret sketches, croquis and computer-made drafts;
- convert images into room lists, layout proposals and modeling tasks;
- generate first-pass architectural proposals;
- produce Codex prompts for implementing demo/project generation flows;
- assist the separate Freelancer AI Space.

### 4. Normative assistant

- read ABNT-oriented notes and checklists;
- read municipal codes and zoning documents;
- extract setbacks, occupancy limits, height limits, permeability, approval documents and constraints;
- generate approval checklists for the designer.

### 5. Minerva Habitação

- assist Minha Casa Minha Vida and Caixa Econômica Federal documentation workflows;
- prepare informational checklists;
- explain required documents;
- help organize housing-project approval packages;
- flag missing information;
- never replace official bank, legal, architectural or engineering analysis.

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

## Phase 2 — Canonical corpora expansion

Add curated corpora for the new product scope.

Corpora:

```text
rag/municipal/README.md
rag/habitation/README.md
rag/abnt_notes/README.md
rag/benchmarks/README.md
rag/flora_brasil/README.md
rag/user_sketches/README.md
```

Rules:

- every source must have origin, date, jurisdiction and usage notes;
- municipal documents must be tagged by city/state;
- habitation documents must be tagged as informational;
- sketch inputs must be stored only with explicit user permission;
- no secrets or private client documents in public corpora.

## Phase 3 — Lightweight supervised dataset

Create curated pairs only after Phase 1 and Phase 2 are stable.

Dataset types:

- bug report → correction prompt;
- sprint report → executive summary;
- feature request → Codex task list;
- BIM family request → schema proposal;
- validation log → root-cause summary;
- roadmap item → implementation sprint;
- municipal rule excerpt → approval checklist;
- sketch image description → project brief;
- Caixa/MCMV document list → informational checklist;
- benchmark feature → Aurion module gap.

Expected outputs:

```text
datasets/minerva_supervised_seed.jsonl
datasets/minerva_eval_seed.jsonl
docs/reports/minerva_dataset_readiness.md
```

## Phase 4 — Evaluation

Create an internal benchmark for Minerva.

Evaluation dimensions:

- source grounding;
- no hallucinated capabilities;
- correct sprint classification;
- correct module mapping;
- correct Codex prompt format;
- correct safety behavior around secrets;
- useful QA diagnosis;
- correct distinction between law/norm/documentation vs implementation;
- correct uncertainty handling for municipal and Caixa/MCMV topics;
- correct extraction from sketches without overclaiming precision.

## Phase 5 — Optional fine-tuning

Fine-tuning is optional and only allowed after dataset review.

Allowed only when:

- dataset is clean;
- secrets scan passes;
- private/proprietary exposure is reviewed;
- evaluation set exists;
- rollback path exists;
- hallucination and authority-risk tests pass.

## Phase 6 — Product integration

Minerva can later become an in-product assistant for:

- BIM QA;
- documentation generation;
- family/type creation;
- Saturno quantities;
- project consistency checking;
- guided onboarding;
- sketch-to-project workflows;
- municipal approval checklists;
- Minerva Habitação;
- Freelancer AI Space assistance;
- Render AI prompt generation.

## Phase 7 — Freelancer AI Space support

Minerva will support a separate mobile-first HF Space for project generation for freelancers.

Expected capabilities:

- receive brief;
- receive sketch/croqui/image;
- generate project scope;
- suggest room layout;
- produce deliverables checklist;
- create budget assumptions;
- output client-ready summary;
- produce Codex-ready tasks when implementation is needed.

Rule:

```text
Freelancer AI Space may be an auxiliary product, but it must not duplicate or fork the private BIM core.
```

## Operating model

```text
ChatGPT = strategy and audit
Codex = implementation
Minerva = grounded internal/product assistant
Local LLM = summarization and preparation
Colab = execution
GitHub = memory/source of truth
HF Spaces = public demo and auxiliary apps
```

## Required Codex prompt block

Every Codex prompt must include:

```text
IA LOCAL / COLAB ASSIST LAYER
Antes de gastar contexto no Codex:
- usar IA local leve para resumir logs, reduzir contexto, apontar arquivos prováveis e preparar plano curto;
- usar IA local pesada/Colab GPU quando a tarefa exigir análise profunda, RAG, comparação extensa, geração BIM ou revisão arquitetural;
- enviar ao Codex apenas contexto filtrado, arquivos alvo, critérios de aceite e testes;
- objetivo: economizar tokens e evitar prompts gigantes.
```
