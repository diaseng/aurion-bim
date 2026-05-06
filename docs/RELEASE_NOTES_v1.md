# Aurion BIM - Release Notes v1.0.0

Release date: 2026-03-11
Version: `Aurion BIM 1.0.0`

## 1. Visao geral

Aurion BIM 1.0.0 consolida a base tecnica para lancamento com foco em:

- backend orquestrado e contratos canonicos estaveis
- Product Hub SaaS no frontend
- licensing backend canonico
- billing em SAFE MODE com feature flag
- governanca operacional (RBAC, audit, backup/restore)
- demo publica controlada para Hugging Face Spaces

## 2. Arquitetura

Blocos principais da release:

- Backend Orchestrator (entrypoints estaveis para runtime, projetos, plugins, simulacao, licensing e billing SAFE MODE)
- Engines modulares de dominio BIM (sem mudancas de contrato nesta release)
- Frontend React + Vite + Zustand com Product Hub comercial
- Core operacional com health/ready/integrity/metrics/history
- Camada de governanca com RBAC, auditoria e recuperacao operacional

## 3. Disciplinas

Disciplinas expostas no Product Hub SaaS:

- Arquitetura
- Orcamento
- IFC
- MEP
- Simulacao
- Paisagismo
- Terreno
- Interiores
- Solar
- Esportes

## 4. SaaS

Evolucao SaaS consolidada:

- Product Hub como superficie comercial inicial
- comparacao de planos `trial | starter | pro | enterprise`
- status de licenca e entitlements via API canonica
- fallback local previsivel no frontend para contingencia

## 5. Plugins

- marketplace e contratos de plugins preservados
- integracao com shell administrativo e runtime sem quebra de contratos

## 6. AI

Componentes de IA estaveis:

- `project_generator` com contrato canonico
- `layout_optimizer` implementado
- testes de IA e gates gerais estaveis

## 7. Simulation

Simulation HTTP canonica ativa:

- `GET /simulation/city-model`
- `POST /simulation/urban-metrics`
- `POST /simulation/energy-district`

## 8. Limitacoes conhecidas na v1.0.0

- billing/checkout real em modo controlado por feature flag (`ENABLE_ASAAS_BILLING`)
- sem multi-tenant completo de ponta a ponta nesta release
- sem antifraude avancado e reconciliacao financeira completa
- demo publica HF e intencionalmente mockada (sem backend real em producao da demo)
