# AURION BIM — CANONICAL PIPELINE ROADMAP

## Classification

`CANONICAL_PIPELINE_SCOPE_LOCKED`

## Central principle

```text
GitHub = source of truth
Google Colab = execution/runtime
VSCode Web/code-server = remote IDE
Cloudflare Tunnel = official access tunnel
Codex = implementation agent
ChatGPT = strategic copilot and auditor
Minerva = product assistant / RAG assistant
Local LLM = analysis and preparation layer
Hugging Face = public demo derived from the real build
Auxiliary HF Spaces = allowed without forking private core
Android = lightweight command and monitoring layer
```

## Product execution doctrine

```text
real product first
then validation
then demo update
```

No sprint should start by patching only the demo.

## Official execution model

1. Sync GitHub main.
2. Run from `/content/aurion-bim-runtime`.
3. Open VSCode Web via Cloudflare Tunnel.
4. Use local/heavy AI if context reduction or analysis is needed.
5. Prepare Codex prompt with filtered context.
6. Execute sprint with Codex.
7. Modify real product only.
8. Validate.
9. Generate reports.
10. Commit/push.
11. Update HF when approved.
12. Update demo/user-test flows if sprint relevant.

## Mandatory Codex prompt optimization block

```text
IA LOCAL / COLAB ASSIST LAYER
Antes de gastar contexto no Codex:
- usar IA local leve para resumir logs, reduzir contexto, apontar arquivos prováveis e preparar plano curto;
- usar IA local pesada/Colab GPU quando a tarefa exigir análise profunda, RAG, benchmark, geração BIM ou revisão arquitetural;
- enviar ao Codex apenas contexto filtrado, arquivos alvo, critérios de aceite e testes;
- objetivo: economizar tokens e evitar prompts gigantes.
```

## Validation gates

Primary gates:

```bash
npm run build
npx tsc --noEmit
npm test
npm run build:demo
npm run playwright
```

Extended gates when applicable:

- backend smoke
- HF demo smoke
- API endpoint smoke
- Blender pipeline smoke
- JSON/schema validation
- notebook validation

## HF rules

Product demo rules:

- derived from real product
- no private secrets
- no private engines
- no parallel implementation
- update every relevant sprint target
- evolve toward user testing + metrics + feedback

Auxiliary Space rules:

- Freelancer AI Space allowed
- mobile-first allowed
- sketch/project generation allowed
- must not fork private BIM core

## Minerva pipeline role

Minerva may:

- summarize repo context
- prepare implementation prompts
- assist QA diagnosis
- assist benchmark analysis
- support documentation workflows
- support municipal/normative interpretation (informational)

## Benchmark pipeline

Continuous research targets:

- Revit
- AltoQi
- Promob
- Realtime Landscaping Architect
- Edificius
- module-specific competitors

Expected outputs:

- gap reports
- module feature maps
- roadmap proposals

## Asset pipeline

External asset doctrine:

```text
external asset != canonical BIM object
```

Required steps:

- provenance
- licensing
- optimization
- proxy generation
- metadata
- optional family conversion

Preferred tooling:

- Blender headless
- normalization scripts
- thumbnail generation

## Hard rules

- No parallel demo.
- No committed secrets.
- No local-path dependency.
- Colab is official runner.
- GitHub is canonical memory.
- 2D editing is authoritative.
- 3D is derived visualization.
- central model is authoritative.
- auxiliary apps cannot fork private BIM core.

## Sprint sequence

123 Documentation Lock
124 HF User Testing
125 Minerva Architecture
126 Render AI
127 Deep Benchmark
128 Module Expansion
129 Maps/Flora/Topos/Apolo
130 Interoperability

## Completion target

```text
repeatable cloud-first product engineering pipeline
```
