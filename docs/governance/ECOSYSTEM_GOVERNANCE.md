# Ecosystem Governance

## Operating doctrine

GitHub is the source of truth. Codespaces is the primary IDE. ChatGPT is the strategic copilot. Colab and Kaggle are auxiliary compute environments. Hugging Face is the public demo layer.

## Repository classes

- Product: Aurion BIM
- Creative production: D-d-factory, ouca-seu-coracao-serie, Cosmoumanidade
- Business and ventures: Holding-Cleber-dias, biorecicla-esg-carbono

## Branch strategy

- main: stable source of truth
- sprint/<number>-<short-name>: implementation branch
- docs/<topic>: documentation updates
- hotfix/<short-name>: urgent corrections

## Commit rules

Use small commits. Each commit must represent one logical change.

Prefixes:
- feat:
- fix:
- docs:
- chore:
- test:
- refactor:
- sprint:

## Sprint ritual

1. Define objective
2. Define constraints
3. Generate Codex prompt
4. Implement in Codespaces
5. Run tests
6. Commit
7. Push
8. Update docs
9. Update demo when relevant

## Safety rules

- Never store secrets in repositories
- Never create parallel demos
- Always fix the real product first
- Use HF only as derived demo
- Use Colab/Kaggle only for compute jobs
