# Frente A — Vulcano / Jupiter / Netuno (27/12/2026)

Kernel atrás da tela congelada, somente em `frente-a/`. Nenhuma UI tocada,
nada publicado/contatado/gasto, sem merge/push (pai integra).

**Selo em todo resultado:** ferramenta Aurion, estado *anteprojeto — RT 0/21*,
campo RT vazio. Software é ferramenta; veredito é do profissional habilitado.

**Regra fail-closed:** número normativo sem fonte não entra no kernel.
Tabelas e coeficientes (combinações, ampacidade, UHC, nível SPDA, IDF,
sondagem, limites) são **premissa declarada de entrada**; sem a premissa,
**recusa nomeada** (`Recusa` com `codigo`, `motivo`, `destrave`) — nunca
valor inventado, nunca clamp silencioso. IDs/GUIDs estáveis (uuid5),
determinismo testado (mesma entrada → mesma saída, JSON idêntico).

## Arquivos

| Arquivo | O quê |
|---|---|
| `aurion_lacunas_a.py` | kernel Python stdlib (sem dependências) |
| `test_aurion_lacunas_a.py` | 26 testes unittest (mão, recusas, determinismo) |
| `evidencia-testes.txt` | saída da rodada: `Ran 26 tests … OK`, EXIT=0 |
| `exemplos/*.svg` | prancha Vulcano, unifilar/multifilar Jupiter, isométrico Netuno |

Rodar: `python3 -m unittest test_aurion_lacunas_a -v` (nesta pasta).

## Lacuna → estado

### Vulcano (tela: "sem análise global nem detalhamento executivo")

| Lacuna da tela | Estado | Como / destrave |
|---|---|---|
| Pórtico espacial (análise global) | **Fechada (linear)** | `analisar_portico_3d`: rigidez direta 3D, barra 12×12 Euler-Bernoulli (axial, torção St. Venant, flexão 2 planos), carga distribuída por cargas nodais equivalentes, resíduo de equilíbrio no resultado. `modelo_kitnet_vulcano`: 15 pilares, malha 4,50×3,75 m (interpretação declarada: 3×5 pilares, projeção 9,00×15,00 m dentro do lote 12×25), laje→vigas por fração declarada. |
| MEF/grelha não-linear | **Pendente nomeada** | Grelha simplificada fechada (`grelha_laje`, analogia de grelha, J/I premissa). Não-linearidade física/geométrica: recusa `MEF_NAO_LINEAR_PENDENTE`. Destrave: modelo constitutivo + critério de convergência validados pelo RT. |
| ELU/ELS | **Fechada como verificação** | `verificar_elu_flexao` (bloco retangular; Md, gammas, ηc, limite x/d = premissas; seção insuficiente/ductilidade = recusa sem clamp), `verificar_els_flecha_viga` (limite premissa), `aplicar_combinacoes` (coeficientes são entrada; ação sem coeficiente = recusa). |
| Detalhamento de armadura | **Fechada (conceitual)** | `detalhar_armadura`: lista de barras (posição/GUID/bitola/corte), estribos e quantitativo em kg. Executivo continua do RT. |
| Pranchas automáticas | **Fechada em dados** | `prancha_vulcano_svg` (planta de forma + selo RT vazio) — ver `exemplos/`. |
| Protendido/pré-moldado/alvenaria/metálico | **Recusa nomeada** | `solicitar_sistema_estrutural`: `PROTENDIDO_/PRE_MOLDADO_/METALICO_/ALVENARIA_SEM_PREMISSA_RT`. Com premissas + RT nomeado, vira circuito de entrada (ferramenta não dimensiona por analogia). |
| Fundação sem sondagem | **Recusa + circuito pronto** | `circuito_fundacao(None, …)` → `FUNDACAO_SEM_SONDAGEM`. Com sondagem declarada valida a entrada e soma cargas; `tipo_escolhido` segue `None` (decisão do RT). |
| NBR 6118/6120/8681/6122/6484 ano/tabelas | **Ausência declarada mantida** | Nenhuma tabela normativa embutida; coeficientes entram como premissa do RT. |

Provas: balanço à mão (ponta e distribuída) fecha flecha/reação/momento;
kitnet ELU-declarada (premissas do teste): ΣRz = 2.268 kN (= 2 pav × 135 m²
× 1,4×6 kN/m², conferível), N pilar máx 309,1 kN, M viga máx 33,6 kN·m;
grelha 4,50×3,75: ΣRz = carga total 101,25 kN, flecha central 1,92 mm.
A prova da tela (R60, w=22,62, M=57,27, As_req=569 mm², flecha 4,53 mm,
pilar 199,6 kN) foi preservada como referência: As_req=569 entra no teste
de detalhamento (→ 3Ø16 = 603 mm²); as premissas da tela não foram
reproduzidas porque seção/materiais daquela conta não constam do handoff.

### Jupiter (tela: "proteção/ampacidade/SPDA/cabeamento = ausência")

| Lacuna da tela | Estado | Como / destrave |
|---|---|---|
| Lançamento de rede completa | **Fechada** | `rede_unidade_jupiter`: circuitos C1–C4 com pontos coordenados, trechos, comprimentos (caminho Manhattan declarado), corrente a jusante. Exemplo reproduz a instalada da tela: **8.672 W**. |
| Queda de tensão | **Fechada trecho a trecho** | ΔV = k·ρ·L·I/S por trecho e acumulada; `secao_por_queda_tensao` reproduz a prova da tela: I=38,9 A, 25 m, 3%, 220 V, ρ declarado 0,0175 → **5,16 mm²**. |
| Proteção/ampacidade | **Circuito fechado, tabela pendente do RT** | `dimensionar_protecao_ampacidade`: Ib ≤ In ≤ Iz com tabela/disjuntores/fatores/seção mínima **de entrada**; sem tabela → `AMPACIDADE_SEM_TABELA_RT`. No unifilar, sem proteção declarada aparece "ausência declarada". |
| Diagramas uni/multifilar | **Fechada em dados/SVG** | `diagrama_unifilar`, `diagrama_multifilar` (F/N/PE ou F1F2F3/N/PE) — ver `exemplos/`. |
| SPDA como disciplina | **Circuito fechado, nível pendente do RT** | `circuito_spda`: nível/classe, raio da esfera, malha e descidas são premissa do RT (análise de risco dele); ferramenta faz geometria (penetração da esfera), nº de descidas e quantitativo. Sem nível → `SPDA_SEM_NIVEL_RT`. |
| Cabeamento | **Fechada** | `quantitativo_cabeamento`: metros de cabo por seção + eletroduto, do lançamento. |
| Fotovoltaico integrado | **Circuito fechado** | `circuito_fotovoltaico` (área/irradiância/eficiência/perdas declarados); sem premissa → `FV_SEM_PREMISSAS`. Homologação/concessionária = RT. |
| Dimensionamento com concessionária | **Pendente nomeada** | `demanda_predio_jupiter` calcula com simultaneidade declarada (exemplo: 8 × 7.883 W × 0,731 = **46,1 kW**, prova da tela); critério oficial da concessionária é entrada do RT, não embutido. |
| NBR 5410 tabelas | **Ausência declarada mantida** | Nenhuma tabela de ampacidade/proteção no kernel. |

### Netuno (tela: "água quente, peças e isométrico = ausência")

| Lacuna da tela | Estado | Como / destrave |
|---|---|---|
| Rede completa AF/AQ/esgoto/pluvial lançada | **Fechada** | `rede_kitnet_netuno`: 8 unidades × pontos (chuveiro, lavatório, bacia, pia, tanque) = 96 trechos AF/AQ/esgoto + pluvial quando há IDF. `analisar_rede_netuno` aceita rede genérica com predecessor. |
| Peças/conexões | **Fechada (contadas)** | Joelho/tê/registro por trecho com comprimento equivalente declarado; quantitativo por sistema/DN e por peça (`quantitativo_netuno`). |
| Água quente | **Fechada** | Trechos AQ lançados + `energia_agua_quente` (volume/temperaturas/cp/rendimento declarados); sem premissa térmica → `AQ_SEM_PREMISSA_TERMICA`. |
| Isométrico | **Fechada em dados/SVG** | `isometrico_netuno_svg` (projeção isométrica dos nós, cor por sistema) — ver `exemplos/`. |
| Pressão residual trecho a trecho | **Fechada** | Hazen-Williams (C declarado) + desnível − hf (real + equivalente das peças). Método dos pesos Q = k·√Σpesos (k/pesos declarados); exemplo reproduz Q_prédio da tela: 0,30·√16 = **1,20 L/s**. |
| Reserva | **Fechada** | `reserva_agua`: exemplo 8 un × 2 pessoas × 150 L/dia = **2.400 L/dia**, reserva 2 dias = **4.800 L** (provas da tela, premissas declaradas). |
| Esgoto (UHC/DN) | **Circuito fechado, tabela pendente do RT** | `dimensionar_esgoto_uhc`: UHC por aparelho e capacidade DN×UHC são entrada; sem tabela → `ESGOTO_SEM_TABELA_UHC_RT`. O D_req=53,2 mm da tela não foi reproduzido (premissas daquela conta não constam). |
| Pluvial / IDF local | **Recusa + circuito pronto** | `vazao_pluvial` sem IDF → `PLUVIAL_SEM_IDF_LOCAL` (a tela já declarava "IDF ausente"; Q=5,34 L/s segue sem reprodução). Com IDF declarada (K,a,b,c,T,duração,fonte): I = K·T^a/(t+b)^c, Q = I·A/60. Área de contribuição: horizontal/inclinada/parede. |
| NBR 5626/8160/10844 tabelas | **Ausência declarada mantida** | Pesos, UHC, C e IDF entram como premissa do RT. |

## Fontes pesquisadas (web pública, 27/12/2026)

Métodos apenas — nenhum texto protegido nem tabela normativa paga copiada;
fórmulas públicas de método, coeficientes sempre como premissa de entrada.

- Rigidez direta / pórtico espacial 12×12: https://caltuto.com/pt/blog/metodo-da-rigidez-direta ·
  https://www.maxalmadabim.com.br/ferramentas/portico-espacial
- Analogia de grelha em lajes: https://periodicos.unb.br/index.php/ripe/article/download/46843/36273 ·
  https://revistas.uepg.br/index.php/ret/article/download/11650/209209209625/0
- ELU flexão, bloco retangular: https://fernandocalaiseng.com.br/ferramentas/flexao/
- Queda de tensão e Ib ≤ In ≤ Iz: https://engenhariamoderna.com.br/blog/queda-de-tensao-como-calcular/ ·
  https://4dvolt.com.br/blog/calculo-dimensionamento-circuito-nbr-5410
- SPDA (nível, esfera rolante, malha, descidas — parâmetros como entrada):
  https://tokenengenharia.com.br/guia-pratico-da-nbr-5419-protecao-contra-descargas-atmosfericas/
- Água fria (pesos, Hazen-Williams, pressão residual):
  https://greengoldengenharia.com.br/blog/2026/04/03/perda-de-carga-em-instalacoes-de-agua-fria-o-que-e-como-calcular-e-como-corrigir/
- Esgoto por UHC (método; valores como entrada):
  https://suporte.unmep.com.br/docs/documentacao-tecnica/esgoto/unidades-hunter-de-contribuicao
- Pluvial Q = I·A/60 e equação IDF (parâmetros como entrada):
  https://suporte.unmep.com.br/docs/documentacao-tecnica/aguas-pluviais/areas-e-vazao-de-projeto ·
  https://suporte.unmep.com.br/docs/documentacao-tecnica/aguas-pluviais/intensidade-pluviometrica

## O que rodou onde

- **Local, CPU desta VM** (Python 3.12, só stdlib): kernel, 26 testes
  (1,4 s) e geração dos 4 SVGs de exemplo. Evidência em `evidencia-testes.txt`.
- **Pool de IAs / Colab / LetsCloud: não usados** nesta frente (kernel
  determinístico pequeno; delegar não economizaria verificação).
- Pesquisa web pública para fontes/métodos citáveis (acima).

## Integração (para o pai)

Importar `aurion_lacunas_a` e chamar as funções com o mapa de premissas
declaradas da tela/RT; tratar `Recusa` exibindo `codigo` + `destrave`
(ausência declarada vira circuito, não erro genérico). Saídas são dicts
JSON-serializáveis + SVG em texto, sempre com `selo` (RT vazio).
Estado honesto: anteprojeto RT 0/21 **não muda** — o que fechou foi o
cálculo atrás da tela; assinatura, tabelas normativas, sondagem, IDF
local, análise de risco SPDA e critério da concessionária seguem
pendências nomeadas do RT/dados de campo.
