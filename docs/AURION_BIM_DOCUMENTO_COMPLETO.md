# Aurion BIM - Documento Completo do Produto

Atualizado em: 2026-04-16

## Nota de leitura

Este documento descreve o Aurion BIM a partir do estado mais recente confirmado do repositorio, do codigo vivo e das validacoes mais novas. Ele nao assume como verdade automatica claims antigos de "100% completo" ou documentos que ficaram para tras em relacao ao frontend, ao runtime desktop e ao grau real de productization.

Em termos praticos, este texto descreve:

- o que o Aurion BIM e
- como ele funciona
- quais modulos compoem o produto
- qual e a arquitetura atual
- quais fluxos ja estao materialmente operacionais
- qual e o estado atual do produto

## 1. O que e o Aurion BIM

Aurion BIM e uma plataforma BIM integrada, modular e orientada a produto, desenhada para reunir em uma mesma suite:

- modelagem arquitetonica
- disciplinas tecnicas
- custo e orcamento 5D
- importacao, federacao e interoperabilidade IFC
- assistencia por IA
- runtime local em modo workstation/desktop

O Aurion nao e apenas um editor de elementos BIM. A proposta do sistema e conectar authoring, leitura tecnica, custo, entrega e operacao em um fluxo continuo, com um shell unico de trabalho, catalogo compartilhado, contexto de revisao e superfices de handoff entre modulos.

No estado atual confirmado, o eixo mais forte do produto e:

`Product Hub -> Projeto -> Vesta -> modulo tecnico -> Saturno -> Mercurio`

## 2. Problema que o produto resolve

O Aurion BIM tenta resolver um problema recorrente em stacks BIM fragmentadas: a separacao entre modelagem, disciplina tecnica, custo, interoperabilidade e apoio operacional.

Em vez de tratar cada etapa como uma ferramenta isolada, o Aurion organiza o trabalho em torno de:

- um projeto com revisoes
- um shell compartilhado de trabalho
- um catalogo unificado
- modulos especializados por dominio
- handoffs explicitos entre modelagem, analise, custo e entrega

Isso faz com que o produto funcione mais como uma suite coordenada do que como um conjunto de engines soltas.

## 3. Como a experiencia do produto e organizada

### 3.1 Product Hub

O Product Hub e a superficie inicial do produto. Ele concentra:

- criacao de projeto
- templates
- demos guiadas
- estado comercial/licenciamento
- navegacao principal para os modulos

No fluxo atual, o Hub e o ponto de partida recomendado para qualquer sessao, inclusive first run.

### 3.2 BIM Workstation Shell

O shell principal do Aurion e uma workstation compartilhada, com linguagem mais proxima de uma bancada BIM unificada do que de um conjunto de paginas isoladas.

Esse shell e composto por:

- Header
  - projeto ativo
  - revisao
  - ferramenta
  - modo
  - view e escala
- Ribbon
  - comandos canonicos por modulo
- Sidebar / Project Browser
  - vistas
  - familias
  - revisoes
  - folhas
  - sinais de publicacao/federacao
- Workspace central
  - canvas 2D
  - visualizacao 3D
  - cortes
  - elevacoes
  - superfices especializadas por modulo
- Inspector / Properties
  - instancia
  - tipo
  - metadados
  - standards
  - custo
  - contexto tecnico
- HUD / Status strip
  - snap
  - selecao
  - warnings
  - estado do workspace

Uma decisao importante do produto e que ribbon e inspector compartilham o mesmo caminho de comandos, reduzindo forks de comportamento entre o painel principal e a edicao contextual.

### 3.3 Catalog-first experience

O catalogo hoje nao e apenas uma biblioteca lateral. Ele se tornou um ponto de entrada pratico para modelagem e configuracao do trabalho.

No estado atual confirmado, o catalogo oferece:

- busca e filtros
- contexto por modulo
- favoritos e recentes em `localStorage`
- selecao automatica do tipo mais provavel
- key specs por item
- armamento automatico da ferramenta correspondente

Isso empurra o produto para um comportamento mais guiado e menos "tela vazia".

### 3.4 Minerva como camada de orientacao

Minerva e a face publica mais util da camada AI no produto atual. Em vez de ser apenas um chat generico, ela passou a operar como painel de orientacao contextual:

- interpreta findings reais do workspace
- explica impacto
- sugere proximo passo
- dispara CTAs ligados a acoes reais do sistema

Na pratica, Minerva ajuda a reduzir ambiguidade durante modelagem, validacao e custo.

### 3.5 Desktop local e launcher

Aurion tambem opera como workstation local. Em vez de criar uma segunda aplicacao em Electron ou Tauri, a arquitetura atual usa:

- frontend web atual
- backend local
- build estatico
- wrapper controlado por navegador em modo app
- launcher local

Essa abordagem preserva a arquitetura browser-first e reduz risco de divergencia entre "web app" e "desktop app".

## 4. Arquitetura atual

## 4.1 Frontend

O frontend atual e uma aplicacao React/Vite baseada em:

- React 18
- TypeScript
- Vite
- Three.js
- Zustand
- TanStack React Query
- Vitest
- Playwright

Isso confirma que a camada atual de interface nao e mais o frontend Gradio citado em materiais antigos.

## 4.2 Backend

O backend atual e organizado em apps FastAPI modulares. Ha uma camada de orquestracao e varias apps especializadas.

As funcoes centrais do backend incluem:

- gateway e roteamento canonico
- projetos e revisoes
- catalogo
- contratos de colaboracao, review e coordenacao
- IFC
- licenciamento e billing
- surfaces administrativas
- engines especializadas por modulo

## 4.3 Engines e apps especializadas

A arquitetura e composta por modulos de produto, modulos de plataforma, aliases legados e engines internas/operacionais.

### Modulos de produto

- Vesta
- Vulcano
- Netuno
- Jupiter
- Lares
- Naiade
- Topos
- Flora
- Stadium
- Apolo
- Saturno
- Mercurio
- Catalog

### Modulos de plataforma

- Core
- Kernel BIM
- Editor
- Orchestrator
- IFC
- Knowledge
- Urban
- Plugins
- AI

### Aliases legados mantidos por compatibilidade

- `structural` -> `vulcano`
- `hydraulic` -> `netuno`
- `electrical` -> `jupiter`
- `interior` -> `lares`

### Engines internas ou de suporte

- Atlas
- Chronos
- Hermes
- Gaia
- Athena
- Minerva
- Apollo
- Poseidon
- Hephaestus

## 4.4 Runtime local

O runtime local usa alguns entrypoints principais:

- `run_aurion.cmd`
- `run_aurion_full.cmd`
- `run_aurion_desktop.cmd`
- `scripts/run_local_saas.ps1`
- `tools/desktop_runtime/launcher.py`

Os modos principais sao:

- `safe`
  - perfil mais controlado para workstation local
- `full`
  - stack mais profunda para validacoes e cobertura maior
- `desktop`
  - fluxo comercial local via wrapper de navegador

## 4.5 Dados, logs e artefatos

O sistema usa artefatos locais, catalogos e estados persistidos no workspace.

As principais familias de dados sao:

- `aurion_data/`
  - dados operacionais
  - scenes
  - jobs
  - eventos
  - base SINAPI
- `catalog/`
  - ativos e manifests do catalogo
- `logs/`
  - runtime
  - desktop launcher
  - updates
- `out/`
  - bundles
  - smoke installs
  - build artifacts
- `installer/`
  - binarios e setup

## 5. Conceitos centrais do dominio

Para entender o Aurion BIM, alguns conceitos se repetem em varios modulos:

### Projeto

Unidade principal de trabalho. E o container para revisoes, handoffs, licenciamento de uso e fluxos do workspace.

### Revisao

Estado publicado ou estruturado de um projeto. Revisao e o elemento que conecta modelagem, analise, colaboracao e federacao.

### Publish / Federation

Publicar nao significa apenas salvar. Significa consolidar um estado para ser consumido por outras superficies, especialmente Saturno e Mercurio.

### Family / Type / Catalog item

O produto trabalha com:

- familias
- tipos
- itens de catalogo
- metadados de standards
- custo
- compatibilidade IFC

### Scene / Snapshot

Varios modulos operam sobre scenes ou snapshots revision-aware. Isso permite leitura contextual e handoff mais consistente.

### Job / Artifact

Algumas engines e camadas internas operam com jobs e artifacts:

- submit
- queue
- status
- output

Isso e importante para processamento pesado, integracao e observabilidade.

### Licensing / Billing

O produto possui camada de licenciamento e cobranca. Hoje ela separa claramente:

- `dev`
- `trial`
- `commercial`

e conecta isso a uma camada de billing orientada a assinatura.

## 6. Modulos do Aurion BIM

## 6.1 Entrada, governanca e plataforma

| Modulo | Papel no produto | Estado atual resumido |
| --- | --- | --- |
| Hub | Entrada comercial, criacao de projeto, demos, planos e navegao principal | Forte como entrada do produto |
| Core | Projetos, revisoes, colaboracao, review, coordenacao, compliance e readiness | Operacional e central |
| Admin | Painel administrativo e endpoints agregadores do sistema | Base funcional presente, UX administrativa ainda nao e foco principal |
| Onboarding | Wizard de first run e entrada guiada | Superficie existe, mas validacao com usuario sem explicacao ainda esta pendente |
| Marketplace / Plugins | Surface comercial de extensoes e marketplace | Existe como shell e simulacao de install/execute; runtime pleno de extensoes ainda nao e o foco |
| Kernel BIM | Families, constraints, solver e vocabulario parametrico | Camada compartilhada de base |
| Editor | Handles, interacao, previsibilidade de authoring e viewer editing | Base forte para o shell atual |
| Catalog | Registro unificado de familias, ativos, presets e metadados | Tornou-se ponto de entrada de modelagem |
| AI | Camada plataforma para assistencia e analise | Credivel, mas precisa continuar project-bound |
| Urban | Contexto territorial e analise urbana apoiada por Gaia/Hermes | Estrategico, ainda mais leve que modulos principais |

## 6.2 Modulos fortes de produto

### Vesta

Vesta e a ancora mais forte do Aurion BIM no estado atual.

Papel:

- modelagem arquitetonica
- canvas 2D
- views, sections e elevations
- pisos, paredes, aberturas, coberturas, rooms
- publish/load
- documentacao
- federacao

Capacidades confirmadas no estado atual:

- authoring de paredes, portas, janelas, slabs, roofs, rooms, stairs e ramps
- `vesta/scene/quantities`
- publicacao por projeto
- ligacao com Saturno e Mercurio
- persistencia de metadados de familia/catalogo

Estado atual:

- modulo mais forte em authoring e readiness comercial
- ainda faltam editor de familias mais profundo e detailing arquitetonico mais amplo

### Saturno

Saturno e a superficie de custo, composicao e orcamento 5D.

Papel:

- estimativa de custo
- integracao com SINAPI
- composicoes
- visibilidade de fallback de precos
- fechamento comercial do fluxo

Capacidades confirmadas:

- ingestao SINAPI para SQLite
- endpoints de status, reload e busca
- `budget/estimate`
- `cost/compute`
- ligacao com quantitativos de Vesta

Estado atual:

- forte como engine de custo
- ainda precisa expor melhor proveniencia e rastreabilidade cross-module

### Mercurio

Mercurio e a camada de interoperabilidade, federacao e entrega.

Papel:

- importacao IFC
- manifests
- bridge de abertura em Vesta
- resumos de interoperabilidade
- exportacao/federacao

Capacidades confirmadas:

- import IFC
- manifestos
- bridge open-to-Vesta
- export path validado no fluxo browser/desktop

Estado atual:

- forte como fechamento tecnico
- ainda precisa subir fidelidade IFC e um gestor de exportacao mais rico

## 6.3 Modulos tecnicos revision-aware

### Vulcano

Camada estrutural do produto.

Papel:

- referencia estrutural
- grids, pilares, vigas, fundacoes
- precheck e leitura de continuidade
- resumo tecnico

Estado atual:

- backend forte
- frontend medio
- precisa de leitura tecnica mais explicita no shell

### Jupiter

Camada eletrica do produto.

Papel:

- pontos
- circuitos
- quadros
- conduites
- dimensionamento e warnings

Estado atual:

- backend forte
- workspace revision-aware real
- ainda pede embalagem melhor de paineis, circuitos e review

### Netuno

Camada hidraulica do produto.

Papel:

- redes
- tubos
- trechos
- reservatorios
- fixtures
- leitura de pressao e logica vertical

Estado atual:

- backend forte
- precisa tornar mais visiveis pressao, fixtures e referencias arquitetonicas

### Lares

Camada de interiores do produto.

Papel:

- layout por ambiente
- marcenaria
- mobiliario
- acabamentos
- leitura comercial de interiores

Estado atual:

- real e utilizavel
- ainda menos profundo que o Vesta
- precisa de maior riqueza em familias, acabamentos e browser dedicado

## 6.4 Modulos de contexto, outdoor e especializacao

### Topos

Terreno, topografia e escavacao.

Capacidades centrais:

- terreno
- import de terreno
- contexto OSM
- escavacao
- deteccao de ambiente

### Flora

Paisagismo e vegetacao.

Capacidades centrais:

- plantas
- banco de especies
- irrigacao
- relacao com terreno

### Naiade

Piscinas, areas molhadas, decks e sistemas relacionados.

### Stadium

Quadras, apoio esportivo, equipamentos e iluminacao.

### Apolo

Camada solar/fotovoltaica.

Papel:

- sistemas
- paineis
- topologia
- ligacao com cobertura, eficiencia e Saturno

Estado geral desses modulos:

- existem como superficies reais
- compartilham shell, ribbon e inspector
- ainda precisam de productization mais forte que Vesta/Saturno/Mercurio

## 6.5 Camada AI e engines de apoio

### Minerva

Minerva e a principal face assistiva do Aurion.

Faz hoje:

- hints contextuais
- review assistido
- explicacao de issue
- sugestao de proximo passo
- CTA ligado a acoes reais

Limite atual:

- ainda depende da riqueza do estado publicado por cada modulo
- Vesta e Saturno estao mais maduros que Mercurio, Flora, Topos e Apolo nesse aspecto

### Athena

Athena e uma engine AI complementar, mais analitica e menos exposta como produto principal.

### Atlas

Fila operacional e visibilidade de jobs.

### Chronos

Visibilidade de timeline e dependencia operacional.

### Hermes

Mensageria, eventos e handoffs internos.

### Gaia

Proveniencia geografica e contexto territorial.

### Hephaestus

Processamento pesado e artifacts.

Essas camadas sao reais, mas grande parte delas ainda tem posicionamento mais de suporte ou plataforma do que de modulo comercial principal.

## 7. Capacidades transversais do sistema

## 7.1 Projetos, revisoes, colaboracao e coordenacao

O Core do sistema ja expone contratos para:

- projetos
- revisoes
- colaboracao
- review
- coordenacao de clashes

Capacidades confirmadas:

- `projects`
- `reviews`
- `collaboration`
- `coordination`

Isso mostra que o produto nao opera apenas como editor individual; ele ja tem fundacoes para trabalho revision-aware e leitura compartilhada.

## 7.2 Catalogo unificado

O catalogo e hoje uma das camadas mais importantes do Aurion. Ele funciona como:

- biblioteca de familias e ativos
- registro de metadados tecnicos
- surface de busca
- ponte entre contexto de modulo e ferramenta armada

Tambem ha sinais de evolucao para:

- registry versionavel
- preview assets
- source_type
- vinculos com standards e custo

## 7.3 IFC e interoperabilidade

Aurion possui base real para:

- import IFC
- persistencia de manifest
- contagem de elementos importados
- bridge de abertura em Vesta
- exportacao/federacao por Mercurio

Essa camada existe e ja foi validada em fluxos reais, embora a fidelidade total ainda nao seja tratada como "fechada".

## 7.4 Custo, SINAPI e camada comercial

Aurion conecta modelagem e custo por meio de:

- quantitativos do Vesta
- orcamento em Saturno
- lookup e busca SINAPI
- composicoes e fallback de preco

Tambem possui camadas comerciais e de licenciamento:

- `licensing/status`
- trial
- session validation
- billing
- assinatura com fluxo orientado a Asaas

Os modos consolidados de licenca hoje sao:

- `dev`
- `trial`
- `commercial`

## 7.5 Admin

Existe base administrativa para:

- saude do sistema
- lista de engines
- lista de projetos
- metricas basicas
- audit logs
- backup e restore

Hoje essa camada existe mais como fundamento operacional do que como "suite administrativa premium".

## 7.6 Onboarding

O produto ja tem superficie de onboarding e first run:

- CTA de primeiro projeto
- wizard inicial
- relacao com Product Hub
- first-run state no launcher

O gap principal aqui nao e "existencia do onboarding", e sim a ausencia de validacao final com usuario sem explicacao.

## 7.7 Marketplace e Plugins

Existe hoje:

- shell de marketplace
- listagem de plugins
- install/execute em contratos HTTP
- fallback seguro

O proprio produto trata como limite atual:

- nao prometer runtime pleno de extensao assinada/sandboxed alem do que esta realmente exposto

## 7.8 Knowledge e materiais

Ha camadas especificas para:

- `knowledge/summary`
- presets e regras
- `ai/materials/library`

Isso indica que o produto nao trabalha apenas com geometria e endpoints isolados; ele tambem acumula uma camada de conhecimento e presets reutilizaveis.

## 8. Fluxos principais do Aurion BIM

## 8.1 Fluxo principal de produto

O fluxo principal hoje pode ser resumido assim:

1. Abrir o Product Hub
2. Criar o projeto
3. Entrar no Vesta
4. Escolher familia/tipo pelo catalogo
5. Modelar
6. Trocar para modulo tecnico quando necessario
7. Levar findings e custo para Saturno
8. Fechar entrega/federacao em Mercurio

Esse fluxo ja possui evidencia de validacao em runtime local e desktop.

## 8.2 Fluxo arquitetonico

Vesta concentra:

- paredes
- aberturas
- pisos
- coberturas
- rooms
- stairs
- ramps
- documentacao
- publish

## 8.3 Fluxo tecnico

Depois do authoring arquitetonico, o produto pode seguir para:

- Vulcano
- Jupiter
- Netuno
- Lares
- Topos
- Flora
- Naiade
- Stadium
- Apolo

Nem todos esses modulos estao no mesmo nivel de productization, mas todos ja aparecem no shell atual como superficies reais.

## 8.4 Fluxo de custo

Vesta gera quantitativos.

Saturno:

- consome cena ou revision context
- busca custo
- interpreta falta de geometria
- interpreta falta de preco
- produz fechamento orcamentario

## 8.5 Fluxo de importacao e entrega

Mercurio:

- importa IFC
- gera manifest
- ajuda a abrir ou reinterpretar contexto para o Vesta
- fecha exportacao/federacao

## 8.6 Fluxo assistido por IA

Minerva observa o estado do modulo atual e tenta responder perguntas operacionais como:

- o que falta para esse modelo fazer sentido
- qual o proximo passo
- por que a disciplina ainda nao esta consistente
- por que o custo ainda nao fechou

## 8.7 Fluxo desktop local

O fluxo local recomendado hoje e:

1. instalar
2. configurar
3. lancar
4. abrir o Hub
5. usar `Criar primeiro projeto`
6. seguir modelagem
7. consultar `desktop_launcher.latest.json` em caso de duvida

## 9. Interfaces e contratos principais

Sem listar todas as rotas do sistema, as interfaces mais relevantes hoje incluem:

### Sistema e plataforma

- `/health`
- `/registry`
- `/system/modules`
- `/admin/system/health`
- `/admin/engines`
- `/admin/projects`

### Projetos e colaboracao

- `/projects`
- `/projects/{project_id}/reviews`
- `/projects/{project_id}/collaboration`
- `/projects/{project_id}/revisions/{revision_id}/coordination/run`

### Modelagem, catalogo e IFC

- `/vesta/*`
- `/catalog/items`
- `/projects/{project_id}/revisions/{revision_id}/ifc/import`
- `/mercurio/*`

### Custo, licenciamento e billing

- `/saturno/*`
- `/licensing/status`
- `/licensing/trial/start`
- `/billing/checkout/session`
- `/billing/subscriptions/current`

### AI e conhecimento

- `/knowledge/summary`
- `/ai/materials/library`
- `/minerva/*`

## 10. Estrutura principal do repositorio

| Caminho | Papel |
| --- | --- |
| `apps/` | backend modular, contracts, orchestrator, core e engines |
| `frontend/` | app React/Vite/TypeScript do shell e dos modulos |
| `aurion_data/` | dados locais, jobs, eventos, scenes, SINAPI e runtime state |
| `catalog/` | ativos e manifests do catalogo |
| `docs/` | manuais, arquitetura, relatorios de sprint e guias |
| `scripts/` | entrypoints de runtime, update e operacao |
| `tools/` | utilitarios, quality gates, desktop runtime e pipelines |
| `tests/` | unit, integration, e2e e slices especificas |
| `installer/` | setup e binarios desktop |
| `logs/` | readiness, runtime e update logs |

## 11. Validacao e qualidade

O Aurion possui uma cultura forte de validacao por:

- `compileall`
- `pytest`
- `vitest`
- e2e browser
- smoke install
- launcher headless

Pontos importantes do estado atual confirmado:

- Sprint 82 recuperou o full pytest daquela rodada para `533 passed`, `14 skipped`, `0 failed`
- Sprint 90 validou `540 passed`, `15 skipped`, build frontend, Vitest, launcher desktop e fluxo principal em desktop runtime
- Sprint 93 manteve build e slices de teste aprovadas, mas o `pytest -q` completo excedeu a janela local da rodada

Ou seja: ha uma base real de testes, mas a prova final de suite completa repetivel em ambiente isolado ainda segue como pendencia.

## 12. Estado atual do produto

## 12.1 O que esta mais forte hoje

- Vesta
- Saturno
- Mercurio
- shell compartilhado da workstation
- runtime local desktop/browser-first
- catalog-first experience
- Minerva mais acionavel

## 12.2 O que existe, mas ainda precisa de productization

- Vulcano
- Jupiter
- Netuno
- Lares
- Flora
- Topos
- Naiade
- Stadium
- Apolo
- camadas operacionais como Atlas, Chronos, Hermes, Gaia e Hephaestus

## 12.3 O que ainda nao pode ser tratado como totalmente fechado

- validacao do instalador em ambiente limpo fora do setup dev
- onboarding sem explicacao
- demo flow sem explicacao
- execucao completa e repetivel do full suite em ambiente isolado
- fechamento do ruido de proxy/modulo em partes de Jupiter, Flora, Topos, Naiade e Apolo

## 12.4 Leituras honestas sobre maturidade

Aurion BIM nao esta mais na fase de "ideia" nem de "MVP cru". O produto ja tem:

- modulos reais
- shell real
- runtime real
- catalogo real
- custo real
- interoperabilidade real
- assistencia contextual real

Mas tambem nao deve ser descrito de forma ingenua como se todo modulo tivesse a mesma profundidade de Vesta ou como se a distribuicao comercial final ja estivesse 100% encerrada.

A leitura mais correta hoje e:

Aurion BIM e uma suite BIM integrada em fase avancada de hardening, com fluxo principal comprovado e com foco atual em confianca comercial final, distribuicao limpa e reducao de friccao de uso.

## 13. Resumo final

Aurion BIM e uma plataforma BIM integrada, modular e orientada a produto, com:

- modelagem arquitetonica forte em Vesta
- disciplinas tecnicas revision-aware
- custo e SINAPI em Saturno
- federacao e IFC em Mercurio
- shell compartilhado de workstation
- catalogo como camada central
- assistencia contextual via Minerva
- runtime local desktop/browser-first
- camadas de licenciamento, billing, admin, review, colaboracao e coordenacao

O produto ja demonstra uma identidade clara: nao e so um conjunto de endpoints e nem apenas um modelador. E uma tentativa consistente de unificar authoring, disciplina, custo, entrega e operacao em uma mesma experiencia BIM.

## 14. Fontes base deste documento

- [README.md](../README.md)
- [AURION_MASTER_DEV_DOCUMENT.md](AURION_MASTER_DEV_DOCUMENT.md)
- [SAAS_FUNCTIONALITY_MATRIX.md](SAAS_FUNCTIONALITY_MATRIX.md)
- [architecture/AURION_SYSTEM_MAP.md](architecture/AURION_SYSTEM_MAP.md)
- [manuals/local_installer_and_update_flow.md](manuals/local_installer_and_update_flow.md)
- [manuals/modules/core.md](manuals/modules/core.md)
- [manuals/modules/vesta.md](manuals/modules/vesta.md)
- [manuals/modules/saturno.md](manuals/modules/saturno.md)
- [manuals/modules/mercurio.md](manuals/modules/mercurio.md)
- [manuals/modules/minerva.md](manuals/modules/minerva.md)
- [manuals/modules/plugins.md](manuals/modules/plugins.md)
- [reports/sprint90_validation.md](reports/sprint90_validation.md)
- [reports/sprint90_license_modes.md](reports/sprint90_license_modes.md)
- [reports/sprint90_dev_license.md](reports/sprint90_dev_license.md)
- [reports/sprint90_desktop_runtime_architecture.md](reports/sprint90_desktop_runtime_architecture.md)
- [reports/sprint90_windows_installer.md](reports/sprint90_windows_installer.md)
- [reports/sprint90_update_system.md](reports/sprint90_update_system.md)
- [reports/sprint92_master_audit.md](reports/sprint92_master_audit.md)
- [reports/sprint93_catalog_dominance.md](reports/sprint93_catalog_dominance.md)
- [reports/sprint93_minerva_decision_engine.md](reports/sprint93_minerva_decision_engine.md)
- [reports/sprint93_installer_productization.md](reports/sprint93_installer_productization.md)
- [reports/sprint94_readiness.md](reports/sprint94_readiness.md)
- [apps/core/module_registry.py](../apps/core/module_registry.py)
- [frontend/src/app/modulePresentation.ts](../frontend/src/app/modulePresentation.ts)
- [frontend/src/modules/index.ts](../frontend/src/modules/index.ts)
- [frontend/package.json](../frontend/package.json)
