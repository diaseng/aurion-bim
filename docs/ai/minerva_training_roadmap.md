# Minerva Training Roadmap

## Mission

Minerva is the internal Aurion BIM assistant for reading reports, summarizing sprints, supporting QA, suggesting corrections, generating documentation, assisting BIM Family creation, preparing Codex prompts, supporting Saturno quantities, and later assisting project design.

## Phase 1 - RAG Without Fine-Tuning

- index `docs/reports`
- index `contexts`
- index `prompts`
- index roadmap documents
- index selected code references
- run inside Colab or local development using a documented manifest

## Phase 2 - Lightweight Supervised Dataset

Create curated pairs:

- problem to solution
- sprint report to summary
- bug report to correction prompt
- feature request to Codex tasks
- BIM family request to schema proposal

## Phase 3 - Evaluation

- internal benchmark questions
- answer QA checklist
- hallucination detection
- citation/source checking
- regression set for sprint summaries

## Phase 4 - Optional Fine-Tuning

Fine-tuning is allowed only after a clean, reviewed dataset exists. Never train with secrets, credentials, private keys, customer data, or sensitive private code intended for public release.
