# Aurion BIM — Módulos e Funções (extraído do Codex)

Gerado em 2026-03-02T12:00:10Z a partir de `AURION_CODEX_FONTE_DE_VERDADE_UNIFICADA.md`.

> Observação: extração automática (heurística). Onde houver lacunas, marquei como "revisar e completar".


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


### Funções/Responsabilidades (do Codex, best-effort)

- Registrar aceites de usuários
- Este relatório pode ser utilizado como **documento base de alinhamento técnico do pipeline Aurion BIM**.
- │ (Arquitetura) │ (Hidráulica)  │ (Orçamento)   │
└───────────────┴───────────────┴───────────────┘
  ↓
Modelo IFC Central + Banco SINAPI

Nesse ecossistema, a IA Minerva é o cérebro cognitivo.
- Ela é:

🔹 Copiloto BIM (linguagem natural → ações técnicas),

🔹 Orquestradora de conhecimento (docs, normas, código, SINAPI),

🔹 Intérprete de intenção do usuário,

🔹 Interface cognitiva entre usuário humano e backend técnico.
- Esse notebook não é experimental, ele é parte do pipeline oficial.
- RELATÓRIO TÉCNICO CONSOLIDADO
PIPELINE “NOTEBOOK COLAB IFC → GLB”

Projeto: Aurion BIM
Chat de referência: Notebook Colab IFC GLB
Status: ✅ Pipeline funcional validado em ambiente real (Colab)

1.
- O treinamento é por RAG técnico (bases separadas por domínio), não “treinar tudo no modelo base”.
- Fase inicial recomendada: Minerva Leitura (RAG com PDFs e SINAPI, respondendo perguntas técnicas sem alterar modelo ainda).
- ## 2) Objetivo desta retomada
Reconstruir ambiente e scaffolds em uma nova máquina e voltar ao ponto funcional mais avançado:

PRIORIDADE 1: Saturno (SINAPI) estável (ETL + DB + índices + E2E + export).
- PRIORIDADE 3: Minerva Fase 1 (RAG técnico) conectando consultas, principalmente SINAPI


### Sugestões para enriquecer o módulo

- Rate limiting e quotas por plano (SaaS) + auditoria por request
- Job queue opcional (Redis/RQ/Celery) para orquestração assíncrona de pipelines longos
- Catálogo de Engines (registry) versionado + compatibilidade de contrato
- Tracing distribuído (OpenTelemetry) e correlação de logs por job_id
- Feature flags para liberar módulos por tenant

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


### Funções/Responsabilidades (do Codex, best-effort)

- gerar toda a geometria em **Colab + Blender**;
- Converter falhas de fetch em erro 502 controlado
- # DOCUMENTO CODEX AURION BIM – V9  
**Guia-mestre de população automática dos módulos + SINAPI**

## 1.
- Um **mapa estruturado das fontes de dados**, especialmente as planilhas **SINAPI 2025_09**.
- **Dicas de schema e formato de saída** para o Codex ao gerar:
   - modelos de dados (backend),
   - rotas de API (FastAPI),
   - elementos IFC/3D,
   - presets de UI (frontend),
   - vínculos com SINAPI (custos, composições, coeficientes).
- Um **guia por módulo** (Vesta, Vulcano, Netuno, etc) com:
   - escopo,
   - tipos de entidades,
   - como usar SINAPI para cada módulo,
   - estrutura JSON esperada do Codex.
- Qualquer modelo (Codex / Minerva / Engine) **deve usar o v8 como fonte principal de conteúdo funcional**, e o v9 como **especificação de formato e amarração com SINAPI**.
- SINAPI – Planilhas oficiais 09/2025

As planilhas SINAPI usadas neste projeto são:

1.
- Sempre incluir sinapi_links para qualquer elemento cujo custo dependa de SINAPI.
- O campo engine_3d_primitives deve ser desenhado para funcionar como proxy 3D:

pouco polígono,

parâmetros claros (altura, largura, espessura),

compatível com expo

o.
- Flora – paisagismo:

IFC genérico para elementos vegetais (proxies),

SINAPI para pisos externos, mobiliário urbano, etc.
- SINAPI: sistemas de piscina, impermeabilização.
- Stadium – quadras, arenas:

Elementos esportivos, marcações, alambrados,

SINAPI: pisos esportivos, mobiliário, iluminação especial.
- SINAPI: sistemas de fachada, esquadrias especiais.
- Instruções finais para o Codex Trainer

Usar DOCUMENTO_CODEX_FULL_v8.rtf como descrição funcional de tudo que o Aurion BIM faz.
- Usar este DOCUMENTO_CODEX_FULL_v9.md como:

referência de mapeamento SINAPI,

especificação de schemas e estrutura de saída por módulo.
- ### 5.4 Aplicação de revestimentos

* O frontend aplica visualmente a textura
* O backend registra apenas o vínculo:

* Elemento ↔ Material

Entidade de vínculo:

* element_id
* material_id
* tipo de aplicação

## 6.
- Este relatório pode ser utilizado como **documento base de alinhamento técnico do pipeline Aurion BIM**.
- │ (Arquitetura) │ (Hidráulica)  │ (Orçamento)   │
└───────────────┴───────────────┴───────────────┘
  ↓
Modelo IFC Central + Banco SINAPI

Nesse ecossistema, a IA Minerva é o cérebro cognitivo.
- Ela é:

🔹 Copiloto BIM (linguagem natural → ações técnicas),

🔹 Orquestradora de conhecimento (docs, normas, código, SINAPI),

🔹 Intérprete de intenção do usuário,

🔹 Interface cognitiva entre usuário humano e backend técnico.
- Esse notebook não é experimental, ele é parte do pipeline oficial.
- Próximos Passos Derivados Naturalmente

Generalizar para todos os módulos

Criar proxies IFC simples/complexos

Integrar coeficientes SINAPI

Conectar geração via IA (prompt → asset)

Automatizar execução via Codex

10.
- Conclusão Final

O chat “Notebook Colab IFC GLB”, com seu último notebook funcional, representa:

✅ A primeira implementação real, funcional e comprovada do pipeline BIM do Aurion BIM.
- Esse notebook deve ser tratado como:

Documento técnico base

Pipeline oficial

Fundação do SaaS

Projeto Aurion BIM – Documento Técnico Definitivo

Sumário

Visão Geral do Produto

Arquitetura Técnica do Sistema
  2.1.
- Saturno – Orçamento 5D (Custos SINAPI)
  3.3.
- Apolo – Solar Fotovoltaico (Sis

mado implicitamente

Nem todos os assets geram na primeira rodada

Pipeline já prevê fila e retry

Essas limitações já foram absorvidas no design.
- Minerva – Inteligência Artificial Assistiva

Pipeline de Automação (Codex)

Possibilidades de Aprimoramento

Referências e Acesso à Documentação

1.
- Por exemplo: primeiro usuarios e projetos, depois saturno (que carrega a base SINAPI necessária aos demais), seguido dos módulos de projeto (vesta, vulcano, etc.) e por fim minerva.
- 3.1 Módulos de Núcleo: Usuários e Projetos

Usuários: Responsável pela gestão de contas de usuários do sistema (admin, arquitetos, engenheiros, etc.).
- 3.2 Saturno – Orçamento 5D (Custos SINAPI)

O módulo Saturno corresponde ao orçamento da construção (5ª dimensão BIM).
- Ele integra a base SINAPI (Sistema Nacional d

usuário com role engenheiro pode confirmar dimensionamentos estruturais em Vulcano).
- Ele integra a base SINAPI (Sistema Nacional de Pesquisa de Custos e Índices da Construção Civil) para calcular automaticamente os custos dos elementos modelados.
- Sua principal função é traduzir cada elemento BIM (parede, viga, instalação, etc.) em composições e insumos SINAPI e assim obter quantitativos e preços atualizados.
- Base de Dados SINAPI: Foi implementado um processo de ETL para ingestão das planilhas oficiais do SINAPI (versão setembro/2025 fornecida).
- Mapeamento IFC–SINAPI: Cada classe de elemento BIM nos módulos possui um atributo de código SINAPI ou composição associada.
- Durante a fase de população, foram gerados mapeamentos JSON sugerindo códigos SINAPI base para cada tipo de componente padrão.
- Internamente, essa rota consulta a tabela SINAPI correspondente e multiplica pelo quantitativo (área, volume ou unidade) do elemento.
- No entanto, a carga inicial do SINAPI (ETL) foi executada offline via script e poderia ser movida para um engine se necessário.
- A memória consumida pela base SINAPI é significativa (~30MB SQLite), mas comporta-se bem no Space.
- Ele foi nomeado em homenagem a Vesta (deusa romana 

digos SINAPI base para cada tipo de componente padrão.
- Também interage com Saturno via associação de códigos SINAPI a tubos/conexões (o script Saturno inclui categorias de hidráulica com preços de tubos PVC, conexões etc., então cada trecho calculado pode ter custo imediato).
- O backend geren

ambém faz cálculo de comprimentos e atualiza a tabela de materiais (metros de cabo por bitola).
- Em Saturno, Apolo associa os códigos SINAPI: há itens de placa solar, estrutura de suporte, inversor, cabeamento CC e CA, etc.
- O engine consulta Saturno para obter custos: há composições SINAPI para “m² de piscina em concreto” e ele consegue estimar baseando no volume ou área.
- Além disso, o engine realiza as verificações de ergonomia: valida se há espaço de circulação de pelo menos 0,80 m entre móveis, se uma porta abre sem esbarrar em um móvel, se postos de trabalho atendem às distâncias recomendadas etc.
- Integração: Lares naturalmente depende da arquitetura (Vesta) – só faz sentido após ambientes definidos.
- De qualquer forma, Topos devolve volumes de terra a remover ou adicionar, permitindo que Saturno orce o custo de movimentação de terra (há composições de “m³ de corte de terra em solo” no SINAPI).
- garantindo que o projeto final esteja coordenado” – isso inclui a IA resolver ambiguidades na importação (por exemplo, se um IFC não traz código SINAPI, Minerva pode inferir pelo nome do objeto qual composição atribuir).
- Além disso, possui uma base de conhecimento construída a partir de manuais (ex.: partes relevantes dos manuais do Revit, QiBuilder, Hydros, normas ABNT e documentos SINAPI foram ingeridos e indexados).
- Quando o usuário faz uma pergunta, Minerva realiza uma busca interna nessa base e retorna uma resposta contextualizada (arquitetura de Retrieval-Augmented Generation – RAG básica).
- Por exemplo, ao entender o comando “gere um prédio de 2 andares”, ela programaticamente faz requisições para /vesta/paredes repetidas vezes construindo salas, etc.
- Pipeline de Automação (Codex)

Um diferencial do Aurion BIM é sua capacidade de auto-evolução, isto é, o uso de IA para gerar partes do próprio sistema.
- Foi implementado um pipeline de automação (codinome Codex) que realiza extração de conhecimento, geração de código e deploy para os Spaces de forma orquestrada e segura.
- Esse pipeline é utilizado tanto para criar novos módulos rapidamente quanto para manter a documentação atualizada de forma dinâmica.
- As etapas do pipeline Codex podem ser descritas assim:

Extração: Reunir informações de entrada – inclui prompts do usuário (chats de projeto), dados técnicos (manuais, normas), estado atual do código e dados configurados em repositório.
- O pipeline Codex de automação também está documentado e disponível no Space Aurion BIM Codex, incluindo endpoints de geração automatizada.
- O SINAPI (Sistema Nacional de Pesquisa de Custos e Índices da Construção) é usado como base de dados de custos para orçamentação integrada ao BIM.
- O backend pode usar um banco de dados PostgreSQL (ou SQLite para simplicidade) para persistir dados de usuários, projetos, componentes BIM e principalmente a base SINAPI.
- Também faz a conversão de formatos externos.
- Pipeline de Deploy: A implantação utiliza Hugging Face Spaces gratuitos, dividindo em quatro aplicativos dentro da organização cadeng: aurion-bim-backend, aurion-bim-frontend, aurion-bim-engine e aurion-bim-minerva.


### Sugestões para enriquecer o módulo

- Wizard de pipeline (Orçamento → Validação → Exportação) com status em tempo real
- Biblioteca de templates de projeto (tipologias) e presets brasileiros
- Comparador de versões de orçamento (diff) e exportação para Excel/PDF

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


### Funções/Responsabilidades (do Codex, best-effort)

- gerar toda a geometria em **Colab + Blender**;
- Registrar aceites de usuários
- Converter falhas de fetch em erro 502 controlado
- # DOCUMENTO CODEX AURION BIM – V9  
**Guia-mestre de população automática dos módulos + SINAPI**

## 1.
- Um **mapa estruturado das fontes de dados**, especialmente as planilhas **SINAPI 2025_09**.
- **Dicas de schema e formato de saída** para o Codex ao gerar:
   - modelos de dados (backend),
   - rotas de API (FastAPI),
   - elementos IFC/3D,
   - presets de UI (frontend),
   - vínculos com SINAPI (custos, composições, coeficientes).
- Um **guia por módulo** (Vesta, Vulcano, Netuno, etc) com:
   - escopo,
   - tipos de entidades,
   - como usar SINAPI para cada módulo,
   - estrutura JSON esperada do Codex.
- Qualquer modelo (Codex / Minerva / Engine) **deve usar o v8 como fonte principal de conteúdo funcional**, e o v9 como **especificação de formato e amarração com SINAPI**.
- SINAPI – Planilhas oficiais 09/2025

As planilhas SINAPI usadas neste projeto são:

1.
- - Extração de **códigos SINAPI**, **descrições**, **unidades** e **custos**.
- - Definição de como o Aurion BIM deve:
  - medir quantitativos (m², m³, m, un, kg),
  - mapear elementos BIM ↔ itens SINAPI,
  - aplicar coeficientes (famílias, mão de obra, manutenção).
- Mapeamento SINAPI → Aurion BIM

Esta seção orienta como o Codex deve usar as planilhas SINAPI para cada família de elementos.
- Arquivo SINAPI_familias_e_coeficientes_2025_09.xlsx – Coeficientes

Uso:

Para qualquer item de custo, o Codex deve:

Identificar a família da composição.
- Minerva deve ser capaz de responder:

“Qual o custo de manutenção em 10 anos para este sistema de fachada / cobertura / piscina / instalação elétrica?”

5.
- O Codex deve cruzar estas instruções com o conteúdo detalhado do DOCUMENTO_CODEX_FULL_v8.rtf.
- Cada entidade deve ter:

parâmetros geométricos,

materiais,

vínculo com código SINAPI (quando aplicável).
- SINAPI:



serviços (ex: alvenaria, reboco, revestimento, instalações, concretos).
- SINAPI:

Usar SINAPI_Referência_2025_09.xlsx (aba Analítico / Analítico com Custo) para:

alvenaria,

revestimentos cerâmicos,

pisos,

esquadrias.
- Schema recomendado (além dos campos padrão da seção 3):

ifc_entities deve incluir:

wall_types, door_types, window_types, slab_types, floor_finish_t

lares, vigas, lajes, blocos).
- Módulo Minerva – Assistente técnico / RAG + SINAPI

Responder perguntas:

dimensionamento,

comparações de soluções,

custo por m² / por tipologia,

manutenção, ciclo de vida.
- Integração com:

docs de normas técnicas,

SINAPI normalizado,

outputs dos demais módulos.
- Demais módulos (resumo)

Para os demais módulos, o Codex deve seguir a mesma lógica geral:

Mercurio / Hermes – integrações, automações externas, marketplace:

Modelos de IntegrationConfig, Webhook, ExternalService.
- Uso de SINAPI em serviços de terraplenagem, contenção.
- Flora – paisagismo:

IFC genérico para elementos vegetais (proxies),

SINAPI para pisos externos, mobiliário urbano, etc.
- SINAPI: siste

IfcPipeSegment, IfcFlowFitting, IfcFlowTerminal, IfcTank.
- SINAPI: sistemas de piscina, impermeabilização.
- Stadium – quadras, arenas:

Elementos esportivos, marcações, alambrados,

SINAPI: pisos esportivos, mobiliário, iluminação especial.
- Di

end_views, engine_3d_primitives, sinapi_links, validation_rules;

sempre referenciar ao menos uma tabela SINAPI no campo sinapi_links para elementos que possuem custo.
- Este relatório pode ser utilizado como **documento base de alinhamento técnico do pipeline Aurion BIM**.
- │ (Arquitetura) │ (Hidráulica)  │ (Orçamento)   │
└───────────────┴───────────────┴───────────────┘
  ↓
Modelo IFC Central + Banco SINAPI

Nesse ecossistema, a IA Minerva é o cérebro cognitivo.
- Ela é:

🔹 Copiloto BIM (linguagem natural → ações técnicas),

🔹 Orquestradora de conhecimento (docs, normas, código, SINAPI),

🔹 Intérprete de intenção do usuário,

🔹 Interface cognitiva entre usuário humano e backend técnico.
- 👉 Objetivo central:
Criar a BASE DEFINITIVA DE CONHECIMENTO DA MINERVA, alinhada ao Codex v8, ao backend real e ao pipeline Saa

ca oficial** para qualquer nova pessoa, parceiro ou equipe que venha a trabalhar no projeto.
- 👉 Objetivo central:
Criar a BASE DEFINITIVA DE CONHECIMENTO DA MINERVA, alinhada ao Codex v8, ao backend real e ao pipeline SaaS.
- Estratégia adotada (alto nível)

A solução foi dividida em 4 gran

o: Aurion BIM / Cadeng
Escopo: Inteligência Artificial, RAG, Backend SaaS, BIM, SINAPI

1.
- Etapa 1 — Varredura profunda (Deep Scan)
Fontes analisadas

Foram analisados trê


  ↓
Modelo IFC Central + Banco SINAPI

Nesse ecossistema, a IA Minerva é o cérebro cognitivo.
- Etapa 3 — Criação do RAG (Retrieval-Augmented Generation)
7.1 O que é o RAG no Aurion BIM

O RAG permite que a IA:

não invente respostas,

busque conhecimento real antes de responder,

cite trechos técnicos reais do projeto.
- Etapa 4 — Version

x;

não havia uma base única, organizada e pronta para IA;

não era possível treinar ou usar RAG de forma confiável.
- Etapa 4 — Versionamento no GitLab (governança)

Para garantir:

reprodutibilidade,

ras

, ao backend real e ao pipeline SaaS.
- Esse notebook não é experimental, ele é parte do pipeline oficial.
- RELATÓRIO TÉCNICO CONSOLIDADO
PIPELINE “NOTEBOOK COLAB IFC → GLB”

Projeto: Aurion BIM
Chat de referência: Notebook Colab IFC GLB
Status

efatos são o “cérebro consultável” da Minerva.
- RELATÓRIO TÉCNICO CONSOLIDADO
PIPELINE “NOTEBOOK COLAB IFC → GLB”

Projeto: Aurion BIM
Chat de referência: Notebook Colab IFC GLB
Status: ✅ Pipeline funcional validado em ambiente real (Colab)

1.
- Obj

do um Notebook Colab em célula única que:

clona automaticamente o repo aurion-bim-docs,

carrega a base definitiva,

ou reutiliza os artefatos já versionados,

testa consultas reais (JWT, FastAPI, SINAPI, IFC),

valida o RAG.
- Esse pipeline elimina dependência de:

Revit

AltoQi

Softwares proprietários

E cria a base real do VESTA Engine (biblioteca BIM própria).
- Próximos Passos Derivados Naturalmente

Generalizar para todos os módulos

Criar proxies IFC simples/complexos

Integrar coeficientes SINAPI

Conectar geração via IA (prompt → asset)

Automatizar execução via Codex

10.
- Conclusão Final

O chat “Notebook Colab IFC GLB”, com seu último notebook funcional, representa:

✅ A primeira implementação real, funcional e comprovada do pipeline BIM do Aurion BIM.
- Esse notebook deve ser tratado como:

Documento técnico base

Pipeline oficial

Fundação do SaaS

Projeto Aurion BIM – Documento Técnico Definitivo

Sumário

Visão Geral do Produto

Arquitetura Técnica do Sistema
  2.1.
- Saturno – Orçamento 5D (Custos SINAPI)
  3.3.
- Júpiter – Elé

B”, com seu último notebook funcional, representa:

✅ A primeira implementação real, funcional e comprovada do pipeline BIM do Aurion BIM.
- Minerva – Inteligência Artificial Assistiva

Pipeline de Automação (Codex)

Possibilidades de Aprimoramento

Referências e Acesso à Documentação

1.
- Orçamento 5D Automatizado com SINAPI: integração nativa com a base de custos SINAPI do Brasil, gerando quantitativos e custos em tempo real a partir do modelo.
- Automação via Codex: pipeline automatizado de geração de código dos módulos através de IA (OpenAI Codex/GPT), com deploy contínuo dos serviços em cloud.
- Por exemplo: primeiro usuarios e projetos, depois saturno (que carrega a base SINAPI n

de restrição do HF Spaces em usar variáveis de ambiente).
- Por exemplo: primeiro usuarios e projetos, depois saturno (que carrega a base SINAPI necessária aos demais), seguido dos módulos de projeto (vesta, vulcano, etc.) e por fim minerva.
- 3.1 Módulos de Núcleo: Usuários e Projetos

Usuários: Responsável pela gestão de contas de usuários do sistema (admin, arquitetos, engenheiros, etc.).
- Implementa autorização via roles (perfis) para controlar acesso às rotas dos mód

de, viga, instalação, etc.) em composições e insumos SINAPI e assim obter quantitativos e preços atualizados.
- Base de Dados SINAPI: Foi implementado um processo de ETL para ingestão das planilhas oficiais do SINAPI (versão setembro/2025 fornecida).
- Com isso, o Aurion BIM dispõe internamente de um “SINAPI local” para consultas rápidas de custos.
- Mapeamento IFC–SINAPI: Cada classe de elemento BIM nos módulos possui um atributo de código SINAPI ou composição associada.
- Durante a fase de população, foram gerados mapeamentos JSON sugerindo códigos SINAPI base para cada tipo de componente padrão.
- Internamente, essa rota consulta a tabela SINAPI correspondente e multiplica pelo quantitativo (área, volume ou unidade) do elemento.


### Sugestões para enriquecer o módulo

- RAG por domínio com seleção automática de coleções (normas, SINAPI, boas práticas)
- Ferramenta de auditoria: 'por que' uma regra foi aplicada (explicabilidade)
- Assistente de preenchimento de parâmetros BIM (não modelar, só sugerir) na Fase 1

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


### Funções/Responsabilidades (do Codex, best-effort)

- Registrar aceites de usuários
- Converter falhas de fetch em erro 502 controlado
- - Extração de **códigos SINAPI**, **descrições**, **unidades** e **custos**.
- - Definição de como o Aurion BIM deve:
  - medir quantitativos (m², m³, m, un, kg),
  - mapear elementos BIM ↔ itens SINAPI,
  - aplicar coeficientes (famílias, mão de obra, manutenção).
- Mapeamento SINAPI → Aurion BIM

Esta seção orienta como o Codex deve usar as planilhas SINAPI para cada família de elementos.
- Arquivo SINAPI_familias_e_coeficientes_2025_09.xlsx – Coeficientes

Uso:

Para qualquer item de custo, o Codex deve:

Identificar a família da composição.
- Minerva deve ser capaz de responder:

“Qual o custo de manutenção em 10 anos para este sistema de fachada / cobertura / piscina / instalação elétrica?”

5.
- O Codex deve cruzar estas instruções com o conteúdo detalhado do DOCUMENTO_CODEX_FULL_v8.rtf.
- Cada entidade deve ter:

parâmetros geométricos,

materiais,

vínculo com código SINAPI (quando aplicável).
- SINAPI:

Usar SINAP

ma, armadura, escavação, contenções.
- Módulo Minerva – Assistente técnico / RAG + SINAPI

Responder perguntas:

dimensionamento,

comparações de soluções,

custo por m² / por tipologia,

manutenção, ciclo de vida.
- Integração com:

docs de normas técnicas,

SINAPI normalizado,

outputs dos demais módulos.
- Demais módulos (resumo)

Para os demais módulos, o Codex deve seguir a mesma lógica geral:

Mercurio / Hermes – integrações, automações externas, marketplace:

Modelos de IntegrationConfig, Webhook, ExternalService.
- Uso de SINAPI em serviços de terraplenagem,

lações Hidráulicas / Sanitárias

Água fria/quente,

Esgoto sanitário,

Ventilação de esgoto,

Reservatórios,

Bombas, caixas d’água.
- Uso de SINAPI em serviços de terraplenagem, contenção.
- Flora – paisagismo:

IFC genérico para elementos vegetais (proxies),

SINAPI para pisos externos, mobiliário urbano, etc.
- SINAPI: sistemas de piscina, impermeabilização.
- ### 5.4 Aplicação de revestimentos

* O frontend aplica visualmente a textura
* O backend registra apenas o vínculo:

* Elemento ↔ Material

Entidade de vínculo:

* element_id
* material_id
* tipo de aplicação

## 6.
- │ (Arquitetura) │ (Hidráulica)  │ (Orçamento)   │
└───────────────┴───────────────┴───────────────┘
  ↓
Modelo IFC Central + Banco SINAPI

Nesse ecossistema, a IA Minerva é o cérebro cognitivo.
- Ela é:

🔹 Copiloto BIM (linguagem natural → ações técnicas),

🔹 Orquestradora de conhecimento (docs, normas, código, SINAPI),

🔹 Intérprete de intenção do usuário,

🔹 Interface cognitiva entre usuário humano e backend técnico.
- 👉 Objetivo central:
Criar a BASE DEFINITIVA DE CONHECIMENTO DA MINERVA, alinhada ao Codex v8, ao backend real e ao pipeline SaaS.
- Etapa 3 — Criação do RAG (Retrieval-Augmented Generation)
7.1 O que é o RAG no Aurion BIM

O RAG permite que a IA:

não invente respostas,

busque conhecimento real antes de responder,

cite trechos técnicos reais do projeto.
- Esse notebook não é experimental, ele é parte do pipeline oficial.
- RELATÓRIO TÉCNICO CONSOLIDADO
PIPELINE “NOTEBOOK COLAB IFC → GLB”

Projeto: Aurion BIM
Chat de referência: Notebook Colab IFC GLB
Status: ✅ Pipeline funcional validado em ambiente real (Colab)

1.
- Próximos Passos Derivados Naturalmente

Generalizar para todos os módulos

Criar proxies IFC simples/complexos

Integrar coeficientes SINAPI

Conectar geração via IA (prompt → asset)

Automatizar execução via Codex

10.
- Conclusão Final

O chat “Notebook Colab IFC GLB”, com seu último notebook funcional, representa:

✅ A primeira implementação real, funcional e comprovada do pipeline BIM do Aurion BIM.
- Esse notebook deve ser tratado como:

Documento técnico base

Pipeline oficial

Fundação do SaaS

Projeto Aurion BIM – Documento Técnico Definitivo

Sumário

Visão Geral do Produto

Arquitetura Técnica do Sistema
  2.1.
- Saturno – Orçamento 5D (Custos SINAPI)
  3.3.
- Minerva – Inteligência Artificial Assistiva

Pipeline de Automação (Codex)

Possibilidades de Aprimoramento

Referências e Acesso à Documentação

1.
- Por exemplo: primeiro usuarios e projetos, depois saturno (que carrega a base SINAPI necessária aos demais), seguido dos módulos de projeto (vesta, vulcano, etc.) e por fim minerva.
- 3.1 Módulos de Núcleo: Usuários e Projetos

Usuários: Responsável pela gestão de contas de usuários do sistema (admin, arquitetos, engenheiros, etc.).
- 3.2 Saturno – Orçamento 5D (Custos SINAPI)

O módulo Saturno corresponde ao orçamento da construção (5ª dimensão BIM).
- Ele integra a base SINAPI (Sistema Nacional de Pesquisa de Custos e Índices da Construção Civil) para calcular automaticamente os custos dos elementos modelados.
- Sua principal função é traduzir cada elemento BIM (parede, viga, instalação, etc.) em composições e insumos SINAPI e assim obter quantitativos e preços atualizados.
- Base de Dados SINAPI: Foi implementado um processo de ETL para ingestão das planilhas oficiais do SINAPI (versão setembro/2025 fornecida).
- Com isso, o Aurion BIM dispõe internamente de um “SINAPI local” para consultas rápida

rno não é necessário para este módulo (as operações são leves, tratadas no próprio orquestrador).
- Com isso, o Aurion BIM dispõe internamente de um “SINAPI local” para consultas rápidas de custos.
- Mapeamento IFC–SINAPI: Cada classe 

rontend, há telas para listar projetos, convidar colaboradores, selecionar o projeto ativo e visualização geral do status (percentual concluído de cada disciplina, por exemplo).
- Mapeamento IFC–SINAPI: Cada classe de elemento BIM nos módulos possui um atributo de código SINAPI ou composição associada.
- Durante a fase de população, foram gerados mapeamentos JSON sugerindo códigos SINAPI base para cada tipo de componente padrão.
- Internamente, essa rota consulta a tabela SINAPI correspondente e multiplica pelo quantitativo (área, volume ou unidade) do elemento.
- No entanto, a carga inicial do SINAPI (ETL) foi executada offline via script e poderia ser movida para um engine se necessário.
- A memória consumida pela base SINAPI é significativa (~30MB SQLite), mas comporta-se bem no Space.
- Também interage com Saturno via associação de códigos SINAPI a tubos/conexões (o script Saturno inclui categorias de hidráulica com preços de tubos PVC, conexões etc., então cada trecho calculado pode ter custo imediato).
- Também faz cálculo de comprimentos e atualiza a tabela de materiais (metros de cabo por bitola).
- Em Saturno, Apolo associa os códigos SINAPI: há itens de placa solar, estrutura de suporte, inversor, cabeamento CC e CA, etc.
- O engine consulta Saturno para obter custos: há composições SINAPI para “m² de piscina em concreto” e ele consegue estimar baseando no volume ou área.
- Para não sobrecarregar a cena 3D, o engine gera representações simplificadas (proxy) para visualização em tempo real, mas mantém links para modelos detalhados a serem usados só em render final se preciso.
- Além disso, o engine realiza as verificações de ergonomia: valida se há espaço de circulação de pelo menos 0,80 m entre móveis, se uma porta abre sem esbarrar em um móvel, se postos de trabalho atendem às distâncias recomendadas etc.
- Integração: Lares naturalmente depende da arquitetura (Vesta) – só faz sentido após ambientes definidos.
- De qualquer forma, Topos devolve volumes de terra a remover ou adicionar, permitindo que Saturno orce o custo de movimentação de terra (há composições de “m³ de corte de terra em solo” no SINAPI).
- Por exemplo, realizou uma análise de gap técnico após o Chat 3, constatando faltas como autenticação JWT, ETL pendente do SINAPI, etc..
- Também foram gerados scripts de população para alimentar dados (como o populate_saturno.py para ETL do SINAPI).
- Deploy Contínuo: Aprovado o código, o Codex faz o commit e push automaticamente para os repositórios dos Spaces correspondentes.
- vem associada a um código SINAPI e descrição de composição (e também referências normativas pertinentes).
- Exemplo: Ao lançar uma porta ou janela, além das dimensões, o objeto carrega atributos como código SINAPI correspondente (madeira ou alumínio, etc.), unidade de medida, preço de referência e link para norma de desempenho aplicável.
- Todos os componentes possuem vínculo com itens SINAPI ou equivalentes (placa fotovoltaica, estrutura de fixação, mão de obra de instalação), permitindo que o módulo Saturno contabilize o custo do sistema solar.
- Coordena com arquitetura e estrutura (evitando conflitos como árvores muito próximas a fundações, que são sinalizados com alerta).
- (Referências: conceitos do livro SINAPI  Metodologias e Conceitos foram adotados na estruturação deste módulo, garantindo aderência às normas

ada quantidade ao item correspondente da base de dados de custos.
- (Referências: conceitos do livro SINAPI  Metodologias e Conceitos foram adotados na estruturação deste módulo, garantindo aderência às normas de orçamento público.


### Sugestões para enriquecer o módulo

- Motor de regras: composição de custos + BDI + impostos + critérios por UF/cidade
- Validador de consistência: itens sem código SINAPI, unidades divergentes, preços zerados
- Exportação: JSON + SQLite + Excel (XLSX) com abas padronizadas (resumo, composições, insumos)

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


### Funções/Responsabilidades (do Codex, best-effort)

- Registrar aceites de usuários
- Converter falhas de fetch em erro 502 controlado
- # DOCUMENTO CODEX AURION BIM – V9  
**Guia-mestre de população automática dos módulos + SINAPI**

## 1.
- Um **mapa estruturado das fontes de dados**, especialmente as planilhas **SINAPI 2025_09**.
- **Dicas de schema e formato de saída** para o Codex ao gerar:
   - modelos de dados (backend),
   - rotas de API (FastAPI),
   - elementos IFC/3D,
   - presets de UI (frontend),
   - vínculos com SINAPI (custos, composições, coeficientes).
- Um **guia por módulo** (Vesta, Vulcano, Netuno, etc) com:
   - escopo,
   - tipos de entidades,
   - como usar SINAPI para cada módulo,
   - estrutura JSON esperada do Codex.
- Qualquer modelo (Codex / Minerva / Engine) **deve usar o v8 como fonte principal de conteúdo funcional**, e o v9 como **especificação de formato e amarração com SINAPI**.
- SINAPI – Planilhas oficiais 09/2025

As planilhas SINAPI usadas neste projeto são:

1.
- - Extração de **códigos SINAPI**, **descrições**, **unidades** e **custos**.
- - Definição de como o Aurion BIM deve:
  - medir quantitativos (m², m³, m, un, kg),
  - mapear elementos BIM ↔ itens SINAPI,
  - aplicar coeficientes (famílias, mão de obra, manutenção).
- Sempre incluir sinapi_links para qualquer elemento cujo custo dependa de SINAPI.
- O campo engine_3d_primitives deve ser desenhado para funcionar como proxy 3D

 Codex

### 3.1.
- O campo engine_3d_primitives deve ser desenhado para funcionar como proxy 3D:

pouco polígono,

parâmetros claros (altura, largura, espessura),

compatível com exportação IFC.
- Mapeamento SINAPI → Aurion BIM

Esta seção orienta como o Codex deve usar as planilhas SINAPI para cada família de elementos.
- Arquivo SINAPI_familias_e_coeficientes_2025_09.xlsx – Coeficientes

Uso:

Para qualquer item de custo, o Codex deve:

Identificar a família da composição.
- Minerva deve ser capaz de responder:

“Qual o custo de manutenção em 10 anos para este sistema de fachada / cobertura / piscina / instalação elétrica?”

5.
- O Codex deve cruzar estas instruções com o conteúdo detalhado do DOCUMENTO_CODEX_FULL_v8.rtf.
- Cada entidade deve ter:

parâmetros geométricos,

materiais,

vínculo com código SINAPI (quando aplicável).
- SINAPI:

Usar SINAPI_Referência_2025_09.xlsx (aba Analítico / Analítico com Custo) para:

alvenaria,

revestimentos cerâmicos,

pisos,

esquadrias.
- Schema recomendado (além dos campos padrão da seção 3):

ifc_entities deve incluir:

wall_types, door_types, window_types, slab_types, floor_finish_types.
- sinapi_links deve conter termos como:

"alvenaria bloco ceramico", "revestimento ceramico", "contramarco aluminio", "janela vidro".
- Módulo Minerva – Assistente técnico / RAG + SINAPI

Responder perguntas:

dimensionamento,

comparações de soluções,

custo por m² / por tipologia,

manutenção, ciclo de vida.
- Integração com:

docs de normas técnicas,

SINAPI normalizado,

outputs dos demais módulos.
- Demais módulos (resumo)

Para os demais módulos, o Codex deve seguir a mesma lógica geral:

Mercurio / Hermes – integrações, automações externas, marketplace:

Modelos de IntegrationConfig, Webhook, ExternalService.
- Uso de SINAPI em serviços de terraplenagem, contenção.
- Flora – paisagismo:

IFC genérico para elementos vegetais (proxies),

SINAPI para pisos externos, mobiliário urbano, etc.
- Naiade – piscinas, spas:

IFC: tanques, bordas,

nd_routes, frontend_views, engine_3d_primitives, sinapi_links, validation_rules;

sempre referenciar ao menos uma tabela SINAPI no campo sinapi_links para elementos que possuem custo.
- │ (Arquitetura) │ (Hidráulica)  │ (Orçamento)   │
└───────────────┴───────────────┴───────────────┘
  ↓
Modelo IFC Central + Banco SINAPI

Nesse ecossistema, a IA Minerva é o cérebro cognitivo.
- Ela é:

🔹 Copiloto BIM (linguagem natural → ações técnicas),

🔹 Orquestradora de conhecimento (docs, normas, código, SINAPI),

🔹 Intérprete de intenção do usuário,

🔹 Interface cognitiva entre usuário humano e backend técnico.
- 👉 Objetivo central:
Criar a BASE DEFINITIVA DE CONHECIMENTO DA MINERVA, alinhada ao Codex v8, ao backend real e ao pipeline SaaS.
- Etapa 3 — Criação do RAG (Retrieval-Augmented Generation)
7.1 O que é o RAG no Aurion BIM

O RAG permite que a IA:

não invente respostas,

busque conhecimento real antes de responder,

cite trechos técnicos reais do projeto.
- Esse notebook não é experimental, ele é parte do pipeline oficial.
- RELATÓRIO TÉCNICO CONSOLIDADO
PIPELINE “NOTEBOOK COLAB IFC → GLB”

Projeto: Aurion BIM
Chat de referência: Notebook Colab IFC GLB
Status: ✅ Pipeline funcional validado em ambiente real (Colab)

1.
- Visão Geral do Relatório



m-docs,

carrega a base definitiva,

ou reutiliza os artefatos já versionados,

testa consultas reais (JWT, FastAPI, SINAPI, IFC),

valida o RAG.
- Esse pipeline elimina dependência de:

Revit

AltoQi

Softwares proprietários

E cria a base real do VESTA Engine (biblioteca BIM própria).
- O ÚLTIMO NOTEBOOK FUNCIONAL (VALIDADO)
4.1 Natureza do Notebook

O último notebook funcional gerado no chat é um Notebook Colab robusto, que executa todo o pipeline em sequência, sem dependência manual.
- Próximos Passos Derivados Naturalmente

Generalizar para todos os módulos

Criar proxies IFC simples/complexos

Integrar coeficientes SINAPI

Conectar geração via IA (prompt → asset)

Automatizar execução via Codex

10.
- Conclusão Final

O chat “Notebook Colab IFC GLB”, com seu último notebook funcional, representa:

✅ A primeira implementação real, funcional e comprovada do pipeline BIM do Aurion BIM.
- Esse notebook deve ser tratado como:

Documento técnico base

Pipeline oficial

Fundação do SaaS

Projeto Aurion BIM – Documento Técnico Definitivo

Sumário

Visão Geral do Produto

Arquitetura Técnica do Sistema
  2.1.
- Saturno – Orçamento 5D (Custos SINAPI)
  3.3.
- Minerva – Inteligência Artificial Assistiva

Pipeline de Automação (Codex)

Possibilidades de Aprimoramento

Referências e Acesso à Documentação

1.
- Por exemplo: primeiro usuarios e projetos, depois saturno (que carrega a base SINAPI necessária aos demais), seguido dos módulos de projeto (vesta, vulcano, etc.) e por fim minerva.
- 3.1 Módulos de Núcleo: Usuários e Projetos

Usuários: Responsável pela gestão de contas de usuários do sistema (admin, arquitetos, engenheiros, etc.).
- 3.2 Saturno – Orçamento 5D (Custos SINAPI)

O módulo Saturno corresponde ao orçamento da construção (5ª dimensão BIM).
- Ele integra a base SINAPI (Sistema Nacional de Pesquisa de Custos e Índices da Construção Civil) para calcular automaticamente os custos dos elementos modelados.
- Sua principal função é traduzir cada elemento BIM (parede, viga, instalação, etc.) em composições e insumos SINAPI e assim obter quantitativos e preços atualizados.
- Base de Dados SINAPI: Foi implementado um processo de ETL para ingestão das planilhas oficiais do SINAPI (versão setembro/2025 fornecida).
- Com isso, o Aurion BIM dispõe internamente de um “SINAPI local” para consultas rápidas de custos.
- Mapeamento IFC–SINAPI: Cada classe de elemento BIM nos módulos possui um atributo de código SINAPI ou composição associada.
- Durante a fase de população, foram gerados mapeamentos JSON sugerindo códigos SINAPI base para cada tipo de componente padrão.
- Internamente, essa rota consulta a tabela SINAPI correspondente e multiplica pelo quantitativo (área, volume ou unidade) do elemento.
- No entanto, a carga inicial do SINAPI (ETL) foi executada offline via script e poderia ser movida para um engine se necessário.
- A memória consumida pela base SINAPI é significativa (~30MB SQLite), mas comporta-se bem no Space.
- Quando o usuário cria, por exemplo, uma tubulação entre dois pontos, o backend registra e pede ao engine para traçar o caminho 3D – isso envolve detectar furos em lajes/paredes e posicionar conectores.
- Também interage com Saturno via associação de códigos SINAPI a tubos/conexões (o script Saturno inclui categorias de hidráulica com preços de tubos PVC, conexões etc., então cada trecho calculado pode ter custo imediato).
- Para iluminação, faz dimensionamento similar considerando 60 VA por ponto padrão ou conforme lâmpada.
- Também faz cálculo de comprimentos e atualiza a tabela de materiais (metros de cabo por bitola).
- Para não sobrecarregar a cena 3D, o engine gera representações simplificadas (proxy) para visualização em tempo real, mas mantém links para modelos detalhados a serem usados só em render final se preciso.
- Além disso, o engine realiza as verificações de ergonomia: valida se há espaço de circulação de pelo menos 0,80 m entre móveis, se uma porta abre sem esbarrar em um móvel, se postos de trabalho atendem às distâncias recomendadas etc.
- Integração: Lares naturalmente depende da arquitetura (Vesta) – só faz sentido após ambientes definidos.


### Sugestões para enriquecer o módulo

- Gerador paramétrico de elementos (paredes/lajes/aberturas) a partir de presets
- Validador IFC: checagem de propriedades mínimas e classificação (IfcClass/psets)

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


### Funções/Responsabilidades (do Codex, best-effort)

- Registrar aceites de usuários
- Converter falhas de fetch em erro 502 controlado
- # DOCUMENTO CODEX AURION BIM – V9  
**Guia-mestre de população automática dos módulos + SINAPI**

## 1.
- Um **mapa estruturado das fontes de dados**, especialmente as planilhas **SINAPI 2025_09**.
- **Dicas de schema e formato de saída** para o Codex ao gerar:
   - modelos de dados (backend),
   - rotas de API (FastAPI),
   - elementos IFC/3D,
   - presets de UI (frontend),
   - vínculos com SINAPI (custos, composições, coeficientes).
- Um **guia por módulo** (Vesta, Vulcano, Netuno, etc) com:
   - escopo,
   - tipos de entidades,
   - como usar SINAPI para cada módulo,
   - estrutura JSON esperada do Codex.
- Qualquer modelo (Codex / Minerva / Engine) **deve usar o v8 como fonte principal de conteúdo funcional**, e o v9 como **especificação de formato e amarração com SINAPI**.
- SINAPI – Planilhas oficiais 09/2025

As planilhas SINAPI usadas neste projeto são:

1.
- - Extração de **códigos SINAPI**, **descrições**, **unidades** e **custos**.
- - Definição de como o Aurion BIM deve:
  - medir quantitativos (m², m³, m, un, kg),
  - mapear elementos BIM ↔ itens SINAPI,
  - aplicar coeficientes (famílias, mão de obra, manutenção).
- Sempre incluir sinapi_links para qualquer elemento cujo custo dependa de SINAPI.
- O campo engine_3d_primitives deve ser desenhado para funcionar como proxy 3D:

pouco polígono,

parâmetros claros (altura, largura, espessura),

compatível com exportação IFC.
- Mapeamento SINAPI → Aurion BIM

Esta seção orienta como o Codex deve usar as planilhas SINAPI para cada família de elementos.
- Arquivo SINAPI_familias_e_coeficientes_2025_09.xlsx – Coeficientes

Uso:

Para qualquer item de custo, o Codex deve:

Identificar a família da composição.
- Minerva deve ser capaz de responder:

“Qual o custo de manutenção em 10 anos para este sistema de fachada / cobertura / piscina / instalação elétrica?”

5.
- O Codex deve cruzar estas instruções com o conteúdo detalhado do DOCUMENTO_CODEX_FULL_v8.rtf.
- Cada entidade deve ter:

parâmetros geométricos,

materiais,

vínculo com código SINAPI (quando aplicável).
- SINAPI:

Usar SINAPI_Referência_2025_09.xlsx (aba Analítico / Analítico com Custo) para:

alvenaria,

revestimentos cerâmicos,

pisos,

esquadrias.
- Schema recomendado (além dos campos padrão da seção 3):

ifc_entities deve incluir:

wall_types, door_types, window_types, slab_types, floor_finish_types.
- sinapi_links deve conter termos como:

"alvenaria bloco ceramico", "revestimento ceramico", "contramarco aluminio", "janela vidro".
- Módulo Minerva – Assistente técnico / RAG + SINAPI

Responder perguntas:

dimensionamento,

comparações de soluções,

custo por m² / por tipologia,

manutenção, ciclo de vida.
- Integração com:

docs de normas técnicas,

SINAPI normalizado,

outputs dos demais módulos.
- Demais módulos (resumo)

Para os demais módulos, o Codex deve seguir a mesma lógica geral:

Mercurio / Hermes – integrações, automações externas, marketplace:

Modelos de IntegrationConfig, Webhook, ExternalService.
- Uso de SINAPI em serviços de terraplenagem, contenção.
- Flora – paisagismo:

IFC genérico para elementos vegetais (proxies),

SINAPI para pisos externos, mobiliário urbano, etc.
- Próximos Passos Derivados Naturalmente

Generalizar para todos os módulos

Criar proxies IFC simples/complexos

Integrar coeficientes SINAPI

Conectar geração via IA (prompt → asset)

Automatizar execução via Codex

10.
- Conclusão Final

O chat “Notebook Colab IFC GLB”, com seu último notebook funcional, representa:

✅ A primeira implementação real, funcional e comprovada do pipeline BIM do Aurion BIM.
- Esse notebook deve ser tratado como:

Documento técnico base

Pipeline oficial

Fundação do SaaS

Projeto Aurion BIM – Documento Técnico Definitivo

Sumário

Visão Geral do Produto

Arquitetura Técnica do Sistema
  2.1.
- Saturno – Orçamento 5D (Custos SINAPI)
  3.3.
- Minerva – Inteligência Artificial Assistiva

Pipeline de Automação (Codex)

Possibilidades de Aprimoramento

Referências e Acesso à Documentação

1.
- Orçamento 5D Automatizado com SINAPI: integração na

enticação e Autorização: O módulo usuarios/ implementa autenticação JWT e controle de acesso por perfis (admin, arquiteto, engenheiro, etc.).
- Por exemplo: primeiro usuarios e projetos, depois saturno (que carrega a base SINAPI necessária aos demais), seguido dos módulos de projeto (vesta, vulcano, etc.) e por fim minerva.
- 3.1 Módulos de Núcleo: Usuários e Projetos

Usuários: Responsável pela gestão de contas de usuários do sistema (admin, arquitetos, engenheiros, etc.).
- O motor de regras faz checagens da norma de arenas (segurança, rotas de fuga, banheiros por público, etc.), auxiliando o projetista.
- Há uma fun

uidades na importação (por exemplo, se um IFC não traz código SINAPI, Minerva pode inferir pelo nome do objeto qual composição atribuir).
- vem associada a um código SINAPI e descrição de composição (e também referências normativas pertinentes).
- Exemplo: Ao lançar uma porta ou janela, além das dimensões, o objeto carrega atributos como código SINAPI correspondente (madeira ou alumínio, etc.), unidade de medida, preço de referência e link para norma de desempenho aplicável.
- Ao modelar peças como pias, vasos sanitários etc., já sugere ou vincula os códigos SINAPI correspondentes (por ex., bacia sanitária completa, sifão, torneiras), para que o orçamento seja alimentado em paralelo.
- Além disso, por usar padrões abertos (IFC) e base de custos pública (SINAPI), o Aurion BIM evita lock-in e produz saídas que podem ser conferidas de forma independente.
- Cada módulo registra suas rotas sob um prefixo, geralmente o nome do módulo.
- O main.py também configura CORS (permitindo o frontend específico), middleware de autenticação (buscando token JWT nas requisições) e qualquer inicialização necessária (ex: carregar dados iniciais do SINAPI se o banco estiver vazio).
- E57, PLY) para servi\e7os futuros de *Scan to BIM* (ainda n\e3o totalmente implementado, mas no planejamento).\\ato da importa\e7\e3o, ap\f3s ler os dados brutos, o **Merc\fario faz a convers\e3o para o modelo IFC interno**.
- Quais s\e3o os planos para recursos

inar, IA assistente, or\e7amento SINAPI) j\e1 est\e1 acess\edvel sem custos.
- Coordena com arquitetura (Vesta) e estruturas (Vulcano) para evitar conflitos (ex.: raízes de árvores muito próximas de fundações são sinalizadas).
- Auxílio no uso do SINAPI: Minerva pode sugerir códigos de insumo/composição para elementos modelados, garantindo aderência ao banco de preços.
- Segurança e aprendizado: registra o histórico de comandos e interações (audit log) e aprende com correções do usuário para refinar futuras sugestões.
- Mapeamento de Módulos e Funcionalidades (fonte oficial)\\

A seguir, instruções que o Codex deve usar para popular \todos\os módulos e subfunções.
- \Referência:?:contentReference[oaicite:1]\index=1\\\

\7.3 Saturno (SINAPI 5D)\ ETL SINAPI, normalização insumos, associação códigos a elementos BIM, BDI/encargos, cenários de custo, planilhas XLSX, PDF orçamento, exportação 5D.
- \Referência:?:contentReference[oaicite:12]\index=12\\\

\7.14 Minerva (IA Técnica)\ prompt-to-IFC, conformidade (NBR/SINAPI), colisões, relatórios, chat técnico, renders SDXL, interpretação PDF/DWG/IFC.
- \Referência:?:contentReference[oaicite:13]\index=13\\\

\7.15 Lares (Marcenaria/Interiores)\ cozinhas/closets paramétricos, ferragens/materiais, planos de corte CNC (DXF/SVG), integração SINAPI, render IA.
- Saturno (Orçamento e Custos  SINAPI 5D)

Descrição: ETL, cálculos e orçamentos 5D.
- ETL planilhas SINAPI (Referência, Famílias, Mão de Obra, Manutenções);

Normalização de insumos e composições;

Associação de códigos SINAPI ?
- Referências: SINAPI  Metodologias e Conceitos (10ª ed.) e Cálculos e Parâmetros (7ª ed.).
- Endpoints /saturno/etl, /saturno/precos, /saturno/sinapi/\codigo\.
- Minerva (IA e Automação BIM)

Importação e interpretação de arquivos (DWG, IFC, SKP);

Geração procedural de modelos via IA;

Correção automática de inconsistências normativas;

Aprendizado contínuo com logs e RAG.
- Backend (API e Orquestração)

Endpoints principais /run, /status, /health;

Execução e monitoramento do pipeline Codex;

Commit e rollback automatizados.
- Executar ETL SINAPI antes do módulo Saturno.
- Ferramenta para projeto de forros de gesso e sancas alem de f

 (Eficiência Energética)

CAIXA  SINAPI (Metodologias e Cálculos 2025)

Apostilas Revit, Eberick, Hydros, Lumine

9.


### Sugestões para enriquecer o módulo

- Pré-dimensionamento estrutural e checagem normativa básica (só alertas na fase inicial)
- Extração de quantitativos estruturais e integração com Saturno

## Juno

**Prioridade:** P3


### Endpoints (contratos + encontrados)

- `POST /run (ou POST /jobs/submit)`


### Funções/Responsabilidades (do Codex, best-effort)

- (Não identificado explicitamente no Codex consolidado — revisar e completar)


## Mercurio

**Prioridade:** P3


### Endpoints (contratos + encontrados)

- `GET /mercurio/exportDWG.`
- `POST /mercurio/importIFC`
- `POST /run (ou POST /jobs/submit)`


### Funções/Responsabilidades (do Codex, best-effort)

- Módulo Minerva – Assistente técnico / RAG + SINAPI

Responder perguntas:

dimensionamento,

comparações de soluções,

custo por m² / por tipologia,

manutenção, ciclo de vida.
- Integração com:

docs de normas técnicas,

SINAPI normalizado,

outputs dos demais módulos.
- Demais módulos (resumo)

Para os demais módulos, o Codex deve seguir a mesma lógica geral:

Mercurio / Hermes – integrações, automações externas, marketplace:

Modelos de IntegrationConfig, Webhook, ExternalService.
- Uso de SINAPI em serviços de terraplenagem, contenção.
- Flora – paisagismo:

IFC genérico para elementos vegetais (proxies),

SINAPI para pisos externos, mobiliário urbano, etc.
- SINAPI: sistemas de piscina, impermeabilização.
- Stadium – quadras, arenas:

Elementos esportivos, marcações, alambrados,

SINAPI: pisos esportivos, mobiliário, iluminação especial.
- SINAPI: sistemas de fachada, esquadrias especiais.
- Instruções finais para o Codex Trainer

Usar DOCUMENTO_CODEX_FULL_v8.rtf como descrição funcional de tudo que o Aurion BIM faz.
- garantindo que o projeto final esteja coordenado” – isso inclui a IA resolver ambiguidades na importação (por exemplo, se um IFC não traz código SINAPI, Minerva pode inferir pelo nome do objeto qual composição atribuir).
- Cada módulo registra suas rotas sob um prefixo, geralmente o nome do módulo.

## Atena

**Prioridade:** P3


### Endpoints (contratos + encontrados)

- `POST /run (ou POST /jobs/submit)`


### Funções/Responsabilidades (do Codex, best-effort)

- (Não identificado explicitamente no Codex consolidado — revisar e completar)


## Hefesto

**Prioridade:** P3


### Endpoints (contratos + encontrados)

- `POST /run (ou POST /jobs/submit)`


### Funções/Responsabilidades (do Codex, best-effort)

- (Não identificado explicitamente no Codex consolidado — revisar e completar)
