# Relatorio de Levantamento do Backend por Modulo Canonico

Gerado em 2026-04-09.

## Escopo e criterio

- Este levantamento foi feito a partir do codigo implementado no backend, nao do material de marketing.
- Considerei como "modulo canonico" principalmente os engines nomeados em `apps/*/engine_*_app.py`, mais a camada transversal de plataforma que os conecta.
- Quando havia divergencia entre README/docs antigos e o codigo atual, priorizei o comportamento efetivamente implementado e coberto por testes.

## Arquivos-base consultados

- `apps/vesta/engine_vesta_app.py`
- `apps/mercurio/engine_mercurio_app.py`
- `apps/topos/engine_topos_app.py`
- `apps/topos/tile_provider.py`
- `apps/topos/terrain_provider.py`
- `apps/topos/osm_provider.py`
- `apps/topos/site_orientation.py`
- `apps/saturno/engine_saturno_app.py`
- `apps/minerva/engine_minerva_app.py`
- `apps/netuno/engine_netuno_app.py`
- `apps/jupiter/engine_jupiter_app.py`
- `apps/vulcano/engine_vulcano_app.py`
- `apps/naiade/engine_naiade_app.py`
- `apps/flora/engine_flora_app.py`
- `apps/lares/engine_lares_app.py`
- `apps/stadium/engine_stadium_app.py`
- `apps/apolo/engine_apolo_app.py`
- `apps/athena/engine_athena_app.py`
- `apps/hephaestus/engine_hephaestus_app.py`
- `apps/poseidon/engine_poseidon_app.py`
- `apps/apollo/engine_apollo_app.py`
- `apps/atlas/engine_atlas_app.py`
- `apps/chronos/engine_chronos_app.py`
- `apps/hermes/engine_hermes_app.py`
- `apps/gaia/engine_gaia_app.py`
- `apps/orchestrator/orchestrator_app.py`
- `apps/backend_orchestrator/app.py`
- `apps/core/core_app.py`
- `apps/kernel/endpoints_parametric.py`
- `apps/licensing/licensing_contracts.py`
- `apps/knowledge/contracts.py`
- Testes em `tests/unit`, `tests/integration` e `tests/test_*`

## Resumo executivo

O backend atual esta organizado em tres camadas praticas:

1. Motores canonicamente nomeados, com responsabilidade de dominio.
2. Scaffolds/prototipos, que ja expõem contrato de jobs e artefatos mas ainda sem logica de negocio profunda.
3. Plataforma transversal, que faz orquestracao, revisoes, federacao, colaboracao, licenciamento e kernel parametrico.

Os modulos mais maduros hoje sao `Vesta`, `Mercurio`, `Topos`, `Saturno`, `Netuno`, `Jupiter`, `Vulcano`, `Naiade`, `Flora`, `Lares`, `Stadium` e `Apolo`.

## 1. Motores canonicos de dominio

### Vesta

- Papel: autoring BIM arquitetonico e editor principal da cena.
- O que faz hoje:
  - desenha e edita paredes, portas, janelas, lajes, coberturas, escadas e rampas;
  - cria niveis, familias, fases, grids, rooms, guides, linhas de referencia e imagens de fundo;
  - transforma sketch 2D em elementos BIM;
  - gera massa conceitual e converte massa em paredes/lajes/zonas;
  - calcula quantidades da cena, exporta IFC e gera documentacao;
  - faz snapping, transformacoes, handles/grips, propagacao de hosted elements e solver/constraints;
  - publica/carrega disciplina por revisao e abre cena a partir do Mercurio.
- Evidencias principais:
  - `apps/vesta/engine_vesta_app.py`
  - `tests/unit/test_vesta_sprint82_authoring.py`
  - `tests/unit/test_vesta_massing_lifecycle.py`
  - `tests/unit/test_vesta_parametric_hosting.py`
  - `tests/unit/test_vesta_stairs.py`
  - `tests/test_vesta_quantities.py`

### Mercurio

- Papel: gateway de interoperabilidade e ingestao de referencias/modelos.
- O que faz hoje:
  - importa IFC;
  - importa referencias `DWG`, `DXF`, `DWF`, `SKP` e `RVT` como base bloqueada para overlay;
  - gera manifesto com contagem de entidades, bbox, perfil de importacao e readiness de edicao;
  - converte importacoes para `GLB` proxy enriquecido;
  - publica/carrega delta de disciplina para projeto central;
  - entrega handoff para o Vesta abrir a cena e promover proxies.
- Evidencias principais:
  - `apps/mercurio/engine_mercurio_app.py`
  - `tests/unit/test_mercurio_ifc_flow.py`
  - `tests/integration/test_mercurio_viewer_integration.py`

### Topos

- Papel: contexto territorial, terreno e orientacao solar do sitio.
- O que faz hoje:
  - consulta contexto OSM;
  - baixa map tiles de `Bing` e `Google` com fallback resiliente;
  - baixa dados `SRTM` e gera terreno/MDT em malha triangulada, com fallback procedural;
  - detecta ambiente/contexto do sitio;
  - calcula norte verdadeiro, eixo de fachada, preview de sombra e relatorio solar;
  - cadastra/edita terreno e planos de escavacao.
- Evidencias principais:
  - `apps/topos/engine_topos_app.py`
  - `apps/topos/tile_provider.py`
  - `apps/topos/terrain_provider.py`
  - `apps/topos/osm_provider.py`
  - `apps/topos/site_orientation.py`
  - `tests/unit/test_topos_terrain.py`
  - `tests/unit/test_topos_resilience.py`

### Saturno

- Papel: orcamento 5D e integracao SINAPI.
- O que faz hoje:
  - mantem pricebook/catalogo de custos;
  - ingere SINAPI e expõe meses, UFs, regioes, item, preco e busca textual;
  - consulta composicoes e breakdown de composições;
  - mapeia familias e cobertura SINAPI por tipo/familia;
  - estima custo por cena, por IFC, por cena Vesta e por projeto;
  - gera snapshots de orcamento e publica/carrega revisao da disciplina.
- Evidencias principais:
  - `apps/saturno/engine_saturno_app.py`
  - `tests/unit/test_saturno_budget_flow.py`
  - `tests/test_saturno_cost_compute_api.py`
  - `tests/test_saturno_budget_estimate.py`
  - `tests/test_saturno_budget_estimate_compositions.py`
  - `tests/test_saturno_from_vesta_contract.py`

### Minerva

- Papel: camada AI operacional do backend atual.
- O que faz hoje:
  - recebe jobs `ai_review`;
  - consolida snapshot/import manifest/scene summary;
  - gera proposta de projeto e layout otimizado usando `apps.ai.project_generator` e `apps.ai.layout_optimizer`;
  - devolve issues, suggestions, warnings e highlights para revisao tecnica.
- Observacao importante:
  - no codigo atual lido, o engine nao expõe endpoint RAG dedicado; ele esta mais focado em review/orientacao AI por job.
- Evidencias principais:
  - `apps/minerva/engine_minerva_app.py`
  - `tests/test_ai_layout.py`
  - `tests/test_project_generator.py`

### Netuno

- Papel: hidraulica predial.
- O que faz hoje:
  - CRUD de tubos, reservatorios, bombas e conexoes;
  - alias em portugues (`tubulacoes`, `reservatorios`, `bombas`, `conexoes`);
  - resumo hidraulico com comprimento de tubulacao e capacidade acumulada;
  - integracao com features de agua.
- Evidencias principais:
  - `apps/netuno/engine_netuno_app.py`
  - `tests/unit/test_netuno_hydraulic.py`

### Jupiter

- Papel: eletrica predial.
- O que faz hoje:
  - CRUD de conduits/eletrodutos, cabos, quadros, tomadas, luminarias e SPDA;
  - resumo eletrico com potencia instalada;
  - integracao com areas de agua do Naiade.
- Evidencias principais:
  - `apps/jupiter/engine_jupiter_app.py`
  - `tests/unit/test_jupiter_electrical.py`

### Vulcano

- Papel: disciplina estrutural.
- O que faz hoje:
  - CRUD de pilares/colunas, vigas e fundacoes;
  - resumo estrutural com volume total;
  - endpoint de integracao com geometria do Vesta.
- Evidencias principais:
  - `apps/vulcano/engine_vulcano_app.py`
  - `tests/unit/test_vulcano_structural.py`

### Naiade

- Papel: agua de lazer e espelhos d'agua.
- O que faz hoje:
  - CRUD de piscinas, spas e water-features;
  - lista lagos;
  - resume volumes de agua;
  - cria hooks de integracao com `Netuno`, `Jupiter` e `Saturno`.
- Evidencias principais:
  - `apps/naiade/engine_naiade_app.py`
  - `tests/unit/test_naiade_water_features.py`

### Apolo

- Papel: solar fotovoltaico.
- O que faz hoje:
  - CRUD de sistemas solares;
  - adiciona/lista paineis e inversores;
  - calcula topologia eletrica do sistema;
  - calcula eficiencia global;
  - simula geracao anual;
  - mantem `cost_link` para orcamento em Saturno.
- Evidencias principais:
  - `apps/apolo/engine_apolo_app.py`
  - `tests/unit/test_apolo_solar.py`
  - `tests/integration/test_lares_apolo_stadium_flow.py`

### Flora

- Papel: paisagismo.
- O que faz hoje:
  - CRUD de plantas, irrigacao, elementos de terreno, zonas, hardscape e mobiliario externo;
  - mantem banco de plantas;
  - armazena vinculos `sinapi_code` para composicao/orcamento.
- Evidencias principais:
  - `apps/flora/engine_flora_app.py`
  - `tests/unit/test_flora_landscape.py`
  - `tests/integration/test_topos_urban_flora_flow.py`

### Lares

- Papel: interiores.
- O que faz hoje:
  - CRUD de mobiliario;
  - registra analises ergonomicas;
  - persiste layouts;
  - gera `layout-context` para consumo do frontend/modulo interior.
- Evidencias principais:
  - `apps/lares/engine_lares_app.py`
  - `tests/unit/test_lares_interior.py`
  - `tests/integration/test_lares_apolo_stadium_flow.py`

### Stadium

- Papel: equipamentos esportivos e arenas leves.
- O que faz hoje:
  - CRUD de quadras, equipamentos esportivos, iluminacao, support-zones e outdoor-assets.
- Evidencias principais:
  - `apps/stadium/engine_stadium_app.py`
  - `tests/unit/test_stadium_sports.py`
  - `tests/integration/test_lares_apolo_stadium_flow.py`

## 2. Motores presentes, mas ainda como scaffold/prototipo

### Athena

- Intencao declarada no codigo: AI design optimization/generation.
- Implementacao atual: `health`, `capabilities`, `jobs/submit`, `jobs/{id}`, `jobs/queue`, `artifacts/{filename}`.
- Leitura pratica: existe contrato de job e artefato, mas ainda sem dominio tao detalhado quanto Vesta/Topos/Saturno.
- Evidencia: `apps/athena/engine_athena_app.py`

### Hephaestus

- Intencao declarada no codigo: detailing/documentacao construtiva.
- Implementacao atual: scaffold de job + artefatos.
- Evidencia: `apps/hephaestus/engine_hephaestus_app.py`

### Poseidon

- Intencao declarada no codigo: analise/simulacao estrutural.
- Implementacao atual: scaffold de job + artefatos.
- Evidencia: `apps/poseidon/engine_poseidon_app.py`

### Apollo

- Intencao declarada no codigo: rendering/visualizacao.
- Implementacao atual: scaffold de job + artefatos.
- Evidencia: `apps/apollo/engine_apollo_app.py`

### Atlas, Chronos, Hermes e Gaia

- Implementacao atual comum: shells leves com `health`, `capabilities`, `jobs/submit`, `jobs/{id}`, `jobs/queue` e `artifacts/{filename}`.
- Leitura pratica: hoje funcionam mais como modulos-base padronizados do que como engines com regra de negocio diferenciada.
- Evidencias:
  - `apps/atlas/engine_atlas_app.py`
  - `apps/chronos/engine_chronos_app.py`
  - `apps/hermes/engine_hermes_app.py`
  - `apps/gaia/engine_gaia_app.py`

## 3. Camada transversal de plataforma backend

### Orchestrator / Backend Orchestrator

- Papel: gateway, registry e federacao do sistema.
- O que faz hoje:
  - health, readiness, integrity e metricas basicas;
  - registry/health de engines;
  - CRUD de projetos e revisoes;
  - federacao, publish/load por disciplina e export IFC;
  - jobs centralizados;
  - plugins `list/install/execute`;
  - simulacao urbana de city model, urban metrics e energy district;
  - proxy/ferramentas de Mercurio.
- Observacao:
  - existem dois entrypoints muito parecidos: `apps/orchestrator/orchestrator_app.py` e `apps/backend_orchestrator/app.py`.

### Core

- Papel: contratos unificados da plataforma BIM.
- O que faz hoje:
  - colaboracao de projeto, sessoes e locks;
  - coordenacao/clash review;
  - analises por disciplina;
  - reviews/comentarios/aprovacoes;
  - contratos de revisao para eletrica, hidraulica, estrutural e interiores;
  - pacote de documentacao, templates e matriz ABNT/compliance;
  - resumo de propagacao entre disciplinas.
- Evidencias:
  - `apps/core/core_app.py`
  - `apps/core/revision_discipline_contracts.py`
  - `apps/core/collaboration_contracts.py`
  - `apps/core/coordination_contracts.py`

### Kernel parametrico

- Papel: camada generica de elementos parametrizados e editor.
- O que faz hoje:
  - CRUD de elementos parametrizados por projeto;
  - solver de restricoes;
  - quantidades automaticas;
  - consulta/validacao por disciplina;
  - endpoints de editor para create/update/delete, handles, history, undo e redo.
- Evidencia:
  - `apps/kernel/endpoints_parametric.py`

### Licensing e Billing

- Papel: controle comercial e de entitlement.
- O que faz hoje:
  - status de licenca;
  - trial;
  - update de plano;
  - sessao/licensing validation;
  - checkout, criacao/cancelamento de subscription;
  - webhooks Asaas.
- Evidencia:
  - `apps/licensing/licensing_contracts.py`

### Knowledge

- Papel: camada simples de conhecimento/presets.
- O que faz hoje:
  - `knowledge/summary`
  - `knowledge/presets`
- Evidencia:
  - `apps/knowledge/contracts.py`

## 4. Achados arquiteturais importantes

- `Topos` e nao `Gaia` e o modulo realmente implementado para mapas, OSM, tiles e terreno/MDT no estado atual do codigo.
- O MEP esta desmembrado: `Netuno` cuida da hidraulica, `Jupiter` da eletrica, `Vulcano` da estrutura, `Lares` do interior e `Naiade` da agua de lazer.
- `Apolo` e `Apollo` coexistem:
  - `Apolo` = fotovoltaico implementado;
  - `Apollo` = scaffold de rendering.
- `Minerva` esta operacional como job de review AI, mas o endpoint RAG citado em docs antigas nao apareceu no engine atual lido.
- `Atlas`, `Chronos`, `Hermes` e `Gaia` ainda estao mais proximos de modulos-base do que de engines especialistas.
- Ha duplicidade funcional de gateway entre `apps/orchestrator/orchestrator_app.py` e `apps/backend_orchestrator/app.py`.

## 5. Leitura final por maturidade

### Alta maturidade funcional no backend

- `Vesta`
- `Mercurio`
- `Topos`
- `Saturno`
- `Netuno`
- `Jupiter`
- `Vulcano`
- `Naiade`
- `Flora`
- `Lares`
- `Stadium`
- `Apolo`

### Maturidade intermediaria

- `Minerva`
- `Core`
- `Kernel`
- `Orchestrator`

### Mais proximo de scaffold/prototipo

- `Athena`
- `Hephaestus`
- `Poseidon`
- `Apollo`
- `Atlas`
- `Chronos`
- `Hermes`
- `Gaia`

## Conclusao

Se eu tivesse que resumir o backend canonico em uma frase por motor hoje, ficaria assim:

- `Vesta` modela e edita o BIM arquitetonico.
- `Mercurio` importa referencias/modelos e prepara interoperabilidade.
- `Topos` baixa mapas, consulta contexto, gera terreno/MDT e orientacao solar.
- `Saturno` transforma cena em custo/SINAPI.
- `Minerva` revisa a cena com IA e propõe ajustes.
- `Netuno` desenha a hidraulica.
- `Jupiter` desenha a eletrica.
- `Vulcano` modela a estrutura.
- `Naiade` modela piscinas, spas e espelhos d'agua conectados a MEP/custos.
- `Flora` cuida do paisagismo.
- `Lares` cuida do interior.
- `Stadium` cuida de quadras e equipamentos esportivos.
- `Apolo` cuida do fotovoltaico.

