# Aurion BIM - Product Overview

## 1. O que e o Aurion BIM

Aurion BIM e uma plataforma BIM cloud-native, modular e orientada a SaaS.
O produto combina modelagem disciplinar, integracao de dados, simulacao, IA e operacao comercial por planos/licenciamento.

## 2. Como funciona

Fluxo macro do produto:

1. usuario inicia no Product Hub
2. seleciona disciplina e contexto comercial (trial/plano)
3. cria projeto (`POST /projects`)
4. acessa modulos/engines conforme entitlement
5. acompanha operacao com runtime health/ready/integrity/metrics

## 3. Arquitetura

Camadas principais:

- Backend Orchestrator: APIs canonicas e composicao dos dominios
- Core runtime: configuracao, feature flags, observabilidade basica, governanca
- Engines BIM: modulos especializados por disciplina
- Frontend SaaS: Product Hub, onboarding, admin e marketplace
- Licensing/Billing SAFE MODE: estado comercial canonico + mutacoes controladas

## 4. Disciplinas no Product Hub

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

## 5. SaaS e planos

Modelo de planos exposto no Hub:

- `trial`
- `starter`
- `pro`
- `enterprise`

O Hub mostra:

- status do plano atual
- trial ativo/dias restantes
- disponibilidade de modulos por plano
- CTAs de ativacao/upgrade/contato

## 6. Licensing

Licensing backend canonico com contratos:

- `GET /licensing/status`
- `POST /licensing/trial/start`
- `POST /licensing/plan/update`
- `POST /licensing/check`

Feature flag:

- `ENABLE_LICENSING_API` (default `true`)

## 7. Demo publica

A demo publica para Hugging Face Spaces foi isolada em:

- `demo/hf_space/`

Principio da demo:

- publica, leve e controlada
- sem backend real
- sem billing real
- sem webhooks reais

Guia dedicado:

- `docs/HF_SPACES_DEMO_GUIDE.md`
