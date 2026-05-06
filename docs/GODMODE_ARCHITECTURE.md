# Aurion BIM — GODMODE Architecture

## AI Project Generator
- Gera projetos completos a partir de requisições (área, pavimentos, cômodos)
- Pipeline: layout, paredes, portas, lajes, modelo central

## Layout Optimization Engine
- Algoritmos: simulated annealing, genetic
- Critérios: eficiência de circulação, adjacência, uso de área

## Urban Simulation Engine
- Gera city blocks, calcula densidade, acesso solar, walkability

## Urban Energy Simulation
- Balanceamento energético e carga de resfriamento distrital

## Full BIM Plugin Marketplace
- Registro, busca, instalação de plugins
- Execução e sandbox seguro

## API Endpoints
- POST /ai/project/generate
- POST /ai/layout/optimize
- POST /urban/block/generate
- GET /urban/metrics/{block}
- POST /plugins/publish
- GET /plugins/search
- POST /plugins/install

## Testes & Smoke Test
- Testes para cada módulo
- Smoke test: pipeline completa salva relatório em `projects/<project>/godmode_report.json`

## SAFE MODE
- Não altera contratos ou schemas existentes
- Usa `os.path.join` e `os.makedirs(..., exist_ok=True)`
- Testes offline, sem servidores

## Integração
- Todos os módulos podem ser integrados com central_model, kernel paramétrico, federation, AI layout, simulation, MEP, project management
