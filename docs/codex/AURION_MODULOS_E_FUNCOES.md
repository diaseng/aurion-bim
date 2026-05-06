# Aurion BIM â€” MÃ³dulos e FunÃ§Ãµes (extraÃ­do do Codex)

> Documento derivado automaticamente. Nao usar como fonte de verdade.

Gerado em 2026-03-02T12:00:10Z a partir de `AURION_CODEX_FONTE_DE_VERDADE_UNIFICADA.md`.

> Observacao: extracao automatica (heuristica). Onde houver lacunas, marcar como "revisar e completar".
>
> Status de auditoria (2026-03-11): **DERIVADO / HEURISTICO / REVISAR**.
> Nao usar este arquivo como contrato canonico sem cruzar com o codigo em `apps/.`


## Backend Orquestrador

**Prioridade:** P0


### Endpoints (contratos + encontrados)

- `GET /capabilities`
- `GET /health`
- `GET /legal/commercial`
- `GET /legal/privacy`
- `GET /legal/product-spec`
- `GET /legal/terms`
- `POST /legal/accept`
- `POST /minerva/rag/query`
- `POST /run (ou POST /jobs/submit)`


### FunÃ§Ãµes/Responsabilidades (do Codex, best-effort)

- Registrar aceites de usuÃ¡rios
- Este relatÃ³rio pode ser utilizado como **documento base de alinhamento tÃ©cnico do pipeline Aurion BIM**.
- â”‚ (Arquitetura) â”‚ (HidrÃ¡ulica)  â”‚ (OrÃ§amento)   â”‚
â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”´â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”´â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜
  â†“
Modelo IFC Central + Banco SINAPI

Nesse ecossistema, a IA Minerva Ã© o cÃ©rebro cognitivo.
- Ela Ã©:

ðŸ”¹ Copiloto BIM (linguagem natural â†’ aÃ§Ãµes tÃ©cnicas),

ðŸ”¹ Orquestradora de conhecimento (docs, normas, cÃ³digo, SINAPI),

ðŸ”¹ IntÃ©rprete de intenÃ§Ã£o do usuÃ¡rio,

ðŸ”¹ Interface cognitiva entre usuÃ¡rio humano e backend tÃ©cnico.
- Esse notebook nÃ£o Ã© experimental, ele Ã© parte do pipeline oficial.
- RELATÃ“RIO TÃ‰CNICO CONSOLIDADO
PIPELINE â€œNOTEBOOK COLAB IFC â†’ GLBâ€

Projeto: Aurion BIM
Chat de referÃªncia: Notebook Colab IFC GLB
Status: âœ… Pipeline funcional validado em ambiente real (Colab)

1.
- O treinamento Ã© por RAG tÃ©cnico (bases separadas por domÃ­nio), nÃ£o â€œtreinar tudo no modelo baseâ€.
- Fase inicial recomendada: Minerva Leitura (RAG com PDFs e SINAPI, respondendo perguntas tÃ©cnicas sem alterar modelo ainda).
- ## 2) Objetivo desta retomada
Reconstruir ambiente e scaffolds em uma nova mÃ¡quina e voltar ao ponto funcional mais avanÃ§ado:

PRIORIDADE 1: Saturno (SINAPI) estÃ¡vel (ETL + DB + Ã­ndices + E2E + export).
- PRIORIDADE 3: Minerva Fase 1 (RAG tÃ©cnico) conectando consultas, principalmente SINAPI


### SugestÃµes para enriquecer o mÃ³dulo

- Rate limiting e quotas por plano (SaaS) + auditoria por request
- Job queue opcional (Redis/RQ/Celery) para orquestraÃ§Ã£o assÃ­ncrona de pipelines longos
- CatÃ¡logo de Engines (registry) versionado + compatibilidade de contrato
- Tracing distribuÃ­do (OpenTelemetry) e correlaÃ§Ã£o de logs por job_id
- Feature flags para liberar mÃ³dulos por tenant

## Frontend

**Prioridade:** P1


### Endpoints (contratos + encontrados)

- `GET /capabilities`
- `GET /health`
- `GET /mercurio/exportDWG.`
- `GET /projects/`
- `GET /sinapi/meta`
- `GET /sinapi/search`
- `GET /vesta/walls`
- `POST /mercurio/importIFC`
- `POST /minerva/rag/query`
- `POST /projects`
- `POST /vesta/elements`
- `POST /vesta/wall`
- `POST /vesta/walls`


### FunÃ§Ãµes/Responsabilidades (do Codex, best-effort)

- gerar toda a geometria em **Colab + Blender**;
- Converter falhas de fetch em erro 502 controlado
- # DOCUMENTO CODEX AURION BIM â€“ V9  
**Guia-mestre de populaÃ§Ã£o automÃ¡tica dos mÃ³dulos + SINAPI**

## 1.
- Um **mapa estruturado das fontes de dados**, especialmente as planilhas **SINAPI 2025_09**.
- **Dicas de schema e formato de saÃ­da** para o Codex ao gerar:
   - modelos de dados (backend),
   - rotas de API (FastAPI),
   - elementos IFC/3D,
   - presets de UI (frontend),
   - vÃ­nculos com SINAPI (custos, composiÃ§Ãµes, coeficientes).
- Um **guia por mÃ³dulo** (Vesta, Vulcano, Netuno, etc) com:
   - escopo,
   - tipos de entidades,
   - como usar SINAPI para cada mÃ³dulo,
   - estrutura JSON esperada do Codex.
- Qualquer modelo (Codex / Minerva / Engine) **deve usar o v8 como fonte principal de conteÃºdo funcional**, e o v9 como **especificaÃ§Ã£o de formato e amarraÃ§Ã£o com SINAPI**.
- SINAPI â€“ Planilhas oficiais 09/2025

As planilhas SINAPI usadas neste projeto sÃ£o:

1.
- Sempre incluir sinapi_links para qualquer elemento cujo custo dependa de SINAPI.
- O campo engine_3d_primitives deve ser desenhado para funcionar como proxy 3D:

pouco polÃ­gono,

parÃ¢metros claros (altura, largura, espessura),

compatÃ­vel com expo

o.
- Flora â€“ paisagismo:

IFC genÃ©rico para elementos vegetais (proxies),

SINAPI para pisos externos, mobiliÃ¡rio urbano, etc.
- SINAPI: sistemas de piscina, impermeabilizaÃ§Ã£o.
- Stadium â€“ quadras, arenas:

Elementos esportivos, marcaÃ§Ãµes, alambrados,

SINAPI: pisos esportivos, mobiliÃ¡rio, iluminaÃ§Ã£o especial.
- SINAPI: sistemas de fachada, esquadrias especiais.
- InstruÃ§Ãµes finais para o Codex Trainer

Usar DOCUMENTO_CODEX_FULL_v8.rtf como descriÃ§Ã£o funcional de tudo que o Aurion BIM faz.
- Usar este DOCUMENTO_CODEX_FULL_v9.md como:

referÃªncia de mapeamento SINAPI,

especificaÃ§Ã£o de schemas e estrutura de saÃ­da por mÃ³dulo.
- ### 5.4 AplicaÃ§Ã£o de revestimentos

* O frontend aplica visualmente a textura
* O backend registra apenas o vÃ­nculo:

* Elemento â†” Material

Entidade de vÃ­nculo:

* element_id
* material_id
* tipo de aplicaÃ§Ã£o

## 6.
- Este relatÃ³rio pode ser utilizado como **documento base de alinhamento tÃ©cnico do pipeline Aurion BIM**.
- â”‚ (Arquitetura) â”‚ (HidrÃ¡ulica)  â”‚ (OrÃ§amento)   â”‚
â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”´â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”´â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜
  â†“
Modelo IFC Central + Banco SINAPI

Nesse ecossistema, a IA Minerva Ã© o cÃ©rebro cognitivo.
- Ela Ã©:

ðŸ”¹ Copiloto BIM (linguagem natural â†’ aÃ§Ãµes tÃ©cnicas),

ðŸ”¹ Orquestradora de conhecimento (docs, normas, cÃ³digo, SINAPI),

ðŸ”¹ IntÃ©rprete de intenÃ§Ã£o do usuÃ¡rio,

ðŸ”¹ Interface cognitiva entre usuÃ¡rio humano e backend tÃ©cnico.
- Esse notebook nÃ£o Ã© experimental, ele Ã© parte do pipeline oficial.
- PrÃ³ximos Passos Derivados Naturalmente

Generalizar para todos os mÃ³dulos

Criar proxies IFC simples/complexos

Integrar coeficientes SINAPI

Conectar geraÃ§Ã£o via IA (prompt â†’ asset)

Automatizar execuÃ§Ã£o via Codex

10.
- ConclusÃ£o Final

O chat â€œNotebook Colab IFC GLBâ€, com seu Ãºltimo notebook funcional, representa:

âœ… A primeira implementaÃ§Ã£o real, funcional e comprovada do pipeline BIM do Aurion BIM.
- Esse notebook deve ser tratado como:

Documento tÃ©cnico base

Pipeline oficial

FundaÃ§Ã£o do SaaS

Projeto Aurion BIM â€“ Documento TÃ©cnico Definitivo

SumÃ¡rio

VisÃ£o Geral do Produto

Arquitetura TÃ©cnica do Sistema
  2.1.
- Saturno â€“ OrÃ§amento 5D (Custos SINAPI)
  3.3.
- Apolo â€“ Solar Fotovoltaico (Sis

mado implicitamente

Nem todos os assets geram na primeira rodada

Pipeline jÃ¡ prevÃª fila e retry

Essas limitaÃ§Ãµes jÃ¡ foram absorvidas no design.
- Minerva â€“ InteligÃªncia Artificial Assistiva

Pipeline de AutomaÃ§Ã£o (Codex)

Possibilidades de Aprimoramento

ReferÃªncias e Acesso Ã  DocumentaÃ§Ã£o

1.
- Por exemplo: primeiro usuarios e projetos, depois saturno (que carrega a base SINAPI necessÃ¡ria aos demais), seguido dos mÃ³dulos de projeto (vesta, vulcano, etc.) e por fim minerva.
- 3.1 MÃ³dulos de NÃºcleo: UsuÃ¡rios e Projetos

UsuÃ¡rios: ResponsÃ¡vel pela gestÃ£o de contas de usuÃ¡rios do sistema (admin, arquitetos, engenheiros, etc.).
- 3.2 Saturno â€“ OrÃ§amento 5D (Custos SINAPI)

O mÃ³dulo Saturno corresponde ao orÃ§amento da construÃ§Ã£o (5Âª dimensÃ£o BIM).
- Ele integra a base SINAPI (Sistema Nacional d

usuÃ¡rio com role engenheiro pode confirmar dimensionamentos estruturais em Vulcano).
- Ele integra a base SINAPI (Sistema Nacional de Pesquisa de Custos e Ãndices da ConstruÃ§Ã£o Civil) para calcular automaticamente os custos dos elementos modelados.
- Sua principal funÃ§Ã£o Ã© traduzir cada elemento BIM (parede, viga, instalaÃ§Ã£o, etc.) em composiÃ§Ãµes e insumos SINAPI e assim obter quantitativos e preÃ§os atualizados.
- Base de Dados SINAPI: Foi implementado um processo de ETL para ingestÃ£o das planilhas oficiais do SINAPI (versÃ£o setembro/2025 fornecida).
- Mapeamento IFCâ€“SINAPI: Cada classe de elemento BIM nos mÃ³dulos possui um atributo de cÃ³digo SINAPI ou composiÃ§Ã£o associada.
- Durante a fase de populaÃ§Ã£o, foram gerados mapeamentos JSON sugerindo cÃ³digos SINAPI base para cada tipo de componente padrÃ£o.
- Internamente, essa rota consulta a tabela SINAPI correspondente e multiplica pelo quantitativo (Ã¡rea, volume ou unidade) do elemento.
- No entanto, a carga inicial do SINAPI (ETL) foi executada offline via script e poderia ser movida para um engine se necessÃ¡rio.
- A memÃ³ria consumida pela base SINAPI Ã© significativa (~30MB SQLite), mas comporta-se bem no Space.
- Ele foi nomeado em homenagem a Vesta (deusa romana 

digos SINAPI base para cada tipo de componente padrÃ£o.
- TambÃ©m interage com Saturno via associaÃ§Ã£o de cÃ³digos SINAPI a tubos/conexÃµes (o script Saturno inclui categorias de hidrÃ¡ulica com preÃ§os de tubos PVC, conexÃµes etc., entÃ£o cada trecho calculado pode ter custo imediato).
- O backend geren

ambÃ©m faz cÃ¡lculo de comprimentos e atualiza a tabela de materiais (metros de cabo por bitola).
- Em Saturno, Apolo associa os cÃ³digos SINAPI: hÃ¡ itens de placa solar, estrutura de suporte, inversor, cabeamento CC e CA, etc.
- O engine consulta Saturno para obter custos: hÃ¡ composiÃ§Ãµes SINAPI para â€œmÂ² de piscina em concretoâ€ e ele consegue estimar baseando no volume ou Ã¡rea.
- AlÃ©m disso, o engine realiza as verificaÃ§Ãµes de ergonomia: valida se hÃ¡ espaÃ§o de circulaÃ§Ã£o de pelo menos 0,80 m entre mÃ³veis, se uma porta abre sem esbarrar em um mÃ³vel, se postos de trabalho atendem Ã s distÃ¢ncias recomendadas etc.
- IntegraÃ§Ã£o: Lares naturalmente depende da arquitetura (Vesta) â€“ sÃ³ faz sentido apÃ³s ambientes definidos.
- De qualquer forma, Topos devolve volumes de terra a remover ou adicionar, permitindo que Saturno orce o custo de movimentaÃ§Ã£o de terra (hÃ¡ composiÃ§Ãµes de â€œmÂ³ de corte de terra em soloâ€ no SINAPI).
- garantindo que o projeto final esteja coordenadoâ€ â€“ isso inclui a IA resolver ambiguidades na importaÃ§Ã£o (por exemplo, se um IFC nÃ£o traz cÃ³digo SINAPI, Minerva pode inferir pelo nome do objeto qual composiÃ§Ã£o atribuir).
- AlÃ©m disso, possui uma base de conhecimento construÃ­da a partir de manuais (ex.: partes relevantes dos manuais do Revit, QiBuilder, Hydros, normas ABNT e documentos SINAPI foram ingeridos e indexados).
- Quando o usuÃ¡rio faz uma pergunta, Minerva realiza uma busca interna nessa base e retorna uma resposta contextualizada (arquitetura de Retrieval-Augmented Generation â€“ RAG bÃ¡sica).
- Por exemplo, ao entender o comando â€œgere um prÃ©dio de 2 andaresâ€, ela programaticamente faz requisiÃ§Ãµes para /vesta/paredes repetidas vezes construindo salas, etc.
- Pipeline de AutomaÃ§Ã£o (Codex)

Um diferencial do Aurion BIM Ã© sua capacidade de auto-evoluÃ§Ã£o, isto Ã©, o uso de IA para gerar partes do prÃ³prio sistema.
- Foi implementado um pipeline de automaÃ§Ã£o (codinome Codex) que realiza extraÃ§Ã£o de conhecimento, geraÃ§Ã£o de cÃ³digo e deploy para os Spaces de forma orquestrada e segura.
- Esse pipeline Ã© utilizado tanto para criar novos mÃ³dulos rapidamente quanto para manter a documentaÃ§Ã£o atualizada de forma dinÃ¢mica.
- As etapas do pipeline Codex podem ser descritas assim:

ExtraÃ§Ã£o: Reunir informaÃ§Ãµes de entrada â€“ inclui prompts do usuÃ¡rio (chats de projeto), dados tÃ©cnicos (manuais, normas), estado atual do cÃ³digo e dados configurados em repositÃ³rio.
- O pipeline Codex de automaÃ§Ã£o tambÃ©m estÃ¡ documentado e disponÃ­vel no Space Aurion BIM Codex, incluindo endpoints de geraÃ§Ã£o automatizada.
- O SINAPI (Sistema Nacional de Pesquisa de Custos e Ãndices da ConstruÃ§Ã£o) Ã© usado como base de dados de custos para orÃ§amentaÃ§Ã£o integrada ao BIM.
- O backend pode usar um banco de dados PostgreSQL (ou SQLite para simplicidade) para persistir dados de usuÃ¡rios, projetos, componentes BIM e principalmente a base SINAPI.
- TambÃ©m faz a conversÃ£o de formatos externos.
- Pipeline de Deploy: A implantaÃ§Ã£o utiliza Hugging Face Spaces gratuitos, dividindo em quatro aplicativos dentro da organizaÃ§Ã£o cadeng: aurion-bim-backend, aurion-bim-frontend, aurion-bim-engine e aurion-bim-minerva.


### SugestÃµes para enriquecer o mÃ³dulo

- Wizard de pipeline (OrÃ§amento â†’ ValidaÃ§Ã£o â†’ ExportaÃ§Ã£o) com status em tempo real
- Biblioteca de templates de projeto (tipologias) e presets brasileiros
- Comparador de versÃµes de orÃ§amento (diff) e exportaÃ§Ã£o para Excel/PDF

## Minerva

**Prioridade:** P1


### Endpoints (contratos + encontrados)

- `GET /capabilities`
- `GET /health`
- `GET /legal/commercial`
- `GET /legal/privacy`
- `GET /legal/product-spec`
- `GET /legal/terms`
- `GET /mercurio/exportDWG.`
- `GET /projects/`
- `GET /sinapi/meta`
- `GET /sinapi/search`
- `POST /legal/accept`
- `POST /mercurio/importIFC`
- `POST /minerva/rag/query`
- `POST /projects`
- `POST /run (ou POST /jobs/submit)`
- `POST /vesta/autocreate-floorplan`
- `POST /vesta/copy-level`
- `POST /vulcano/pilares`
- `PUT /vesta/walls/{id}`


### FunÃ§Ãµes/Responsabilidades (do Codex, best-effort)

- gerar toda a geometria em **Colab + Blender**;
- Registrar aceites de usuÃ¡rios
- Converter falhas de fetch em erro 502 controlado
- # DOCUMENTO CODEX AURION BIM â€“ V9  
**Guia-mestre de populaÃ§Ã£o automÃ¡tica dos mÃ³dulos + SINAPI**

## 1.
- Um **mapa estruturado das fontes de dados**, especialmente as planilhas **SINAPI 2025_09**.
- **Dicas de schema e formato de saÃ­da** para o Codex ao gerar:
   - modelos de dados (backend),
   - rotas de API (FastAPI),
   - elementos IFC/3D,
   - presets de UI (frontend),
   - vÃ­nculos com SINAPI (custos, composiÃ§Ãµes, coeficientes).
- Um **guia por mÃ³dulo** (Vesta, Vulcano, Netuno, etc) com:
   - escopo,
   - tipos de entidades,
   - como usar SINAPI para cada mÃ³dulo,
   - estrutura JSON esperada do Codex.
- Qualquer modelo (Codex / Minerva / Engine) **deve usar o v8 como fonte principal de conteÃºdo funcional**, e o v9 como **especificaÃ§Ã£o de formato e amarraÃ§Ã£o com SINAPI**.
- SINAPI â€“ Planilhas oficiais 09/2025

As planilhas SINAPI usadas neste projeto sÃ£o:

1.
- - ExtraÃ§Ã£o de **cÃ³digos SINAPI**, **descriÃ§Ãµes**, **unidades** e **custos**.
- - DefiniÃ§Ã£o de como o Aurion BIM deve:
  - medir quantitativos (mÂ², mÂ³, m, un, kg),
  - mapear elementos BIM â†” itens SINAPI,
  - aplicar coeficientes (famÃ­lias, mÃ£o de obra, manutenÃ§Ã£o).
- Mapeamento SINAPI â†’ Aurion BIM

Esta seÃ§Ã£o orienta como o Codex deve usar as planilhas SINAPI para cada famÃ­lia de elementos.
- Arquivo SINAPI_familias_e_coeficientes_2025_09.xlsx â€“ Coeficientes

Uso:

Para qualquer item de custo, o Codex deve:

Identificar a famÃ­lia da composiÃ§Ã£o.
- Minerva deve ser capaz de responder:

â€œQual o custo de manutenÃ§Ã£o em 10 anos para este sistema de fachada / cobertura / piscina / instalaÃ§Ã£o elÃ©trica?â€

5.
- O Codex deve cruzar estas instruÃ§Ãµes com o conteÃºdo detalhado do DOCUMENTO_CODEX_FULL_v8.rtf.
- Cada entidade deve ter:

parÃ¢metros geomÃ©tricos,

materiais,

vÃ­nculo com cÃ³digo SINAPI (quando aplicÃ¡vel).
- SINAPI:



serviÃ§os (ex: alvenaria, reboco, revestimento, instalaÃ§Ãµes, concretos).
- SINAPI:

Usar SINAPI_ReferÃªncia_2025_09.xlsx (aba AnalÃ­tico / AnalÃ­tico com Custo) para:

alvenaria,

revestimentos cerÃ¢micos,

pisos,

esquadrias.
- Schema recomendado (alÃ©m dos campos padrÃ£o da seÃ§Ã£o 3):

ifc_entities deve incluir:

wall_types, door_types, window_types, slab_types, floor_finish_t

lares, vigas, lajes, blocos).
- MÃ³dulo Minerva â€“ Assistente tÃ©cnico / RAG + SINAPI

Responder perguntas:

dimensionamento,

comparaÃ§Ãµes de soluÃ§Ãµes,

custo por mÂ² / por tipologia,

manutenÃ§Ã£o, ciclo de vida.
- IntegraÃ§Ã£o com:

docs de normas tÃ©cnicas,

SINAPI normalizado,

outputs dos demais mÃ³dulos.
- Demais mÃ³dulos (resumo)

Para os demais mÃ³dulos, o Codex deve seguir a mesma lÃ³gica geral:

Mercurio / Hermes â€“ integraÃ§Ãµes, automaÃ§Ãµes externas, marketplace:

Modelos de IntegrationConfig, Webhook, ExternalService.
- Uso de SINAPI em serviÃ§os de terraplenagem, contenÃ§Ã£o.
- Flora â€“ paisagismo:

IFC genÃ©rico para elementos vegetais (proxies),

SINAPI para pisos externos, mobiliÃ¡rio urbano, etc.
- SINAPI: siste

IfcPipeSegment, IfcFlowFitting, IfcFlowTerminal, IfcTank.
- SINAPI: sistemas de piscina, impermeabilizaÃ§Ã£o.
- Stadium â€“ quadras, arenas:

Elementos esportivos, marcaÃ§Ãµes, alambrados,

SINAPI: pisos esportivos, mobiliÃ¡rio, iluminaÃ§Ã£o especial.
- Di

end_views, engine_3d_primitives, sinapi_links, validation_rules;

sempre referenciar ao menos uma tabela SINAPI no campo sinapi_links para elementos que possuem custo.
- Este relatÃ³rio pode ser utilizado como **documento base de alinhamento tÃ©cnico do pipeline Aurion BIM**.
- â”‚ (Arquitetura) â”‚ (HidrÃ¡ulica)  â”‚ (OrÃ§amento)   â”‚
â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”´â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”´â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜
  â†“
Modelo IFC Central + Banco SINAPI

Nesse ecossistema, a IA Minerva Ã© o cÃ©rebro cognitivo.
- Ela Ã©:

ðŸ”¹ Copiloto BIM (linguagem natural â†’ aÃ§Ãµes tÃ©cnicas),

ðŸ”¹ Orquestradora de conhecimento (docs, normas, cÃ³digo, SINAPI),

ðŸ”¹ IntÃ©rprete de intenÃ§Ã£o do usuÃ¡rio,

ðŸ”¹ Interface cognitiva entre usuÃ¡rio humano e backend tÃ©cnico.
- ðŸ‘‰ Objetivo central:
Criar a BASE DEFINITIVA DE CONHECIMENTO DA MINERVA, alinhada ao Codex v8, ao backend real e ao pipeline Saa

ca oficial** para qualquer nova pessoa, parceiro ou equipe que venha a trabalhar no projeto.
- ðŸ‘‰ Objetivo central:
Criar a BASE DEFINITIVA DE CONHECIMENTO DA MINERVA, alinhada ao Codex v8, ao backend real e ao pipeline SaaS.
- EstratÃ©gia adotada (alto nÃ­vel)

A soluÃ§Ã£o foi dividida em 4 gran

o: Aurion BIM / Cadeng
Escopo: InteligÃªncia Artificial, RAG, Backend SaaS, BIM, SINAPI

1.
- Etapa 1 â€” Varredura profunda (Deep Scan)
Fontes analisadas

Foram analisados trÃª


  â†“
Modelo IFC Central + Banco SINAPI

Nesse ecossistema, a IA Minerva Ã© o cÃ©rebro cognitivo.
- Etapa 3 â€” CriaÃ§Ã£o do RAG (Retrieval-Augmented Generation)
7.1 O que Ã© o RAG no Aurion BIM

O RAG permite que a IA:

nÃ£o invente respostas,

busque conhecimento real antes de responder,

cite trechos tÃ©cnicos reais do projeto.
- Etapa 4 â€” Version

x;

nÃ£o havia uma base Ãºnica, organizada e pronta para IA;

nÃ£o era possÃ­vel treinar ou usar RAG de forma confiÃ¡vel.
- Etapa 4 â€” Versionamento no GitLab (governanÃ§a)

Para garantir:

reprodutibilidade,

ras

, ao backend real e ao pipeline SaaS.
- Esse notebook nÃ£o Ã© experimental, ele Ã© parte do pipeline oficial.
- RELATÃ“RIO TÃ‰CNICO CONSOLIDADO
PIPELINE â€œNOTEBOOK COLAB IFC â†’ GLBâ€

Projeto: Aurion BIM
Chat de referÃªncia: Notebook Colab IFC GLB
Status

efatos sÃ£o o â€œcÃ©rebro consultÃ¡velâ€ da Minerva.
- RELATÃ“RIO TÃ‰CNICO CONSOLIDADO
PIPELINE â€œNOTEBOOK COLAB IFC â†’ GLBâ€

Projeto: Aurion BIM
Chat de referÃªncia: Notebook Colab IFC GLB
Status: âœ… Pipeline funcional validado em ambiente real (Colab)

1.
- Obj

do um Notebook Colab em cÃ©lula Ãºnica que:

clona automaticamente o repo aurion-bim-docs,

carrega a base definitiva,

ou reutiliza os artefatos jÃ¡ versionados,

testa consultas reais (JWT, FastAPI, SINAPI, IFC),

valida o RAG.
- Esse pipeline elimina dependÃªncia de:

Revit

AltoQi

Softwares proprietÃ¡rios

E cria a base real do VESTA Engine (biblioteca BIM prÃ³pria).
- PrÃ³ximos Passos Derivados Naturalmente

Generalizar para todos os mÃ³dulos

Criar proxies IFC simples/complexos

Integrar coeficientes SINAPI

Conectar geraÃ§Ã£o via IA (prompt â†’ asset)

Automatizar execuÃ§Ã£o via Codex

10.
- ConclusÃ£o Final

O chat â€œNotebook Colab IFC GLBâ€, com seu Ãºltimo notebook funcional, representa:

âœ… A primeira implementaÃ§Ã£o real, funcional e comprovada do pipeline BIM do Aurion BIM.
- Esse notebook deve ser tratado como:

Documento tÃ©cnico base

Pipeline oficial

FundaÃ§Ã£o do SaaS

Projeto Aurion BIM â€“ Documento TÃ©cnico Definitivo

SumÃ¡rio

VisÃ£o Geral do Produto

Arquitetura TÃ©cnica do Sistema
  2.1.
- Saturno â€“ OrÃ§amento 5D (Custos SINAPI)
  3.3.
- JÃºpiter â€“ ElÃ©

Bâ€, com seu Ãºltimo notebook funcional, representa:

âœ… A primeira implementaÃ§Ã£o real, funcional e comprovada do pipeline BIM do Aurion BIM.
- Minerva â€“ InteligÃªncia Artificial Assistiva

Pipeline de AutomaÃ§Ã£o (Codex)

Possibilidades de Aprimoramento

ReferÃªncias e Acesso Ã  DocumentaÃ§Ã£o

1.
- OrÃ§amento 5D Automatizado com SINAPI: integraÃ§Ã£o nativa com a base de custos SINAPI do Brasil, gerando quantitativos e custos em tempo real a partir do modelo.
- AutomaÃ§Ã£o via Codex: pipeline automatizado de geraÃ§Ã£o de cÃ³digo dos mÃ³dulos atravÃ©s de IA (OpenAI Codex/GPT), com deploy contÃ­nuo dos serviÃ§os em cloud.
- Por exemplo: primeiro usuarios e projetos, depois saturno (que carrega a base SINAPI n

de restriÃ§Ã£o do HF Spaces em usar variÃ¡veis de ambiente).
- Por exemplo: primeiro usuarios e projetos, depois saturno (que carrega a base SINAPI necessÃ¡ria aos demais), seguido dos mÃ³dulos de projeto (vesta, vulcano, etc.) e por fim minerva.
- 3.1 MÃ³dulos de NÃºcleo: UsuÃ¡rios e Projetos

UsuÃ¡rios: ResponsÃ¡vel pela gestÃ£o de contas de usuÃ¡rios do sistema (admin, arquitetos, engenheiros, etc.).
- Implementa autorizaÃ§Ã£o via roles (perfis) para controlar acesso Ã s rotas dos mÃ³d

de, viga, instalaÃ§Ã£o, etc.) em composiÃ§Ãµes e insumos SINAPI e assim obter quantitativos e preÃ§os atualizados.
- Base de Dados SINAPI: Foi implementado um processo de ETL para ingestÃ£o das planilhas oficiais do SINAPI (versÃ£o setembro/2025 fornecida).
- Com isso, o Aurion BIM dispÃµe internamente de um â€œSINAPI localâ€ para consultas rÃ¡pidas de custos.
- Mapeamento IFCâ€“SINAPI: Cada classe de elemento BIM nos mÃ³dulos possui um atributo de cÃ³digo SINAPI ou composiÃ§Ã£o associada.
- Durante a fase de populaÃ§Ã£o, foram gerados mapeamentos JSON sugerindo cÃ³digos SINAPI base para cada tipo de componente padrÃ£o.
- Internamente, essa rota consulta a tabela SINAPI correspondente e multiplica pelo quantitativo (Ã¡rea, volume ou unidade) do elemento.


### SugestÃµes para enriquecer o mÃ³dulo

- RAG por domÃ­nio com seleÃ§Ã£o automÃ¡tica de coleÃ§Ãµes (normas, SINAPI, boas prÃ¡ticas)
- Ferramenta de auditoria: 'por que' uma regra foi aplicada (explicabilidade)
- Assistente de preenchimento de parÃ¢metros BIM (nÃ£o modelar, sÃ³ sugerir) na Fase 1

## Saturno

**Prioridade:** P0


### Endpoints (contratos + encontrados)

- `GET /capabilities`
- `GET /health`
- `GET /legal/commercial`
- `GET /legal/privacy`
- `GET /legal/product-spec`
- `GET /legal/terms`
- `GET /sinapi/meta`
- `GET /sinapi/search`
- `POST /legal/accept`
- `POST /minerva/rag/query`
- `POST /run (ou POST /jobs/submit)`


### FunÃ§Ãµes/Responsabilidades (do Codex, best-effort)

- Registrar aceites de usuÃ¡rios
- Converter falhas de fetch em erro 502 controlado
- - ExtraÃ§Ã£o de **cÃ³digos SINAPI**, **descriÃ§Ãµes**, **unidades** e **custos**.
- - DefiniÃ§Ã£o de como o Aurion BIM deve:
  - medir quantitativos (mÂ², mÂ³, m, un, kg),
  - mapear elementos BIM â†” itens SINAPI,
  - aplicar coeficientes (famÃ­lias, mÃ£o de obra, manutenÃ§Ã£o).
- Mapeamento SINAPI â†’ Aurion BIM

Esta seÃ§Ã£o orienta como o Codex deve usar as planilhas SINAPI para cada famÃ­lia de elementos.
- Arquivo SINAPI_familias_e_coeficientes_2025_09.xlsx â€“ Coeficientes

Uso:

Para qualquer item de custo, o Codex deve:

Identificar a famÃ­lia da composiÃ§Ã£o.
- Minerva deve ser capaz de responder:

â€œQual o custo de manutenÃ§Ã£o em 10 anos para este sistema de fachada / cobertura / piscina / instalaÃ§Ã£o elÃ©trica?â€

5.
- O Codex deve cruzar estas instruÃ§Ãµes com o conteÃºdo detalhado do DOCUMENTO_CODEX_FULL_v8.rtf.
- Cada entidade deve ter:

parÃ¢metros geomÃ©tricos,

materiais,

vÃ­nculo com cÃ³digo SINAPI (quando aplicÃ¡vel).
- SINAPI:

Usar SINAP

ma, armadura, escavaÃ§Ã£o, contenÃ§Ãµes.
- MÃ³dulo Minerva â€“ Assistente tÃ©cnico / RAG + SINAPI

Responder perguntas:

dimensionamento,

comparaÃ§Ãµes de soluÃ§Ãµes,

custo por mÂ² / por tipologia,

manutenÃ§Ã£o, ciclo de vida.
- IntegraÃ§Ã£o com:

docs de normas tÃ©cnicas,

SINAPI normalizado,

outputs dos demais mÃ³dulos.
- Demais mÃ³dulos (resumo)

Para os demais mÃ³dulos, o Codex deve seguir a mesma lÃ³gica geral:

Mercurio / Hermes â€“ integraÃ§Ãµes, automaÃ§Ãµes externas, marketplace:

Modelos de IntegrationConfig, Webhook, ExternalService.
- Uso de SINAPI em serviÃ§os de terraplenagem,

laÃ§Ãµes HidrÃ¡ulicas / SanitÃ¡rias

Ãgua fria/quente,

Esgoto sanitÃ¡rio,

VentilaÃ§Ã£o de esgoto,

ReservatÃ³rios,

Bombas, caixas dâ€™Ã¡gua.
- Uso de SINAPI em serviÃ§os de terraplenagem, contenÃ§Ã£o.
- Flora â€“ paisagismo:

IFC genÃ©rico para elementos vegetais (proxies),

SINAPI para pisos externos, mobiliÃ¡rio urbano, etc.
- SINAPI: sistemas de piscina, impermeabilizaÃ§Ã£o.
- ### 5.4 AplicaÃ§Ã£o de revestimentos

* O frontend aplica visualmente a textura
* O backend registra apenas o vÃ­nculo:

* Elemento â†” Material

Entidade de vÃ­nculo:

* element_id
* material_id
* tipo de aplicaÃ§Ã£o

## 6.
- â”‚ (Arquitetura) â”‚ (HidrÃ¡ulica)  â”‚ (OrÃ§amento)   â”‚
â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”´â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”´â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜
  â†“
Modelo IFC Central + Banco SINAPI

Nesse ecossistema, a IA Minerva Ã© o cÃ©rebro cognitivo.
- Ela Ã©:

ðŸ”¹ Copiloto BIM (linguagem natural â†’ aÃ§Ãµes tÃ©cnicas),

ðŸ”¹ Orquestradora de conhecimento (docs, normas, cÃ³digo, SINAPI),

ðŸ”¹ IntÃ©rprete de intenÃ§Ã£o do usuÃ¡rio,

ðŸ”¹ Interface cognitiva entre usuÃ¡rio humano e backend tÃ©cnico.
- ðŸ‘‰ Objetivo central:
Criar a BASE DEFINITIVA DE CONHECIMENTO DA MINERVA, alinhada ao Codex v8, ao backend real e ao pipeline SaaS.
- Etapa 3 â€” CriaÃ§Ã£o do RAG (Retrieval-Augmented Generation)
7.1 O que Ã© o RAG no Aurion BIM

O RAG permite que a IA:

nÃ£o invente respostas,

busque conhecimento real antes de responder,

cite trechos tÃ©cnicos reais do projeto.
- Esse notebook nÃ£o Ã© experimental, ele Ã© parte do pipeline oficial.
- RELATÃ“RIO TÃ‰CNICO CONSOLIDADO
PIPELINE â€œNOTEBOOK COLAB IFC â†’ GLBâ€

Projeto: Aurion BIM
Chat de referÃªncia: Notebook Colab IFC GLB
Status: âœ… Pipeline funcional validado em ambiente real (Colab)

1.
- PrÃ³ximos Passos Derivados Naturalmente

Generalizar para todos os mÃ³dulos

Criar proxies IFC simples/complexos

Integrar coeficientes SINAPI

Conectar geraÃ§Ã£o via IA (prompt â†’ asset)

Automatizar execuÃ§Ã£o via Codex

10.
- ConclusÃ£o Final

O chat â€œNotebook Colab IFC GLBâ€, com seu Ãºltimo notebook funcional, representa:

âœ… A primeira implementaÃ§Ã£o real, funcional e comprovada do pipeline BIM do Aurion BIM.
- Esse notebook deve ser tratado como:

Documento tÃ©cnico base

Pipeline oficial

FundaÃ§Ã£o do SaaS

Projeto Aurion BIM â€“ Documento TÃ©cnico Definitivo

SumÃ¡rio

VisÃ£o Geral do Produto

Arquitetura TÃ©cnica do Sistema
  2.1.
- Saturno â€“ OrÃ§amento 5D (Custos SINAPI)
  3.3.
- Minerva â€“ InteligÃªncia Artificial Assistiva

Pipeline de AutomaÃ§Ã£o (Codex)

Possibilidades de Aprimoramento

ReferÃªncias e Acesso Ã  DocumentaÃ§Ã£o

1.
- Por exemplo: primeiro usuarios e projetos, depois saturno (que carrega a base SINAPI necessÃ¡ria aos demais), seguido dos mÃ³dulos de projeto (vesta, vulcano, etc.) e por fim minerva.
- 3.1 MÃ³dulos de NÃºcleo: UsuÃ¡rios e Projetos

UsuÃ¡rios: ResponsÃ¡vel pela gestÃ£o de contas de usuÃ¡rios do sistema (admin, arquitetos, engenheiros, etc.).
- 3.2 Saturno â€“ OrÃ§amento 5D (Custos SINAPI)

O mÃ³dulo Saturno corresponde ao orÃ§amento da construÃ§Ã£o (5Âª dimensÃ£o BIM).
- Ele integra a base SINAPI (Sistema Nacional de Pesquisa de Custos e Ãndices da ConstruÃ§Ã£o Civil) para calcular automaticamente os custos dos elementos modelados.
- Sua principal funÃ§Ã£o Ã© traduzir cada elemento BIM (parede, viga, instalaÃ§Ã£o, etc.) em composiÃ§Ãµes e insumos SINAPI e assim obter quantitativos e preÃ§os atualizados.
- Base de Dados SINAPI: Foi implementado um processo de ETL para ingestÃ£o das planilhas oficiais do SINAPI (versÃ£o setembro/2025 fornecida).
- Com isso, o Aurion BIM dispÃµe internamente de um â€œSINAPI localâ€ para consultas rÃ¡pida

rno nÃ£o Ã© necessÃ¡rio para este mÃ³dulo (as operaÃ§Ãµes sÃ£o leves, tratadas no prÃ³prio orquestrador).
- Com isso, o Aurion BIM dispÃµe internamente de um â€œSINAPI localâ€ para consultas rÃ¡pidas de custos.
- Mapeamento IFCâ€“SINAPI: Cada classe 

rontend, hÃ¡ telas para listar projetos, convidar colaboradores, selecionar o projeto ativo e visualizaÃ§Ã£o geral do status (percentual concluÃ­do de cada disciplina, por exemplo).
- Mapeamento IFCâ€“SINAPI: Cada classe de elemento BIM nos mÃ³dulos possui um atributo de cÃ³digo SINAPI ou composiÃ§Ã£o associada.
- Durante a fase de populaÃ§Ã£o, foram gerados mapeamentos JSON sugerindo cÃ³digos SINAPI base para cada tipo de componente padrÃ£o.
- Internamente, essa rota consulta a tabela SINAPI correspondente e multiplica pelo quantitativo (Ã¡rea, volume ou unidade) do elemento.
- No entanto, a carga inicial do SINAPI (ETL) foi executada offline via script e poderia ser movida para um engine se necessÃ¡rio.
- A memÃ³ria consumida pela base SINAPI Ã© significativa (~30MB SQLite), mas comporta-se bem no Space.
- TambÃ©m interage com Saturno via associaÃ§Ã£o de cÃ³digos SINAPI a tubos/conexÃµes (o script Saturno inclui categorias de hidrÃ¡ulica com preÃ§os de tubos PVC, conexÃµes etc., entÃ£o cada trecho calculado pode ter custo imediato).
- TambÃ©m faz cÃ¡lculo de comprimentos e atualiza a tabela de materiais (metros de cabo por bitola).
- Em Saturno, Apolo associa os cÃ³digos SINAPI: hÃ¡ itens de placa solar, estrutura de suporte, inversor, cabeamento CC e CA, etc.
- O engine consulta Saturno para obter custos: hÃ¡ composiÃ§Ãµes SINAPI para â€œmÂ² de piscina em concretoâ€ e ele consegue estimar baseando no volume ou Ã¡rea.
- Para nÃ£o sobrecarregar a cena 3D, o engine gera representaÃ§Ãµes simplificadas (proxy) para visualizaÃ§Ã£o em tempo real, mas mantÃ©m links para modelos detalhados a serem usados sÃ³ em render final se preciso.
- AlÃ©m disso, o engine realiza as verificaÃ§Ãµes de ergonomia: valida se hÃ¡ espaÃ§o de circulaÃ§Ã£o de pelo menos 0,80 m entre mÃ³veis, se uma porta abre sem esbarrar em um mÃ³vel, se postos de trabalho atendem Ã s distÃ¢ncias recomendadas etc.
- IntegraÃ§Ã£o: Lares naturalmente depende da arquitetura (Vesta) â€“ sÃ³ faz sentido apÃ³s ambientes definidos.
- De qualquer forma, Topos devolve volumes de terra a remover ou adicionar, permitindo que Saturno orce o custo de movimentaÃ§Ã£o de terra (hÃ¡ composiÃ§Ãµes de â€œmÂ³ de corte de terra em soloâ€ no SINAPI).
- Por exemplo, realizou uma anÃ¡lise de gap tÃ©cnico apÃ³s o Chat 3, constatando faltas como autenticaÃ§Ã£o JWT, ETL pendente do SINAPI, etc..
- TambÃ©m foram gerados scripts de populaÃ§Ã£o para alimentar dados (como o populate_saturno.py para ETL do SINAPI).
- Deploy ContÃ­nuo: Aprovado o cÃ³digo, o Codex faz o commit e push automaticamente para os repositÃ³rios dos Spaces correspondentes.
- vem associada a um cÃ³digo SINAPI e descriÃ§Ã£o de composiÃ§Ã£o (e tambÃ©m referÃªncias normativas pertinentes).
- Exemplo: Ao lanÃ§ar uma porta ou janela, alÃ©m das dimensÃµes, o objeto carrega atributos como cÃ³digo SINAPI correspondente (madeira ou alumÃ­nio, etc.), unidade de medida, preÃ§o de referÃªncia e link para norma de desempenho aplicÃ¡vel.
- Todos os componentes possuem vÃ­nculo com itens SINAPI ou equivalentes (placa fotovoltaica, estrutura de fixaÃ§Ã£o, mÃ£o de obra de instalaÃ§Ã£o), permitindo que o mÃ³dulo Saturno contabilize o custo do sistema solar.
- Coordena com arquitetura e estrutura (evitando conflitos como Ã¡rvores muito prÃ³ximas a fundaÃ§Ãµes, que sÃ£o sinalizados com alerta).
- (ReferÃªncias: conceitos do livro SINAPI  Metodologias e Conceitos foram adotados na estruturaÃ§Ã£o deste mÃ³dulo, garantindo aderÃªncia Ã s normas

ada quantidade ao item correspondente da base de dados de custos.
- (ReferÃªncias: conceitos do livro SINAPI  Metodologias e Conceitos foram adotados na estruturaÃ§Ã£o deste mÃ³dulo, garantindo aderÃªncia Ã s normas de orÃ§amento pÃºblico.


### SugestÃµes para enriquecer o mÃ³dulo

- Motor de regras: composiÃ§Ã£o de custos + BDI + impostos + critÃ©rios por UF/cidade
- Validador de consistÃªncia: itens sem cÃ³digo SINAPI, unidades divergentes, preÃ§os zerados
- ExportaÃ§Ã£o: JSON + SQLite + Excel (XLSX) com abas padronizadas (resumo, composiÃ§Ãµes, insumos)

## Vesta

**Prioridade:** P2


### Endpoints (contratos + encontrados)

- `GET /capabilities`
- `GET /health`
- `GET /legal/commercial`
- `GET /legal/privacy`
- `GET /legal/product-spec`
- `GET /legal/terms`
- `GET /vesta/walls`
- `POST /legal/accept`
- `POST /minerva/rag/query`
- `POST /run (ou POST /jobs/submit)`
- `POST /vesta/autocreate-floorplan`
- `POST /vesta/copy-level`
- `POST /vesta/elements`
- `POST /vesta/wall`
- `POST /vesta/walls`
- `POST /vulcano/pilares`
- `PUT /vesta/walls/{id}`


### FunÃ§Ãµes/Responsabilidades (do Codex, best-effort)

- Registrar aceites de usuÃ¡rios
- Converter falhas de fetch em erro 502 controlado
- # DOCUMENTO CODEX AURION BIM â€“ V9  
**Guia-mestre de populaÃ§Ã£o automÃ¡tica dos mÃ³dulos + SINAPI**

## 1.
- Um **mapa estruturado das fontes de dados**, especialmente as planilhas **SINAPI 2025_09**.
- **Dicas de schema e formato de saÃ­da** para o Codex ao gerar:
   - modelos de dados (backend),
   - rotas de API (FastAPI),
   - elementos IFC/3D,
   - presets de UI (frontend),
   - vÃ­nculos com SINAPI (custos, composiÃ§Ãµes, coeficientes).
- Um **guia por mÃ³dulo** (Vesta, Vulcano, Netuno, etc) com:
   - escopo,
   - tipos de entidades,
   - como usar SINAPI para cada mÃ³dulo,
   - estrutura JSON esperada do Codex.
- Qualquer modelo (Codex / Minerva / Engine) **deve usar o v8 como fonte principal de conteÃºdo funcional**, e o v9 como **especificaÃ§Ã£o de formato e amarraÃ§Ã£o com SINAPI**.
- SINAPI â€“ Planilhas oficiais 09/2025

As planilhas SINAPI usadas neste projeto sÃ£o:

1.
- - ExtraÃ§Ã£o de **cÃ³digos SINAPI**, **descriÃ§Ãµes**, **unidades** e **custos**.
- - DefiniÃ§Ã£o de como o Aurion BIM deve:
  - medir quantitativos (mÂ², mÂ³, m, un, kg),
  - mapear elementos BIM â†” itens SINAPI,
  - aplicar coeficientes (famÃ­lias, mÃ£o de obra, manutenÃ§Ã£o).
- Sempre incluir sinapi_links para qualquer elemento cujo custo dependa de SINAPI.
- O campo engine_3d_primitives deve ser desenhado para funcionar como proxy 3D

 Codex

### 3.1.
- O campo engine_3d_primitives deve ser desenhado para funcionar como proxy 3D:

pouco polÃ­gono,

parÃ¢metros claros (altura, largura, espessura),

compatÃ­vel com exportaÃ§Ã£o IFC.
- Mapeamento SINAPI â†’ Aurion BIM

Esta seÃ§Ã£o orienta como o Codex deve usar as planilhas SINAPI para cada famÃ­lia de elementos.
- Arquivo SINAPI_familias_e_coeficientes_2025_09.xlsx â€“ Coeficientes

Uso:

Para qualquer item de custo, o Codex deve:

Identificar a famÃ­lia da composiÃ§Ã£o.
- Minerva deve ser capaz de responder:

â€œQual o custo de manutenÃ§Ã£o em 10 anos para este sistema de fachada / cobertura / piscina / instalaÃ§Ã£o elÃ©trica?â€

5.
- O Codex deve cruzar estas instruÃ§Ãµes com o conteÃºdo detalhado do DOCUMENTO_CODEX_FULL_v8.rtf.
- Cada entidade deve ter:

parÃ¢metros geomÃ©tricos,

materiais,

vÃ­nculo com cÃ³digo SINAPI (quando aplicÃ¡vel).
- SINAPI:

Usar SINAPI_ReferÃªncia_2025_09.xlsx (aba AnalÃ­tico / AnalÃ­tico com Custo) para:

alvenaria,

revestimentos cerÃ¢micos,

pisos,

esquadrias.
- Schema recomendado (alÃ©m dos campos padrÃ£o da seÃ§Ã£o 3):

ifc_entities deve incluir:

wall_types, door_types, window_types, slab_types, floor_finish_types.
- sinapi_links deve conter termos como:

"alvenaria bloco ceramico", "revestimento ceramico", "contramarco aluminio", "janela vidro".
- MÃ³dulo Minerva â€“ Assistente tÃ©cnico / RAG + SINAPI

Responder perguntas:

dimensionamento,

comparaÃ§Ãµes de soluÃ§Ãµes,

custo por mÂ² / por tipologia,

manutenÃ§Ã£o, ciclo de vida.
- IntegraÃ§Ã£o com:

docs de normas tÃ©cnicas,

SINAPI normalizado,

outputs dos demais mÃ³dulos.
- Demais mÃ³dulos (resumo)

Para os demais mÃ³dulos, o Codex deve seguir a mesma lÃ³gica geral:

Mercurio / Hermes â€“ integraÃ§Ãµes, automaÃ§Ãµes externas, marketplace:

Modelos de IntegrationConfig, Webhook, ExternalService.
- Uso de SINAPI em serviÃ§os de terraplenagem, contenÃ§Ã£o.
- Flora â€“ paisagismo:

IFC genÃ©rico para elementos vegetais (proxies),

SINAPI para pisos externos, mobiliÃ¡rio urbano, etc.
- Naiade â€“ piscinas, spas:

IFC: tanques, bordas,

nd_routes, frontend_views, engine_3d_primitives, sinapi_links, validation_rules;

sempre referenciar ao menos uma tabela SINAPI no campo sinapi_links para elementos que possuem custo.
- â”‚ (Arquitetura) â”‚ (HidrÃ¡ulica)  â”‚ (OrÃ§amento)   â”‚
â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”´â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”´â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜
  â†“
Modelo IFC Central + Banco SINAPI

Nesse ecossistema, a IA Minerva Ã© o cÃ©rebro cognitivo.
- Ela Ã©:

ðŸ”¹ Copiloto BIM (linguagem natural â†’ aÃ§Ãµes tÃ©cnicas),

ðŸ”¹ Orquestradora de conhecimento (docs, normas, cÃ³digo, SINAPI),

ðŸ”¹ IntÃ©rprete de intenÃ§Ã£o do usuÃ¡rio,

ðŸ”¹ Interface cognitiva entre usuÃ¡rio humano e backend tÃ©cnico.
- ðŸ‘‰ Objetivo central:
Criar a BASE DEFINITIVA DE CONHECIMENTO DA MINERVA, alinhada ao Codex v8, ao backend real e ao pipeline SaaS.
- Etapa 3 â€” CriaÃ§Ã£o do RAG (Retrieval-Augmented Generation)
7.1 O que Ã© o RAG no Aurion BIM

O RAG permite que a IA:

nÃ£o invente respostas,

busque conhecimento real antes de responder,

cite trechos tÃ©cnicos reais do projeto.
- Esse notebook nÃ£o Ã© experimental, ele Ã© parte do pipeline oficial.
- RELATÃ“RIO TÃ‰CNICO CONSOLIDADO
PIPELINE â€œNOTEBOOK COLAB IFC â†’ GLBâ€

Projeto: Aurion BIM
Chat de referÃªncia: Notebook Colab IFC GLB
Status: âœ… Pipeline funcional validado em ambiente real (Colab)

1.
- VisÃ£o Geral do RelatÃ³rio



m-docs,

carrega a base definitiva,

ou reutiliza os artefatos jÃ¡ versionados,

testa consultas reais (JWT, FastAPI, SINAPI, IFC),

valida o RAG.
- Esse pipeline elimina dependÃªncia de:

Revit

AltoQi

Softwares proprietÃ¡rios

E cria a base real do VESTA Engine (biblioteca BIM prÃ³pria).
- O ÃšLTIMO NOTEBOOK FUNCIONAL (VALIDADO)
4.1 Natureza do Notebook

O Ãºltimo notebook funcional gerado no chat Ã© um Notebook Colab robusto, que executa todo o pipeline em sequÃªncia, sem dependÃªncia manual.
- PrÃ³ximos Passos Derivados Naturalmente

Generalizar para todos os mÃ³dulos

Criar proxies IFC simples/complexos

Integrar coeficientes SINAPI

Conectar geraÃ§Ã£o via IA (prompt â†’ asset)

Automatizar execuÃ§Ã£o via Codex

10.
- ConclusÃ£o Final

O chat â€œNotebook Colab IFC GLBâ€, com seu Ãºltimo notebook funcional, representa:

âœ… A primeira implementaÃ§Ã£o real, funcional e comprovada do pipeline BIM do Aurion BIM.
- Esse notebook deve ser tratado como:

Documento tÃ©cnico base

Pipeline oficial

FundaÃ§Ã£o do SaaS

Projeto Aurion BIM â€“ Documento TÃ©cnico Definitivo

SumÃ¡rio

VisÃ£o Geral do Produto

Arquitetura TÃ©cnica do Sistema
  2.1.
- Saturno â€“ OrÃ§amento 5D (Custos SINAPI)
  3.3.
- Minerva â€“ InteligÃªncia Artificial Assistiva

Pipeline de AutomaÃ§Ã£o (Codex)

Possibilidades de Aprimoramento

ReferÃªncias e Acesso Ã  DocumentaÃ§Ã£o

1.
- Por exemplo: primeiro usuarios e projetos, depois saturno (que carrega a base SINAPI necessÃ¡ria aos demais), seguido dos mÃ³dulos de projeto (vesta, vulcano, etc.) e por fim minerva.
- 3.1 MÃ³dulos de NÃºcleo: UsuÃ¡rios e Projetos

UsuÃ¡rios: ResponsÃ¡vel pela gestÃ£o de contas de usuÃ¡rios do sistema (admin, arquitetos, engenheiros, etc.).
- 3.2 Saturno â€“ OrÃ§amento 5D (Custos SINAPI)

O mÃ³dulo Saturno corresponde ao orÃ§amento da construÃ§Ã£o (5Âª dimensÃ£o BIM).
- Ele integra a base SINAPI (Sistema Nacional de Pesquisa de Custos e Ãndices da ConstruÃ§Ã£o Civil) para calcular automaticamente os custos dos elementos modelados.
- Sua principal funÃ§Ã£o Ã© traduzir cada elemento BIM (parede, viga, instalaÃ§Ã£o, etc.) em composiÃ§Ãµes e insumos SINAPI e assim obter quantitativos e preÃ§os atualizados.
- Base de Dados SINAPI: Foi implementado um processo de ETL para ingestÃ£o das planilhas oficiais do SINAPI (versÃ£o setembro/2025 fornecida).
- Com isso, o Aurion BIM dispÃµe internamente de um â€œSINAPI localâ€ para consultas rÃ¡pidas de custos.
- Mapeamento IFCâ€“SINAPI: Cada classe de elemento BIM nos mÃ³dulos possui um atributo de cÃ³digo SINAPI ou composiÃ§Ã£o associada.
- Durante a fase de populaÃ§Ã£o, foram gerados mapeamentos JSON sugerindo cÃ³digos SINAPI base para cada tipo de componente padrÃ£o.
- Internamente, essa rota consulta a tabela SINAPI correspondente e multiplica pelo quantitativo (Ã¡rea, volume ou unidade) do elemento.
- No entanto, a carga inicial do SINAPI (ETL) foi executada offline via script e poderia ser movida para um engine se necessÃ¡rio.
- A memÃ³ria consumida pela base SINAPI Ã© significativa (~30MB SQLite), mas comporta-se bem no Space.
- Quando o usuÃ¡rio cria, por exemplo, uma tubulaÃ§Ã£o entre dois pontos, o backend registra e pede ao engine para traÃ§ar o caminho 3D â€“ isso envolve detectar furos em lajes/paredes e posicionar conectores.
- TambÃ©m interage com Saturno via associaÃ§Ã£o de cÃ³digos SINAPI a tubos/conexÃµes (o script Saturno inclui categorias de hidrÃ¡ulica com preÃ§os de tubos PVC, conexÃµes etc., entÃ£o cada trecho calculado pode ter custo imediato).
- Para iluminaÃ§Ã£o, faz dimensionamento similar considerando 60 VA por ponto padrÃ£o ou conforme lÃ¢mpada.
- TambÃ©m faz cÃ¡lculo de comprimentos e atualiza a tabela de materiais (metros de cabo por bitola).
- Para nÃ£o sobrecarregar a cena 3D, o engine gera representaÃ§Ãµes simplificadas (proxy) para visualizaÃ§Ã£o em tempo real, mas mantÃ©m links para modelos detalhados a serem usados sÃ³ em render final se preciso.
- AlÃ©m disso, o engine realiza as verificaÃ§Ãµes de ergonomia: valida se hÃ¡ espaÃ§o de circulaÃ§Ã£o de pelo menos 0,80 m entre mÃ³veis, se uma porta abre sem esbarrar em um mÃ³vel, se postos de trabalho atendem Ã s distÃ¢ncias recomendadas etc.
- IntegraÃ§Ã£o: Lares naturalmente depende da arquitetura (Vesta) â€“ sÃ³ faz sentido apÃ³s ambientes definidos.


### SugestÃµes para enriquecer o mÃ³dulo

- Gerador paramÃ©trico de elementos (paredes/lajes/aberturas) a partir de presets
- Validador IFC: checagem de propriedades mÃ­nimas e classificaÃ§Ã£o (IfcClass/psets)

## Vulcano

**Prioridade:** P2


### Endpoints (contratos + encontrados)

- `GET /capabilities`
- `GET /health`
- `GET /legal/commercial`
- `GET /legal/privacy`
- `GET /legal/product-spec`
- `GET /legal/terms`
- `POST /legal/accept`
- `POST /run (ou POST /jobs/submit)`
- `POST /vesta/elements`
- `POST /vulcano/pilares`


### FunÃ§Ãµes/Responsabilidades (do Codex, best-effort)

- Registrar aceites de usuÃ¡rios
- Converter falhas de fetch em erro 502 controlado
- # DOCUMENTO CODEX AURION BIM â€“ V9  
**Guia-mestre de populaÃ§Ã£o automÃ¡tica dos mÃ³dulos + SINAPI**

## 1.
- Um **mapa estruturado das fontes de dados**, especialmente as planilhas **SINAPI 2025_09**.
- **Dicas de schema e formato de saÃ­da** para o Codex ao gerar:
   - modelos de dados (backend),
   - rotas de API (FastAPI),
   - elementos IFC/3D,
   - presets de UI (frontend),
   - vÃ­nculos com SINAPI (custos, composiÃ§Ãµes, coeficientes).
- Um **guia por mÃ³dulo** (Vesta, Vulcano, Netuno, etc) com:
   - escopo,
   - tipos de entidades,
   - como usar SINAPI para cada mÃ³dulo,
   - estrutura JSON esperada do Codex.
- Qualquer modelo (Codex / Minerva / Engine) **deve usar o v8 como fonte principal de conteÃºdo funcional**, e o v9 como **especificaÃ§Ã£o de formato e amarraÃ§Ã£o com SINAPI**.
- SINAPI â€“ Planilhas oficiais 09/2025

As planilhas SINAPI usadas neste projeto sÃ£o:

1.
- - ExtraÃ§Ã£o de **cÃ³digos SINAPI**, **descriÃ§Ãµes**, **unidades** e **custos**.
- - DefiniÃ§Ã£o de como o Aurion BIM deve:
  - medir quantitativos (mÂ², mÂ³, m, un, kg),
  - mapear elementos BIM â†” itens SINAPI,
  - aplicar coeficientes (famÃ­lias, mÃ£o de obra, manutenÃ§Ã£o).
- Sempre incluir sinapi_links para qualquer elemento cujo custo dependa de SINAPI.
- O campo engine_3d_primitives deve ser desenhado para funcionar como proxy 3D:

pouco polÃ­gono,

parÃ¢metros claros (altura, largura, espessura),

compatÃ­vel com exportaÃ§Ã£o IFC.
- Mapeamento SINAPI â†’ Aurion BIM

Esta seÃ§Ã£o orienta como o Codex deve usar as planilhas SINAPI para cada famÃ­lia de elementos.
- Arquivo SINAPI_familias_e_coeficientes_2025_09.xlsx â€“ Coeficientes

Uso:

Para qualquer item de custo, o Codex deve:

Identificar a famÃ­lia da composiÃ§Ã£o.
- Minerva deve ser capaz de responder:

â€œQual o custo de manutenÃ§Ã£o em 10 anos para este sistema de fachada / cobertura / piscina / instalaÃ§Ã£o elÃ©trica?â€

5.
- O Codex deve cruzar estas instruÃ§Ãµes com o conteÃºdo detalhado do DOCUMENTO_CODEX_FULL_v8.rtf.
- Cada entidade deve ter:

parÃ¢metros geomÃ©tricos,

materiais,

vÃ­nculo com cÃ³digo SINAPI (quando aplicÃ¡vel).
- SINAPI:

Usar SINAPI_ReferÃªncia_2025_09.xlsx (aba AnalÃ­tico / AnalÃ­tico com Custo) para:

alvenaria,

revestimentos cerÃ¢micos,

pisos,

esquadrias.
- Schema recomendado (alÃ©m dos campos padrÃ£o da seÃ§Ã£o 3):

ifc_entities deve incluir:

wall_types, door_types, window_types, slab_types, floor_finish_types.
- sinapi_links deve conter termos como:

"alvenaria bloco ceramico", "revestimento ceramico", "contramarco aluminio", "janela vidro".
- MÃ³dulo Minerva â€“ Assistente tÃ©cnico / RAG + SINAPI

Responder perguntas:

dimensionamento,

comparaÃ§Ãµes de soluÃ§Ãµes,

custo por mÂ² / por tipologia,

manutenÃ§Ã£o, ciclo de vida.
- IntegraÃ§Ã£o com:

docs de normas tÃ©cnicas,

SINAPI normalizado,

outputs dos demais mÃ³dulos.
- Demais mÃ³dulos (resumo)

Para os demais mÃ³dulos, o Codex deve seguir a mesma lÃ³gica geral:

Mercurio / Hermes â€“ integraÃ§Ãµes, automaÃ§Ãµes externas, marketplace:

Modelos de IntegrationConfig, Webhook, ExternalService.
- Uso de SINAPI em serviÃ§os de terraplenagem, contenÃ§Ã£o.
- Flora â€“ paisagismo:

IFC genÃ©rico para elementos vegetais (proxies),

SINAPI para pisos externos, mobiliÃ¡rio urbano, etc.
- PrÃ³ximos Passos Derivados Naturalmente

Generalizar para todos os mÃ³dulos

Criar proxies IFC simples/complexos

Integrar coeficientes SINAPI

Conectar geraÃ§Ã£o via IA (prompt â†’ asset)

Automatizar execuÃ§Ã£o via Codex

10.
- ConclusÃ£o Final

O chat â€œNotebook Colab IFC GLBâ€, com seu Ãºltimo notebook funcional, representa:

âœ… A primeira implementaÃ§Ã£o real, funcional e comprovada do pipeline BIM do Aurion BIM.
- Esse notebook deve ser tratado como:

Documento tÃ©cnico base

Pipeline oficial

FundaÃ§Ã£o do SaaS

Projeto Aurion BIM â€“ Documento TÃ©cnico Definitivo

SumÃ¡rio

VisÃ£o Geral do Produto

Arquitetura TÃ©cnica do Sistema
  2.1.
- Saturno â€“ OrÃ§amento 5D (Custos SINAPI)
  3.3.
- Minerva â€“ InteligÃªncia Artificial Assistiva

Pipeline de AutomaÃ§Ã£o (Codex)

Possibilidades de Aprimoramento

ReferÃªncias e Acesso Ã  DocumentaÃ§Ã£o

1.
- OrÃ§amento 5D Automatizado com SINAPI: integraÃ§Ã£o na

enticaÃ§Ã£o e AutorizaÃ§Ã£o: O mÃ³dulo usuarios/ implementa autenticaÃ§Ã£o JWT e controle de acesso por perfis (admin, arquiteto, engenheiro, etc.).
- Por exemplo: primeiro usuarios e projetos, depois saturno (que carrega a base SINAPI necessÃ¡ria aos demais), seguido dos mÃ³dulos de projeto (vesta, vulcano, etc.) e por fim minerva.
- 3.1 MÃ³dulos de NÃºcleo: UsuÃ¡rios e Projetos

UsuÃ¡rios: ResponsÃ¡vel pela gestÃ£o de contas de usuÃ¡rios do sistema (admin, arquitetos, engenheiros, etc.).
- O motor de regras faz checagens da norma de arenas (seguranÃ§a, rotas de fuga, banheiros por pÃºblico, etc.), auxiliando o projetista.
- HÃ¡ uma fun

uidades na importaÃ§Ã£o (por exemplo, se um IFC nÃ£o traz cÃ³digo SINAPI, Minerva pode inferir pelo nome do objeto qual composiÃ§Ã£o atribuir).
- vem associada a um cÃ³digo SINAPI e descriÃ§Ã£o de composiÃ§Ã£o (e tambÃ©m referÃªncias normativas pertinentes).
- Exemplo: Ao lanÃ§ar uma porta ou janela, alÃ©m das dimensÃµes, o objeto carrega atributos como cÃ³digo SINAPI correspondente (madeira ou alumÃ­nio, etc.), unidade de medida, preÃ§o de referÃªncia e link para norma de desempenho aplicÃ¡vel.
- Ao modelar peÃ§as como pias, vasos sanitÃ¡rios etc., jÃ¡ sugere ou vincula os cÃ³digos SINAPI correspondentes (por ex., bacia sanitÃ¡ria completa, sifÃ£o, torneiras), para que o orÃ§amento seja alimentado em paralelo.
- AlÃ©m disso, por usar padrÃµes abertos (IFC) e base de custos pÃºblica (SINAPI), o Aurion BIM evita lock-in e produz saÃ­das que podem ser conferidas de forma independente.
- Cada mÃ³dulo registra suas rotas sob um prefixo, geralmente o nome do mÃ³dulo.
- O main.py tambÃ©m configura CORS (permitindo o frontend especÃ­fico), middleware de autenticaÃ§Ã£o (buscando token JWT nas requisiÃ§Ãµes) e qualquer inicializaÃ§Ã£o necessÃ¡ria (ex: carregar dados iniciais do SINAPI se o banco estiver vazio).
- E57, PLY) para servi\e7os futuros de *Scan to BIM* (ainda n\e3o totalmente implementado, mas no planejamento).\\ato da importa\e7\e3o, ap\f3s ler os dados brutos, o **Merc\fario faz a convers\e3o para o modelo IFC interno**.
- Quais s\e3o os planos para recursos

inar, IA assistente, or\e7amento SINAPI) j\e1 est\e1 acess\edvel sem custos.
- Coordena com arquitetura (Vesta) e estruturas (Vulcano) para evitar conflitos (ex.: raÃ­zes de Ã¡rvores muito prÃ³ximas de fundaÃ§Ãµes sÃ£o sinalizadas).
- AuxÃ­lio no uso do SINAPI: Minerva pode sugerir cÃ³digos de insumo/composiÃ§Ã£o para elementos modelados, garantindo aderÃªncia ao banco de preÃ§os.
- SeguranÃ§a e aprendizado: registra o histÃ³rico de comandos e interaÃ§Ãµes (audit log) e aprende com correÃ§Ãµes do usuÃ¡rio para refinar futuras sugestÃµes.
- Mapeamento de MÃ³dulos e Funcionalidades (fonte oficial)\\

A seguir, instruÃ§Ãµes que o Codex deve usar para popular \todos\os mÃ³dulos e subfunÃ§Ãµes.
- \ReferÃªncia:?:contentReference[oaicite:1]\index=1\\\

\7.3 Saturno (SINAPI 5D)\ ETL SINAPI, normalizaÃ§Ã£o insumos, associaÃ§Ã£o cÃ³digos a elementos BIM, BDI/encargos, cenÃ¡rios de custo, planilhas XLSX, PDF orÃ§amento, exportaÃ§Ã£o 5D.
- \ReferÃªncia:?:contentReference[oaicite:12]\index=12\\\

\7.14 Minerva (IA TÃ©cnica)\ prompt-to-IFC, conformidade (NBR/SINAPI), colisÃµes, relatÃ³rios, chat tÃ©cnico, renders SDXL, interpretaÃ§Ã£o PDF/DWG/IFC.
- \ReferÃªncia:?:contentReference[oaicite:13]\index=13\\\

\7.15 Lares (Marcenaria/Interiores)\ cozinhas/closets paramÃ©tricos, ferragens/materiais, planos de corte CNC (DXF/SVG), integraÃ§Ã£o SINAPI, render IA.
- Saturno (OrÃ§amento e Custos  SINAPI 5D)

DescriÃ§Ã£o: ETL, cÃ¡lculos e orÃ§amentos 5D.
- ETL planilhas SINAPI (ReferÃªncia, FamÃ­lias, MÃ£o de Obra, ManutenÃ§Ãµes);

NormalizaÃ§Ã£o de insumos e composiÃ§Ãµes;

AssociaÃ§Ã£o de cÃ³digos SINAPI ?
- ReferÃªncias: SINAPI  Metodologias e Conceitos (10Âª ed.) e CÃ¡lculos e ParÃ¢metros (7Âª ed.).
- Endpoints /saturno/etl, /saturno/precos, /saturno/sinapi/\codigo\.
- Minerva (IA e AutomaÃ§Ã£o BIM)

ImportaÃ§Ã£o e interpretaÃ§Ã£o de arquivos (DWG, IFC, SKP);

GeraÃ§Ã£o procedural de modelos via IA;

CorreÃ§Ã£o automÃ¡tica de inconsistÃªncias normativas;

Aprendizado contÃ­nuo com logs e RAG.
- Backend (API e OrquestraÃ§Ã£o)

Endpoints principais /run, /status, /health;

ExecuÃ§Ã£o e monitoramento do pipeline Codex;

Commit e rollback automatizados.
- Executar ETL SINAPI antes do mÃ³dulo Saturno.
- Ferramenta para projeto de forros de gesso e sancas alem de f

 (EficiÃªncia EnergÃ©tica)

CAIXA  SINAPI (Metodologias e CÃ¡lculos 2025)

Apostilas Revit, Eberick, Hydros, Lumine

9.


### SugestÃµes para enriquecer o mÃ³dulo

- PrÃ©-dimensionamento estrutural e checagem normativa bÃ¡sica (sÃ³ alertas na fase inicial)
- ExtraÃ§Ã£o de quantitativos estruturais e integraÃ§Ã£o com Saturno

## Juno

**Prioridade:** P3


### Endpoints (contratos + encontrados)

- `POST /run (ou POST /jobs/submit)`


### FunÃ§Ãµes/Responsabilidades (do Codex, best-effort)

- (NÃ£o identificado explicitamente no Codex consolidado â€” revisar e completar)


## Mercurio

**Prioridade:** P3


### Endpoints (contratos + encontrados)

- `GET /mercurio/exportDWG.`
- `POST /mercurio/importIFC`
- `POST /run (ou POST /jobs/submit)`


### FunÃ§Ãµes/Responsabilidades (do Codex, best-effort)

- MÃ³dulo Minerva â€“ Assistente tÃ©cnico / RAG + SINAPI

Responder perguntas:

dimensionamento,

comparaÃ§Ãµes de soluÃ§Ãµes,

custo por mÂ² / por tipologia,

manutenÃ§Ã£o, ciclo de vida.
- IntegraÃ§Ã£o com:

docs de normas tÃ©cnicas,

SINAPI normalizado,

outputs dos demais mÃ³dulos.
- Demais mÃ³dulos (resumo)

Para os demais mÃ³dulos, o Codex deve seguir a mesma lÃ³gica geral:

Mercurio / Hermes â€“ integraÃ§Ãµes, automaÃ§Ãµes externas, marketplace:

Modelos de IntegrationConfig, Webhook, ExternalService.
- Uso de SINAPI em serviÃ§os de terraplenagem, contenÃ§Ã£o.
- Flora â€“ paisagismo:

IFC genÃ©rico para elementos vegetais (proxies),

SINAPI para pisos externos, mobiliÃ¡rio urbano, etc.
- SINAPI: sistemas de piscina, impermeabilizaÃ§Ã£o.
- Stadium â€“ quadras, arenas:

Elementos esportivos, marcaÃ§Ãµes, alambrados,

SINAPI: pisos esportivos, mobiliÃ¡rio, iluminaÃ§Ã£o especial.
- SINAPI: sistemas de fachada, esquadrias especiais.
- InstruÃ§Ãµes finais para o Codex Trainer

Usar DOCUMENTO_CODEX_FULL_v8.rtf como descriÃ§Ã£o funcional de tudo que o Aurion BIM faz.
- garantindo que o projeto final esteja coordenadoâ€ â€“ isso inclui a IA resolver ambiguidades na importaÃ§Ã£o (por exemplo, se um IFC nÃ£o traz cÃ³digo SINAPI, Minerva pode inferir pelo nome do objeto qual composiÃ§Ã£o atribuir).
- Cada mÃ³dulo registra suas rotas sob um prefixo, geralmente o nome do mÃ³dulo.

## Atena

**Prioridade:** P3


### Endpoints (contratos + encontrados)

- `POST /run (ou POST /jobs/submit)`


### FunÃ§Ãµes/Responsabilidades (do Codex, best-effort)

- (NÃ£o identificado explicitamente no Codex consolidado â€” revisar e completar)


## Hefesto

**Prioridade:** P3


### Endpoints (contratos + encontrados)

- `POST /run (ou POST /jobs/submit)`


### FunÃ§Ãµes/Responsabilidades (do Codex, best-effort)

- (NÃ£o identificado explicitamente no Codex consolidado â€” revisar e completar)

