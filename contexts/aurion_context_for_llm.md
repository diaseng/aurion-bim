# AURION BIM — CONTEXT FOR LLM

Read this before proposing or implementing changes.

## Product identity

Aurion BIM is a cloud-first, AI-native BIM product.

Canonical operating model:

- GitHub source of truth
- Branch: `main`
- Runtime: Colab
- IDE: VSCode Web
- Public demo: Hugging Face derived from the real product
- Strategic AI: ChatGPT
- Implementation AI: Codex
- Internal/product AI: Minerva
- Local/heavy AI: support layer

## Product rules

Hard rules:

- Do not create a parallel demo.
- Do not create product code outside the real repository modules.
- Do not store tokens or secrets in Git.
- Do not depend on `C:/Users`, OneDrive, or local machine state.
- Editing is 2D.
- 3D is visualization/export/render/validation only.
- Views derive from the central model.
- Documentation derives from the central model.
- Family/Type/Instance is canonical.
- HF fixes happen only after real product fixes.
- Auxiliary Spaces must not fork private BIM core.

## Canonical modules

Core:
- Vesta
- Lares
- Naiade
- Topos

Engineering:
- Jupiter
- Netuno
- Vulcano

Intelligence/interoperability:
- Saturno
- Mercurio
- Minerva

Expansion:
- Flora
- Stadium
- Apolo
- Render AI

## Minerva scope

Minerva may:

- summarize repository context
- prepare Codex prompts
- support QA
- read norms and municipal documents
- assist informational housing workflows
- interpret sketches
- support project generation flows

Minerva must not overclaim authority.

## Required Codex optimization block

Include:

```text
IA LOCAL / COLAB ASSIST LAYER
Antes de gastar contexto no Codex:
- usar IA local leve para resumir logs e reduzir contexto;
- usar IA pesada/Colab GPU para análise profunda/RAG/benchmark;
- enviar ao Codex apenas contexto filtrado;
- objetivo: economizar tokens.
```

## Sprint direction

Current:

```text
Sprint 123 — Documentation Lock / Canonical Scope Lock
```

Next:

- 124 HF user testing
- 125 Minerva architecture
- 126 Render AI
- 127 benchmark deep research
- 128 module expansion
- 129 maps/flora/topos/apolo
- 130 interoperability

## Read first

- `contexts/aurion_master_context.md`
- `contexts/aurion_rules.json`
- `docs/bim/aurion_software_bible.md`
- `docs/ai/minerva_training_roadmap.md`
- `docs/bim/aurion_element_creator.md`
- `docs/integrations/3d_warehouse_strategy.md`
