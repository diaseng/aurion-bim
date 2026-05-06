# AUDITORIA CODEX - COBERTURA DOCUMENTAL

Data da auditoria: 2026-03-11  
Escopo: pasta `docs/codex/` + cruzamento com `apps/`, `frontend/`, `tests/`, `tools/`  
Modo: SAFE MODE (sem alteracao de contratos/arquitetura)

## 1) Visao geral da pasta `docs/codex/`

Arquivos encontrados:

| arquivo | tipo | classificacao | observacao |
|---|---|---|---|
| `docs/codex/AURION_GUIA_CODEX_NO_VSCODE.md` | guia operacional | operacional/complementar | descreve fluxo de uso do Codex no VS Code; nao e contrato tecnico de API |
| `docs/codex/AURION_MODULOS_E_FUNCOES.md` | consolidacao de modulos/funcoes | derivado/heuristico | o proprio cabecalho declara "extracao automatica (heuristica)" |
| `docs/codex/AURION_TABELA_MESTRA_MODULOS_ENDPOINTS.md` | tabela de modulos/endpoints | derivado/heuristico | contem ruido textual e responsabilidades coladas fora de contexto |
| `docs/codex/AURION_TABELA_MESTRA_MODULOS_ENDPOINTS.csv` | tabela tabular | derivado/heuristico | dados inconsistentes com codigo atual; boa para triagem, nao para contrato |

Observacao critica:
- `docs/codex/AURION_CODEX_FONTE_DE_VERDADE_UNIFICADA.md` **nao existe** no caminho informado, embora seja citado como fonte principal nos demais documentos.

## 2) Fontes de verdade por tema

Estado atual recomendado por tema:

| tema | documento/codigo recomendado como canônico |
|---|---|
| contratos HTTP e runtime atuais | codigo real em `apps/*` (decorators FastAPI) |
| historico de entregas de runtime/governance/simulation/admin | `docs/AURION_MASTER_DEV_DOCUMENT.md` (secoes recentes de sprint) |
| uso do Codex no ambiente VS Code | `docs/codex/AURION_GUIA_CODEX_NO_VSCODE.md` |
| tabela rapida de modulos/endpoints | `docs/codex/AURION_TABELA_MESTRA_MODULOS_ENDPOINTS.*` apenas como derivado para revisao |
| mapeamento de funcoes por modulo | `docs/codex/AURION_MODULOS_E_FUNCOES.md` apenas como derivado para revisao |

Conclusao: **na pasta `docs/codex/` nao ha, hoje, arquivo canônico tecnico confiavel de contratos**, pois o arquivo "fonte de verdade unificada" esta ausente.

## 3) Inventario do codigo real (resumo)

### Entrypoints backend principais
- `apps/backend_orchestrator/app.py`
- `apps/orchestrator/orchestrator_app.py`
- `apps/orchestrator_app.py`
- `apps/admin/admin_app.py`

### Modulos e engines detectados
- engines e modulos ativos em `apps/`: `vesta`, `saturno`, `minerva`, `mercurio`, `vulcano`, `netuno`, `atlas`, `chronos`, `gaia`, `hermes`, `apolo`, `apollo`, `athena`, `hephaestus`, `jupiter`, `flora`, `topos`, `lares`, `stadium`, `naiade`, entre outros.

### Frontend real (modulos React)
- `frontend/src/modules`: `AdminModule`, `OnboardingModule`, `MarketplaceModule`, `VestaModule`, `SaturnoModule`, `MercurioModule`.

### Integracoes principais observaveis
- Admin: `/admin/*`
- Runtime: `/system/health`, `/system/ready`, `/system/metrics/basic`, `/system/metrics/history`, `/system/integrity`
- Plugins: `/plugins/list`, `/plugins/install`, `/plugins/execute`
- Simulation: `/simulation/city-model`, `/simulation/urban-metrics`, `/simulation/energy-district`
- Projects/federation: `/projects*`

## 4) Matriz de cobertura documental por modulo

Legenda de status: `OK`, `incompleto`, `inconsistente`, `revisar urgente`

| modulo | aparece em | endpoints documentados (codex) | endpoints reais (codigo) | funcoes documentadas x observaveis | qualidade | status |
|---|---|---|---|---|---|---|
| Backend Orquestrador | `AURION_MODULOS_E_FUNCOES.md`, tabela `.md/.csv` | 9 | 67 (union dos 3 entrypoints de orquestracao) | doc mistura itens corretos (`/health`, `/capabilities`, legais) com ruido e itens fora de escopo | baixa | inconsistente |
| Admin | nao aparece como modulo proprio no codex | 0 | 7 (`/admin/system/health`, `/admin/engines`, `/admin/projects`, `/admin/metrics/basic`, `/admin/audit/logs`, `/admin/system/backup`, `/admin/system/restore`) | ausente na documentacao codex derivada | baixa | revisar urgente |
| Plugins | aparece de forma espalhada | 0 explicito por modulo | 3 canônicos | doc nao consolida contrato atual `/plugins/*` | baixa | revisar urgente |
| Simulation (urbana) | aparece de forma parcial/indireta | 0 explicito por modulo | 3 canônicos | doc codex nao acompanha sprints recentes de simulation HTTP | baixa | revisar urgente |
| Vesta | `AURION_MODULOS_E_FUNCOES.md`, tabela | 17 | 74 | doc lista endpoints inexistentes ou em modulo errado (ex.: legais/minerva dentro de vesta) | baixa | inconsistente |
| Saturno | `AURION_MODULOS_E_FUNCOES.md`, tabela | 11 | 29 | doc mistura legais/minerva com saturno; faltam rotas reais de `/{ENGINE_NAME}/...` e federacao | baixa | inconsistente |
| Minerva | `AURION_MODULOS_E_FUNCOES.md`, tabela | 19 | 8 | doc contaminado por endpoints de outros dominios; cobertura de contratos reais baixa | baixa | inconsistente |
| Mercurio | `AURION_MODULOS_E_FUNCOES.md`, tabela | 3 | 14 | doc cita `importIFC`/`exportDWG`, mas nao cobre contratos atuais reais | media-baixa | incompleto |
| Vulcano | `AURION_MODULOS_E_FUNCOES.md`, tabela | 10 | 6 | doc inclui endpoint nao encontrado (`POST /vulcano/pilares`) e responsabilidades genericas | baixa | inconsistente |
| Atena/Hefesto/Juno | `AURION_MODULOS_E_FUNCOES.md` | 1 cada (`POST /run`) | engines reais expõem `/{ENGINE_NAME}/health|capabilities|jobs/*` | nomenclatura e contratos divergentes (`Juno` vs `jupiter`) | baixa | inconsistente |
| Frontend | `AURION_MODULOS_E_FUNCOES.md`, tabela | 13 (mas endpoints backend) | frontend nao e servidor API | doc confunde responsabilidades de UI com endpoints de backend | baixa | inconsistente |

## 5) Inconsistencias e ruido detectados

### 5.1 Endpoints documentados mas nao encontrados no codigo (amostra objetiva)
- `POST /run`
- `POST /minerva/rag/query`
- `POST /mercurio/importIFC`
- `GET /mercurio/exportDWG`
- `GET /sinapi/meta`
- `GET /sinapi/search`
- `POST /vesta/autocreate-floorplan`
- `POST /vesta/copy-level`
- `POST /vesta/wall`
- `POST /vesta/elements`
- `PUT /vesta/walls/{id}`
- `POST /vulcano/pilares`
- `GET /projects/`

### 5.2 Endpoints existentes no codigo e nao cobertos no codex derivado (amostra objetiva)
- `GET /system/health`
- `GET /system/ready`
- `GET /system/metrics/basic`
- `GET /system/metrics/history`
- `GET /system/integrity`
- `GET /admin/audit/logs`
- `POST /admin/system/backup`
- `POST /admin/system/restore`
- `GET /plugins/list`
- `POST /plugins/install`
- `POST /plugins/execute`
- `GET /simulation/city-model`
- `POST /simulation/urban-metrics`
- `POST /simulation/energy-district`
- `GET /registry`
- `GET /registry/health`

### 5.3 Responsabilidades duplicadas/contraditorias/genericas
- Trechos de relatorios longos (pipeline, colab, narrativa) aparecem como "responsabilidade de modulo" em linhas de endpoint.
- Modulos de dominio (ex.: `Vesta`, `Saturno`, `Minerva`) carregam endpoints legais e de outros dominios.
- "Frontend" aparece com endpoints de backend, confundindo camada cliente e servidor.
- Nomenclaturas conflitantes: `Juno` (doc) vs `jupiter` (codigo).

### 5.4 Duplicidade de artefatos
- Existem arquivos de nome equivalente fora de `docs/codex/` na raiz do repo (`AURION_MODULOS_E_FUNCOES.md`, `AURION_TABELA_MESTRA_MODULOS_ENDPOINTS.*`), potencialmente gerando conflito de versao.

## 6) Cobertura documental real estimada

Indicadores objetivos (cruzamento regex docs/codex x decorators FastAPI em `apps/`):
- endpoints unicos documentados em `docs/codex` (derivados): **24**
- endpoints unicos detectados no codigo: **224**
- intersecao valida: **11**

Estimativa:
- precisao documental (doc que existe no codigo): **~46% (11/24)**
- recall documental (codigo coberto pela doc codex derivada): **~5% (11/224)**

Leitura pratica:
- a pasta `docs/codex` atual serve mais como material de referencia heuristica/historica.
- para contrato tecnico atual, a cobertura e **baixa**.

## 7) Lacunas criticas

1. Ausencia do arquivo canônico declarado: `AURION_CODEX_FONTE_DE_VERDADE_UNIFICADA.md`.
2. Falta de secao canônica de contratos atuais para `Admin`, `Plugins`, `Simulation`, `Runtime /system/*`.
3. Alto ruido semantico nos derivados (`MODULOS_E_FUNCOES` e `TABELA_MESTRA`), com mistura de narrativa e contrato tecnico.
4. Falta de trilha clara de versionamento entre documentos de `docs/codex/` e evolucao real por sprint.

## 8) Proposta de ordem para correcao antes dos proximos sprints

1. **Restaurar ou recriar** `docs/codex/AURION_CODEX_FONTE_DE_VERDADE_UNIFICADA.md` (canônico tecnico).
2. Marcar explicitamente `AURION_MODULOS_E_FUNCOES.md` e `AURION_TABELA_MESTRA_MODULOS_ENDPOINTS.*` como `DERIVADO/HEURISTICO/REVISAR`.
3. Criar secao canônica de contratos por dominio:
   - Orquestracao/runtime
   - Admin
   - Plugins
   - Simulation
   - Projects/federation
4. Regenerar a tabela mestra a partir de extracao automatizada do codigo atual (decorators), nao de texto narrativo.
5. Definir ciclo de manutencao documental por sprint:
   - atualizar canônico primeiro
   - regenerar derivados depois
   - validar diff de endpoints (doc vs codigo) no gate.

## 9) Conclusao executiva

A documentacao `docs/codex/` **nao esta pronta para ser tratada como fonte tecnica confiavel de contratos** no estado atual.  
Ela e util como contexto operacional/historico, mas exige consolidacao canônica imediata e limpeza de derivados para suportar os proximos sprints de produto/lancamento com rastreabilidade.
