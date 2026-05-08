# Aurion BIM — Canonical Pipeline Roadmap

## Classification
`CANONICAL_PIPELINE_LOCKED`

## Central principle

```text
GitHub = source of truth
Google Colab = execution/runtime
VSCode Web/code-server = remote IDE
Cloudflare Tunnel = official access tunnel
Codex = implementation agent
ChatGPT = strategic copilot and auditor
Local LLM = analysis and preparation layer
Hugging Face = public demo derived from the real build
Android = lightweight command and monitoring layer
```

## Official execution model

1. Sync GitHub main
2. Run from /content/aurion-bim-runtime
3. Open VSCode Web via Cloudflare Tunnel
4. Execute sprint with Codex
5. Modify real product only
6. Validate
7. Generate reports
8. Commit/push
9. Update HF when approved

## Validation gates

```bash
npm run build
npx tsc --noEmit
npm test
npm run build:demo
npm run playwright
```

## Hard rules

- No parallel demo
- No committed secrets
- No local-path dependency
- Colab is official runner
- GitHub is canonical memory
