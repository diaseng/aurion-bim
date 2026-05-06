# AURION MASTER SYSTEM DOCUMENTATION

---

## SECTION 1 — PROJECT VISION
Aurion BIM é uma plataforma SaaS generativa para modelagem, simulação e gestão de projetos BIM. O objetivo é superar sistemas como Revit, oferecendo:
- Kernel paramétrico flexível
- AI layout e urban simulation
- Plugin marketplace
- Gestão multi-tenant
- Integração total entre editor, engines, analytics e colaboração

Diferenciais:
- Modularidade extrema
- SAFE MODE: contratos e schemas preservados
- Testes offline e pipelines automatizados

---

## SECTION 2 — HIGH LEVEL ARCHITECTURE

```
Frontend (React / WebGL)
↓
API Layer
↓
Parametric Kernel
↓
Central Model Federation
↓
Analytics / Simulation
↓
Plugins / AI / Marketplace
```

---

## SECTION 3 — CORE SYSTEMS

- Parametric Kernel: modelagem paramétrica, constraints, geometria
- Central Model Federation: sincronização de engines disciplinares
- Editor System: interface de edição, comandos, manipulação
- Discipline Engines: módulos para estrutura, arquitetura, MEP, urban
- MEP System: modelagem e roteamento de elementos MEP
- AI Layout Generator: geração automática de layouts e projetos
- Urban Simulation: city blocks, métricas urbanas, energia distrital
- Plugin Marketplace: registro, busca, instalação, sandbox seguro
- Project Management: issues, tasks, workflow, dashboard
- Collaboration System: sessões, lock, sync, revisão
- SaaS Platform: auth, multi-tenant, billing, metrics, API pública, SDK, deployment

---

## SECTION 4 — MODULE MAP

apps/
- ai/: layout_generator, project_generator, layout_optimizer
- simulation/: energy_simulation, daylight, comfort
- urban/: city_model, urban_metrics, energy_district
- plugins/: marketplace, registry, runner, sandbox
- project/: issues, comments, tasks, workflow, dashboard
- editor/: comandos, interface, manipulação
- kernel/: constraints, parametrização, geometria
- auth/: users, organizations, permissions
- billing/: subscriptions
- metrics/: usage_metrics
- admin/: admin_dashboard
- api/: public_api

Para cada módulo:
- Propósito: modelagem, simulação, gestão, integração
- Arquivos principais: ver acima
- Dependências: engines, editor, central_model, plugins, auth

---

## SECTION 5 — PIPELINES & SCRIPTS

- tools/smoke_full_platform.py: pipeline SaaS completa
- tools/smoke_godmode_pipeline.py: pipeline generativa
- tools/smoke_ai_simulation_pipeline.py: pipeline AI/simulação/MEP

---

## SECTION 6 — API STRUCTURE

Principais endpoints:
- AI: /ai/layout/generate, /ai/project/generate, /ai/layout/optimize
- Simulation: /simulation/energy/{project}, /simulation/daylight/{project}
- Project: /project/issues, /project/tasks, /project/dashboard
- Plugins: /plugins/register, /plugins/list, /plugins/publish, /plugins/install
- Public API: /api/projects, /api/projects/create, /api/analytics

---

## SECTION 7 — TEST ARCHITECTURE

- Unit tests: apps/<module>/, tests/<module>_test.py
- Integration tests: smoke tests em tools/
- Smoke tests: pipelines completas (ex: smoke_full_platform.py)

---

## SECTION 8 — DEVELOPMENT WORKFLOW

- Instalar dependências: pip install -r requirements.txt
- Rodar backend: python apps/api/public_api.py ou docker-compose up
- Rodar testes: pytest -q tests/
- Rodar smoke tests: python tools/<smoke_script>.py
- Adicionar módulos: criar pasta em apps/, implementar funções, criar testes

---

## SECTION 9 — ROADMAP

- Phase 1 — BIM Kernel
- Phase 2 — Editor
- Phase 3 — Federation
- Phase 4 — Collaboration
- Phase 5 — AI + Simulation
- Phase 6 — SaaS Platform
- Phase 7 — Plugin Ecosystem

---

## SECTION 10 — AI CONTINUATION GUIDE

Como outro AI agent pode continuar o projeto:
- Estrutura do repo: apps/, tests/, tools/, sdk/, docs/, deploy/
- Convenções: SAFE MODE, modularidade, testes offline
- Adicionar módulos: seguir padrão apps/<modulo>/, criar testes
- Rodar pipelines: usar scripts em tools/

---

## SECTION 11 — FILE INDEX

Principais arquivos:
- README.md: visão geral
- docs/AURION_MASTER_SYSTEM.md: documentação mestre
- docs/ARCHITECTURE_DIAGRAMS.md: diagramas
- docs/DEPENDENCY_GRAPH.md: dependências
- docs/DEVELOPMENT_GUIDE.md: guia de desenvolvimento
- docs/TESTING_STRATEGY.md: testes
- docs/DEPLOYMENT_GUIDE.md: deployment
- docs/AURION_ROADMAP.md: roadmap
- docs/AI_DEVELOPMENT_GUIDE.md: guia AI
- docs/FILE_INDEX.md: índice
- apps/<modulo>/*.py: engines, AI, plugins, auth, billing, metrics
- tests/*.py: testes unitários e integração
- tools/*.py: smoke tests e pipelines
- sdk/aurion_sdk.py: SDK Python
- deploy/docker/Dockerfile, docker-compose.yml: deployment

---

Documentação pronta para novos desenvolvedores e AI agents continuarem o projeto.
