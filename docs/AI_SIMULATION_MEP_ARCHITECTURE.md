# Aurion BIM — AI, Simulation, MEP & Plugin Platform Architecture

## AI Layout Generator
- Recebe requisições de layout (área, tipos de cômodos, restrições)
- Algoritmo grid-based para distribuir cômodos
- Funções: `generate_layout`, `optimize_layout`

## Floorplan Graph
- Representa cômodos como nós e adjacências
- Funções: `build_room_graph`, `validate_adjacency`

## Building Simulation Engine
- Simula cargas energéticas e consumo
- Funções: `simulate_energy_load`, `estimate_energy_consumption`

## Daylight Simulation
- Calcula fator de luz natural e exposição solar
- Funções: `compute_daylight_factor`, `compute_solar_exposure`

## Comfort Analysis
- Índice de conforto térmico e densidade de ocupação
- Funções: `thermal_comfort_index`, `occupancy_density`

## MEP Discipline Framework
- Modela elementos MEP: Pipe, Duct, CableTray, ElectricalPanel
- Funções: `create_pipe`, `create_duct`, `connect_mep_network`

## MEP Routing Engine
- Algoritmo A* simplificado para roteamento
- Funções: `route_pipe`, `route_duct`

## Plugin Marketplace System
- Registro, instalação e remoção de plugins
- Funções: `register_plugin`, `load_plugin`, `list_plugins`, `publish_plugin`, `install_plugin`, `remove_plugin`

## API Endpoints
- POST /ai/layout/generate
- GET /simulation/energy/{project}
- GET /simulation/daylight/{project}
- POST /mep/pipe/create
- POST /plugins/register
- GET /plugins/list

## Testes & Smoke Test
- Testes para cada módulo
- Smoke test: pipeline completa salva relatório em `projects/<project>/ai_simulation_report.json`

## SAFE MODE
- Não altera contratos ou schemas existentes
- Usa `os.path.join` e `os.makedirs(..., exist_ok=True)`
- Testes offline, sem servidores

## Integração
- Todos os módulos podem ser integrados com central_model, kernel paramétrico, federation e editor tools
