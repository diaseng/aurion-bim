# AURION BIM — FULL FUNCTIONAL SPEC (EXTENDED)

Baseado em:
- Documentação oficial do projeto Aurion BIM fileciteturn0file8
- Estrutura de módulos e engines fileciteturn0file6
- Pipeline de desenvolvimento fileciteturn0file7
- Roadmap consolidado fileciteturn0file9
- Curso básico de Revit: ambiente, BIM, arquitetura, famílias, materiais, terreno, tabelas, render, estudos solares, folhas e plotagem fileciteturn0file0
- Curso Eberick: criação a partir de IFC, pavimentos, pilares, vigas, lajes, fundações, processamento, dimensionamento, detalhamento e interoperabilidade BIM fileciteturn0file1
- Curso Hydros: projeto hidráulico e sanitário, colunas, água fria, esgoto, pluvial, reservatório, pressões, esquemas e pranchas fileciteturn0file2
- Tutorial Lumine: projeto elétrico, pontos, interruptores, tomadas, circuitos, quadros, condutos, fiação, dimensionamento e pranchas fileciteturn0file4
- Manual Promob: interface, ambiente 3D, paredes, piso, aberturas, materiais, módulos, ergonomia, construtor de armários e interiores fileciteturn0file3

---

## 1. Visão geral

Aurion BIM é um BIM SaaS modular com:

- modelagem paramétrica
- engines por disciplina
- federação de modelos
- IA integrada
- simulação e custos
- marketplace de plugins

Arquitetura-base do produto:
- backend FastAPI
- frontend React + Three.js
- organização modular por apps/engines/camadas de plataforma fileciteturn0file8 fileciteturn0file6

---

## 2. Sistema canônico de módulos

### Núcleo

#### Core
Funções:
- criação, abertura, duplicação e arquivamento de projetos
- autenticação, autorização e perfis
- sessões, dispositivos, trial e licenciamento
- versionamento e revisões
- multi-tenant e billing
- auditoria, logs e administração

#### Kernel BIM
Funções:
- geometria paramétrica
- entities BIM canônicas
- families e types
- constraints
- relacionamentos hospedeiro-hóspede
- central model
- federation layer
- revisão e diff de elementos

#### Editor
Funções:
- edição paramétrica visual
- sketching
- manipulação direta 2D/3D
- snapping
- preview em tempo real
- seleção, multi-seleção, grips e gizmos
- inspector contextual

---

### Engines / disciplinas

#### Vesta — arquitetura
Funções mínimas:
- paredes retas, curvas, compostas e cortina
- portas e janelas com abertura automática
- pisos, lajes arquitetônicas e forros
- coberturas por footprint
- escadas, rampas e guarda-corpos
- aberturas, shafts e vazios
- ambientes, separadores, identificadores e esquemas de cores
- materiais, pintura e aparências
- vistas, cortes, fachadas, perspectivas e render
- tabelas, quantitativos, folhas e plotagem
- estudos solares e percurso virtual

Inspirado e respaldado por:
- Revit: BIM, arquitetura, famílias, terreno, renderização, estudos solares, tabelas e documentação fileciteturn0file0

#### Saturno — orçamento / custos
Funções:
- quantitativos por disciplina
- integração SINAPI
- composições e agregação de custos
- orçamento em tempo real
- cenários comparativos
- custo por fase, pavimento, ambiente e sistema
- dashboard executivo 5D

#### Mercurio — IFC / interoperabilidade
Funções:
- importação IFC
- parsing e validação
- extração de metadados
- bounding boxes
- normalização de elementos
- exportação IFC
- federação entre múltiplos arquivos
- rastreabilidade de origem por disciplina
- clash matrix

Base oficial do projeto: parsing, metadados e bounding box fileciteturn0file8

#### Netuno — MEP hidráulico, sanitário e mecânico
Funções:
- colunas de água fria, esgoto, ventilação e pluvial
- reservatórios e alimentação
- aparelhos sanitários
- caixas de inspeção e passagem
- esquemas verticais e isométricos
- verificação de pressões
- memória de cálculo
- geração de listas de materiais e pranchas
- edição de traçado de redes

Base funcional inspirada em Hydros: rede de alimentação, água fria, sanitária, pluvial, reservatório, verificação de pressões, esquemas e pranchas fileciteturn0file2

#### Jupiter — elétrica
Funções:
- pontos de luz
- interruptores
- tomadas
- circuitos
- quadros de distribuição e medição
- condutos
- fiação
- dimensionamento
- diagramas unifilar e multifilar
- quadros de carga
- relatórios e pranchas

Base funcional inspirada em Lumine: pontos, circuitos, quadros, condutos, fiação, dimensionamento, diagrama unifilar, relatórios e pranchas fileciteturn0file4

#### Vulcano — estrutural + análises/simulações
Funções:
- pilares
- vigas
- lajes
- fundações
- vínculos
- análise pórtico 3D
- processamento estrutural
- pré-dimensionamento
- dimensionamento
- detalhamento
- resultados
- interoperabilidade BIM
- alternativas em concreto armado, pré-moldado e alvenaria estrutural

Base funcional inspirada em Eberick: IFC externo, pavimentos, pilares, vigas, fundações, lajes, análise, processamento, dimensionamentos e detalhamento fileciteturn0file1

#### Atlas — jobs e tarefas assíncronas
Funções:
- filas
- workers
- processamento pesado
- reprocessamento
- estados e retries
- monitoramento de jobs

#### Chronos — agendamento e cronogramas
Funções:
- cronogramas
- dependências
- baseline
- planejamento por fases
- relação custo-tempo

#### Hermes — mensagens / notificações / orquestração
Funções:
- eventos entre módulos
- notificações internas e externas
- alertas de conflito
- mensageria de automações

#### Gaia — dados e geoprocessamento
Funções:
- dados geográficos
- importação de referências
- GIS leve
- contexto territorial
- suporte a terreno e urbanismo

#### Flora — paisagismo
Funções:
- árvores, arbustos, forrações e canteiros
- irrigação
- mobiliário externo
- paint vegetation
- zonas de plantio
- caminhos, decks, pergolados e calçadas
- paisagismo urbano e residencial

#### Topos — terreno
Funções:
- topografia
- pontos
- curvas de nível
- plataformas
- corte e aterro
- escavações
- modelagem adaptativa do terreno

Revit traz terreno, importação CAD e plataformas de construção como base de referência funcional fileciteturn0file0

#### Lares — interiores
Funções:
- mobiliário
- cozinhas
- armários
- ergonomia
- layout interno
- acabamentos e estilos
- parametrização de módulos e vãos
- interiores por ambiente

Base de referência em Promob: construção de paredes, aberturas, materiais, inserção de módulos, modelos, puxadores, geometrias, construtor de armários, ergonomia e interiores configuráveis fileciteturn0file3

#### Stadium — esportivo
Funções:
- quadras
- campos
- arquibancadas
- equipamentos
- iluminação esportiva
- apoio técnico e circulação

#### Apolo / Apollo — solar fotovoltaico
Funções:
- posicionamento de painéis
- estudo solar
- sombreamento
- geração energética
- análise de retorno

Revit cobre estudos solares como referência-base de UX e documentação fileciteturn0file0

---

### Módulos confirmados no inventário

#### Minerva — IA assistiva / RAG / copiloto
Funções:
- copiloto técnico
- busca RAG
- resumo do projeto
- geração assistida de layout
- recomendações técnicas
- análise automática de inconsistências

#### Naiade — piscinas, spas, tanques, impermeabilização
Funções:
- piscinas e spas
- tanques e espelhos d’água
- casa de máquinas
- hidráulica de piscina
- decks e bordas
- impermeabilização
- custo integrado com Saturno

#### Athena — módulo confirmado, função aberta
Direção recomendada:
- compliance técnico
- normas e validação
- assistente de verificação normativa
- checklists por disciplina

#### Hephaestus — módulo confirmado, função aberta
Direção recomendada:
- fabricação, detalhamento e construtibilidade
- automação de componentes
- preparação para produção / prefab / montagem

---

### Camadas de plataforma

#### AI (apps/ai)
- geração de projetos
- otimização de layout
- assistente integrado
- automação de tarefas

#### Urban (apps/urban)
- análise urbana
- impacto no entorno
- massa e implantação
- cenários urbanos

#### Plugins (apps/plugins)
- marketplace
- sandbox
- validação de plugins
- monetização futura

---

## 3. Funções transversais obrigatórias

### Federação
- múltiplos modelos por projeto
- arquitetura, estrutura, elétrica, hidráulica, paisagismo e solar
- shared element id
- rastreabilidade de origem
- clash detection
- modelo central unificado

### Colaboração
- sessões compartilhadas
- locks
- change stream
- detecção de conflitos
- comentários e revisões

### Documentação
- vistas
- cortes
- fachadas
- tabelas
- folhas
- plotagem
- exportação

Revit cobre navegador de projeto, folhas, tabelas e plotagem como base funcional relevante fileciteturn0file0

---

## 4. Pipeline Blender automático (1000+ assets)

### Objetivo
Gerar um catálogo comercial grande, consistente, reaproveitável e compatível com o Aurion.

### Meta
- 1000+ assets reais
- exportação GLB
- metadados JSON
- mapeamento IFC/Aurion
- categorias comerciais

### Stack Blender recomendada
- Blender headless
- IfcOpenShell / Bonsai
- Sverchok
- BlenderGIS
- Geometry Nodes
- Python scripts batch

### Estrutura de pastas
```text
/catalog
  /architecture
    /walls
    /doors
    /windows
    /stairs
    /roofs
    /floors
    /railings
  /structure
    /columns
    /beams
    /slabs
    /foundations
  /mep
    /electrical
      /fixtures
      /switches
      /outlets
      /panels
      /conduits
    /hydraulic
      /fixtures
      /pipes
      /valves
      /reservoirs
      /inspection_boxes
    /hvac
      /ducts
      /grilles
      /equipment
  /interiors
    /kitchens
    /wardrobes
    /beds
    /tables
    /chairs
    /sofas
    /bathroom_furniture
  /landscape
    /trees
    /shrubs
    /groundcover
    /urban_furniture
    /decks
    /pergolas
    /paths
  /sports
    /courts
    /bleachers
    /sports_lighting
  /solar
    /panels
    /inverters
    /supports
```

### Tipos de geração
1. Base paramétrica:
- famílias geradas por parâmetros
- variações dimensionais automáticas

2. Base comercial:
- linhas de produto inspiradas em mercado
- material, fabricante, custo de referência

3. Base brasileira:
- portas, janelas, louças, mobiliário urbano e vegetação adaptados ao mercado BR

### Pipeline operacional
1. definir categoria
2. ler template JSON da família
3. gerar malha paramétrica no Blender
4. validar escala e pivô
5. gerar LODs
6. bake de materiais essenciais
7. exportar `.glb`
8. opcionalmente exportar `.ifc`
9. gerar `asset.json`
10. registrar no índice do catálogo

### Nomenclatura
```text
<Category>_<Subcategory>_<Variant>_<Width>x<Height>_<Version>
Door_Sliding_Glass_1600x2100_v1
Window_Casement_1200x1200_v2
Tree_Palm_Imperial_M_v1
Panel_Photovoltaic_550W_v1
```

### Script batch sugerido
```python
# tools/catalog/build_assets.py
# percorre templates, chama blender em modo headless
# gera glb + json + preview
```

### Chamada headless sugerida
```bash
blender -b -P tools/catalog/generate_family.py -- --template catalog/templates/doors/sliding_glass.json
```

### Saídas por asset
- `model.glb`
- `preview.png`
- `asset.json`
- `ifc_map.json`
- `lod/`

### Campos obrigatórios do asset.json
- id
- slug
- category
- subcategory
- family
- type_name
- dimensions
- materials
- connectors
- ifc_class
- aurion_module
- sinapi_code_candidates
- tags
- lods
- file_paths

### Prioridade dos 1000+ assets
1. arquitetura
2. interiores
3. MEP
4. paisagismo
5. esportivo
6. solar

---

## 5. Estrutura de banco + JSON IFC padrão Aurion

### Princípios
- banco relacional para gestão
- armazenamento de geometria e blobs separado quando necessário
- JSON canônico por elemento
- compatível com federação
- compatível com IFC

---

### Estrutura de banco sugerida

#### Tabela projects
- id
- tenant_id
- name
- description
- created_by
- status
- created_at
- updated_at

#### Tabela revisions
- id
- project_id
- label
- created_by
- parent_revision_id
- created_at

#### Tabela disciplines
- id
- project_id
- code
- name
- module_name

#### Tabela elements
- id
- project_id
- revision_id
- discipline_id
- shared_element_id
- aurion_class
- ifc_class
- family_name
- type_name
- level_id
- host_element_id
- spatial_container_id
- status
- created_at
- updated_at

#### Tabela element_geometry
- id
- element_id
- geometry_type
- bbox_min_x
- bbox_min_y
- bbox_min_z
- bbox_max_x
- bbox_max_y
- bbox_max_z
- glb_path
- mesh_hash
- lod0_path
- lod1_path
- lod2_path

#### Tabela element_parameters
- id
- element_id
- param_key
- param_type
- value_string
- value_number
- value_bool
- value_json
- unit

#### Tabela relationships
- id
- project_id
- source_element_id
- target_element_id
- relation_type

#### Tabela clashes
- id
- project_id
- revision_id
- element_a_id
- element_b_id
- clash_type
- severity
- status
- detected_at

#### Tabela cost_items
- id
- project_id
- element_id
- sinapi_code
- composition_code
- quantity
- unit
- unit_cost
- total_cost

#### Tabela documents
- id
- project_id
- doc_type
- name
- path
- discipline_id

#### Tabela jobs
- id
- project_id
- module_name
- job_type
- status
- payload_json
- result_json
- created_at
- finished_at

#### Tabela assets_catalog
- id
- slug
- category
- subcategory
- family_name
- type_name
- aurion_module
- ifc_class
- glb_path
- preview_path
- metadata_json
- active

---

### JSON IFC padrão Aurion

#### Objetivo
Ter um JSON unificado por elemento que:
- preserve semântica IFC
- preserve semântica Aurion
- funcione em authoring, viewer, federação e orçamento

#### Exemplo canônico
```json
{
  "id": "el_01JXYZ",
  "shared_element_id": "shared_4f2a",
  "project_id": "prj_001",
  "revision_id": "rev_010",
  "discipline": "Vesta",
  "aurion_class": "Wall",
  "ifc_class": "IfcWall",
  "family": "Basic Wall",
  "type": "Masonry_150",
  "name": "Parede Externa Norte",
  "level": {
    "id": "lvl_ground",
    "name": "Térreo",
    "elevation": 0.0
  },
  "placement": {
    "origin": [0.0, 0.0, 0.0],
    "rotation": [0.0, 0.0, 0.0],
    "local_axes": {
      "x": [1, 0, 0],
      "y": [0, 1, 0],
      "z": [0, 0, 1]
    }
  },
  "geometry": {
    "representation": "parametric_extrusion",
    "bbox": {
      "min": [0.0, 0.0, 0.0],
      "max": [8.1, 0.15, 2.8]
    },
    "glb": "aurion_data/projects/prj_001/geometry/el_01JXYZ/model.glb",
    "lods": {
      "lod0": "path_lod0.glb",
      "lod1": "path_lod1.glb",
      "lod2": "path_lod2.glb"
    }
  },
  "parameters": {
    "length": { "value": 8.1, "unit": "m" },
    "thickness": { "value": 0.15, "unit": "m" },
    "height": { "value": 2.8, "unit": "m" },
    "material": { "value": "Masonry Block" },
    "function": { "value": "Exterior" }
  },
  "relationships": {
    "host": null,
    "children": ["el_window_1", "el_door_2"],
    "connected_to": []
  },
  "classification": {
    "sinapi_candidates": [],
    "tags": ["wall", "architecture", "exterior"]
  },
  "provenance": {
    "source": "native",
    "source_file": null,
    "source_ifc_guid": null,
    "created_by_module": "Vesta"
  },
  "state": {
    "editable": true,
    "locked": false,
    "deleted": false
  }
}
```

### Regras do padrão JSON
1. todo elemento precisa ter:
- id
- shared_element_id
- aurion_class
- ifc_class
- geometry
- parameters
- provenance

2. todo elemento federado precisa rastrear:
- source
- source_file
- source_ifc_guid
- created_by_module

3. todo elemento quantificável precisa aceitar:
- sinapi_candidates

4. todo elemento visualizável precisa ter:
- bbox
- glb ou representação equivalente

### Mapeamento básico Aurion ↔ IFC
- Wall → IfcWall
- Door → IfcDoor
- Window → IfcWindow
- Slab → IfcSlab
- Roof → IfcRoof
- Stair → IfcStair
- Ramp → IfcRamp
- Column → IfcColumn
- Beam → IfcBeam
- Footing → IfcFooting
- FlowSegment/Pipe → IfcPipeSegment
- ElectricalFixture → IfcFlowTerminal / IfcElectricalElement
- Furniture → IfcFurniture
- Site/Terrain → IfcSite
- Space → IfcSpace

---

## 6. Checklist de features obrigatórias para lançamento

### A. Núcleo
- [ ] login e permissões
- [ ] gestão de projetos
- [ ] revisão/versionamento
- [ ] multi-tenant
- [ ] logs de auditoria

### B. Kernel BIM
- [ ] geometria paramétrica estável
- [ ] families e types
- [ ] constraints básicos
- [ ] central model
- [ ] diff de revisões

### C. Editor
- [ ] canvas dominante
- [ ] seleção confiável
- [ ] grips
- [ ] snapping
- [ ] inspector contextual
- [ ] undo/redo

### D. Vesta
- [ ] parede real
- [ ] porta em parede
- [ ] janela em parede
- [ ] piso por contorno
- [ ] cobertura por footprint
- [ ] escada/rampa funcional
- [ ] ambientes
- [ ] materiais
- [ ] cortes/fachadas/perspectivas
- [ ] tabelas
- [ ] folhas e plotagem

Revit cobre exatamente esse eixo de maturidade de arquitetura e documentação fileciteturn0file0

### E. Vulcano
- [ ] pilares
- [ ] vigas
- [ ] lajes
- [ ] fundações
- [ ] análise preliminar
- [ ] dimensionamento base
- [ ] detalhamento mínimo
- [ ] importação IFC de arquitetura

Eberick fornece a referência funcional mais próxima para esse fluxo fileciteturn0file1

### F. Jupiter
- [ ] pontos
- [ ] interruptores e tomadas
- [ ] circuitos
- [ ] quadros
- [ ] condutos
- [ ] fiação
- [ ] dimensionamento
- [ ] diagrama unifilar
- [ ] pranchas e relatórios

Lumine cobre esse conjunto como referência funcional direta fileciteturn0file4

### G. Netuno
- [ ] água fria
- [ ] esgoto
- [ ] ventilação
- [ ] pluvial
- [ ] reservatório
- [ ] pressões
- [ ] esquemas
- [ ] listas de materiais
- [ ] pranchas

Hydros cobre esse conjunto como referência funcional direta fileciteturn0file2

### H. Mercurio
- [ ] importar IFC
- [ ] exportar IFC
- [ ] metadados
- [ ] bbox
- [ ] federação
- [ ] clash básico

### I. Saturno
- [ ] quantitativos
- [ ] SINAPI
- [ ] composição de custos
- [ ] totalização
- [ ] custo por disciplina

### J. Flora / Topos / Naiade / Lares / Stadium / Apolo
- [ ] workflows mínimos reais
- [ ] seleção + edição
- [ ] famílias/ativos visuais
- [ ] integração com viewer
- [ ] integração com custo quando aplicável

### K. Minerva / AI
- [ ] assistente técnico
- [ ] busca RAG
- [ ] sugestões de layout
- [ ] explicações contextuais

### L. Federação
- [ ] shared_element_id
- [ ] origem por disciplina
- [ ] clash detection
- [ ] viewer federado
- [ ] rastreabilidade

### M. Catálogo
- [ ] 1000+ assets
- [ ] previews
- [ ] GLB
- [ ] metadados
- [ ] ligação IFC/Aurion
- [ ] candidatos SINAPI

### N. Documentação / saída
- [ ] folhas
- [ ] plotagem
- [ ] tabelas
- [ ] relatórios
- [ ] exportação IFC
- [ ] exportação GLB

### O. SaaS / comercial
- [ ] trial
- [ ] device/session control
- [ ] proteção básica de API
- [ ] admin panel
- [ ] onboarding
- [ ] templates
- [ ] demo comercial

### P. Qualidade
- [ ] testes unitários
- [ ] integração
- [ ] e2e crítico de modelagem
- [ ] benchmark básico
- [ ] monitoramento

---

## 7. Absorção funcional dos concorrentes

### Revit
Absorver:
- navegador do projeto
- propriedades paramétricas
- famílias
- arquitetura completa
- documentação
- estudos solares
- terreno
- tabelas

Base documental fornecida pelo curso anexado fileciteturn0file0

### Eberick
Absorver:
- sequência racional de lançamento estrutural
- leitura de arquitetura IFC
- vínculo entre pavimentos
- processamento e dimensionamento
- relatórios e detalhamento

Base documental fornecida pelo curso anexado fileciteturn0file1

### Hydros
Absorver:
- lógica de rede
- detalhes isométricos
- verificação de pressões
- listas de materiais
- geração de pranchas
- fluxo por pavimentos

Base documental fornecida pelo curso anexado fileciteturn0file2

### Lumine
Absorver:
- lógica de pontos e circuitos
- quadros
- dimensionamento
- diagrama unifilar
- relatórios
- pranchas

Base documental fornecida pelo tutorial anexado fileciteturn0file4

### Promob
Absorver:
- interiores orientados a produto
- módulos configuráveis
- armários, vãos e ergonomia
- biblioteca comercial
- UX de catálogo

Base documental fornecida pelo manual anexado fileciteturn0file3

### Edificius
Absorver:
- UX BIM mais amigável
- integração authoring + visualização + documentação
- apresentação comercial de produto

### Realtime Landscaping Architect
Absorver:
- paint vegetation
- caminhos e áreas externas
- paisagismo visual rápido
- composição externa comercial

---

## 8. Resultado-alvo

O alvo do Aurion deve ser:

> Revit SaaS + AltoQi setorial + Promob para interiores + Edificius para experiência + Realtime Landscaping para outdoor

Em termos práticos:
- authoring real
- federação real
- custos reais
- catálogo real
- UX comercial real

---

## 9. Ordem recomendada de execução técnica

1. Vesta authoring confiável
2. Mercurio + federação IFC
3. Saturno + quantitativos + SINAPI
4. Jupiter e Netuno com workflows completos
5. Vulcano com authoring e análise mínimos
6. Flora/Topos/Naiade/Lares comercializados
7. catálogo Blender 1000+
8. IA, marketplace e SaaS hardening
