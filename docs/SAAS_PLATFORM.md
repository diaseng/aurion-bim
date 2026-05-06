# Aurion SaaS Platform Architecture

## Auth System
- Usuários, organizações, permissões
- Funções: create_user, authenticate_user, hash_password

## Organization Management
- Criação e gestão de organizações
- Funções: create_org, add_user_to_org

## Access Control
- Roles: admin, engineer, viewer
- Função: check_permission

## Subscription Billing
- Planos: free, professional, enterprise
- Funções: create_subscription, upgrade_plan

## Usage Metrics
- Métricas: projetos, elementos, simulações, plugins
- Funções: record_metric, get_metrics

## Admin Dashboard
- Listagem de usuários, organizações, métricas

## Public API & SDK
- Endpoints: GET/POST projetos, GET analytics
- SDK: AurionClient (create_project, run_simulation, generate_layout)

## Deployment
- Dockerfile, docker-compose.yml para api, worker, storage

## Testes & Smoke Test
- Testes para cada módulo
- Smoke test: pipeline completa salva relatório em aurion_platform_report.json

## SAFE MODE
- Não altera contratos ou schemas existentes
- Usa os.path.join e os.makedirs(..., exist_ok=True)
- Testes offline, sem servidores

## Integração
- Todos os módulos podem ser integrados com central_model, kernel paramétrico, federation, AI layout, simulation, MEP, project management
