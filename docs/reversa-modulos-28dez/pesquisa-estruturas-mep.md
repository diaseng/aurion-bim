# Aurion — pesquisa clean-room: estruturas e MEP (28/12/2026)

Módulos no escopo: **Vesta, Vulcano, Jupiter, Netuno, MEP (transversal) e Mercurio**.
Concorrentes de referência funcional: Revit, AltoQi Builder, Eberick/QiBuilder, TQS e Archicad.

## Método e limites (clean-room)

- Descrição **funcional genérica** do que o mercado espera de cada ferramenta
  (ex.: "dimensionar circuito e gerar quadro de cargas"), sem copiar texto,
  ícones, layout, nomes de comando, atalhos ou organização de tela de terceiros.
- Fontes: páginas públicas dos fabricantes (listadas ao fim), normas ABNT citadas
  por número/tema e os arquivos internos abaixo. Nenhum código, biblioteca ou
  conteúdo protegido de concorrente foi usado.
- Estado Aurion conferido em:
  `projeto-completo-rufos-calhas-28dez/MATRIZ-COMANDOS.md` (210 comandos,
  197 ligáveis, 13 sem kernel nomeados na rodada 2) e `RELATORIO.md` do mesmo
  diretório (fechamento posterior: **213/213 comandos executando**, incluindo
  parede curva, render via pacote Colab, importação IFC subset, central local de
  ensaio e `cob.rufos-calhas` / `cob.rufos-calhas-detalhe` /
  `ger.projeto-completo`).
- Regra pétrea aplicada: **software é ferramenta; veredito/certificação é do
  profissional habilitado (RT)**. Selo RT vazio 0/21, prefeitura NÃO APROVADO,
  SINAPI MG 2026-11 seleção 54/147 e confirmado RT 0/147 — nada nesta matriz
  transforma cálculo em aprovação.
- Prioridade tela→API:
  - **P0** — kernel/comando já ligável na matriz; falta só ligar à tela e provar
    na viewport do projeto (botão sem função real não conta).
  - **P1** — kernel existe mas parcial/por premissa; aprofundar cálculo,
    validação e folha antes de vender como equivalente.
  - **P2** — lacuna real: kernel novo necessário.
  - **P3** — gate de produção/RT/cliente (central multiusuário, selo oficial,
    catálogo de fabricante licenciado); não prometer antes da prova.

## Leitura rápida por módulo

| Módulo Aurion | Papel inferido da matriz | Força atual provada | Lacuna que o concorrente expõe |
|---|---|---|---|
| Vesta | Arquitetura, alvenaria, cobertura | Paginação de alvenaria F1–F5, telhado 2 águas + sistema de rufos/calhas gerado de uma vez, parede curva (arco 16 seg.), famílias paramétricas | Editor visual de família, escada/rampa/guarda-corpo paramétricos profundos, parede cortina, forro/piso por camadas com quantitativo por camada |
| Vulcano | Estrutural (concreto, aço, madeira, LSF/wood frame, fundações) | Pórtico ELU/ELS, 2ª ordem (P-Δ + P-δ + flambagem), não-linearidade física + fluência/retração, fila steel/wood executada, sondagem/fundações | Detalhamento de armadura editável barra a barra, laje protendida, pré-moldado, interação solo-estrutura, editor de ligações metálicas |
| Jupiter | Elétrica (e SPDA/FV por premissa) | OA elétrica, redes executivas: unifilar, quadro, DR/SPDA por premissa, materiais/peças | Dimensionamento completo NBR 5410 com queda de tensão/curto-circuito/seletividade, entrada de energia por concessionária, luminotécnica |
| Netuno | Hidrossanitário, pluvial, irrigação | OA hidrossanitário, pluvial de cobertura com Manning/NBR 10844, irrigação externa E7 | Pressão/perda de carga em rede pressurizada completa, esgoto com ventilação dimensionada, reservatório/bombeamento, água quente, reuso |
| MEP (transversal) | Sistemas, redes em grafo, passagens | `ger.sistemas`, redes em grafo (rodada 65), clash MEP nas fiadas, quantitativo por rede | Dutos/climatização, gás, PPCI, cabeamento estruturado, suportes/hangers, planta de passagens/furos |
| Mercurio | Compatibilização, clash, BCF, CDE | Clash 3D + colaboração BCF (rodada 73), OA compatibilização, CDE conta/PDM, alertas rufos/calhas | Regras de clash configuráveis com tolerância, issue workflow com responsáveis/prazos, importação IFC de terceiro validada em escala, central de produção |

---

## 1. Vesta — arquitetura, alvenaria e cobertura

Referência funcional: Revit/Archicad (modelagem arquitetônica paramétrica) e
Eberick/Builder (modulação de alvenaria estrutural/vedação integrada).

| Ferramenta concorrente (genérica) | Equivalente Aurion / lacuna | Norma / cálculo | Prioridade |
|---|---|---|---|
| Parede paramétrica por tipo/camadas, junções automáticas | **Existe** — `modelo.desenhar-parede`, trocar tipo, parâmetro de tipo, duplicar tipo | NBR 15575 (desempenho), NBR 16868 se estrutural | P0 ligar camadas à tela |
| Parede curva / forma livre | **Existe (fechado 28/12)** — arco paramétrico 16 segmentos, comprimento real | Geometria; quantitativo por comprimento real | P0 provar na viewport |
| Porta/janela hospedada com etiqueta e tabela | **Existe** — inserir família, etiquetar, tabela de portas | NBR 9050 (vão/acessibilidade), luz/ventilação municipal | P0 |
| Ambiente com área, perímetro, acabamentos | **Existe** — criar/editar ambiente, áreas, tabela de ambientes | Código de obras local; NBR 15575 | P0; P1 acabamento por face |
| Piso/laje arquitetônica, forro, contrapiso por camadas | **Parcial** — massa→paredes/laje; quantitativo de paredes | NBR 15575-3 (pisos), carga permanente p/ Vulcano (NBR 6120) | P1 quantitativo por camada |
| Telhado por águas, platibanda, cumeeira | **Existe** — telhado 2 águas no fluxo rufos/calhas | NBR 10844 (contribuição), carga de vento NBR 6123 | P0; P1 múltiplas águas/recortes |
| Calha/rufo/contra-rufo/tampa/bocal como sistema | **Existe e é diferencial** — `cob.rufos-calhas` + detalhe DET-COB-01; concorrente tende a modelar calha por aresta e repetir rufo manualmente | NBR 10844: Q=I·A/60, declividade mín. 0,5%, condutor Ø mín. 70 mm, Manning lâmina 80% declarada | P0 demo; P1 catálogo de perfis |
| Paginação/modulação de alvenaria com fiadas e contagem | **Existe e é diferencial** — F1 motor de fiadas, F2 prancha A1 + clash MEP, F4 candidato SINAPI MG, F5 animação bloco a bloco | NBR 16868 (estrutural) / modulação de vedação; SINAPI por UF | P0; P1 verga/contraverga/cinta automáticas |
| Escada, rampa, guarda-corpo paramétricos | **Lacuna nomeada** — não consta comando dedicado na matriz | NBR 9050, NBR 9077 (saídas), código local | P1 (residencial/kitnet exige) |
| Parede cortina / esquadria composta | **Lacuna** | NBR 10821 (esquadrias), desempenho térmico NBR 15575-4 | P2 |
| Massa conceitual → elementos | **Existe** — `modelo.massa`, `modelo.massa-elementos` | Estudo de viabilidade/zoneamento Lavras | P0 |
| Terreno, platô, movimentação de terra | **Existe** — `modelo.terreno`, Topos E1/E4 | Levantamento do usuário; OSM só referência | P0; P1 corte/aterro quantificado |
| Editor visual de família/objeto paramétrico | **Lacuna nomeada no RELATORIO** — famílias executam, editor visual falta | — (produtividade) | P1 |
| Fases, opções de projeto, comparar/aceitar opção | **Existe** — `ger.fases`, `ger.opcoes`, atribuir/comparar/aceitar | — | P0 |
| Folhas, vistas, cotas associativas, tabelas editáveis | **Existe** — planta/corte/elevação, montar folha, exportar SVG, cota associativa, editar via tabela | NBR 6492/10068 (desenho), selo RT vazio | P0; P3 selo oficial |

## 2. Vulcano — estrutural

Referência funcional: Eberick e TQS (concreto armado/protendido, alvenaria
estrutural, fundações, detalhamento), Revit/Archicad (modelo analítico e
armadura 3D), Builder (integração estrutura×instalações).

| Ferramenta concorrente (genérica) | Equivalente Aurion / lacuna | Norma / cálculo | Prioridade |
|---|---|---|---|
| Lançamento pilar/viga/laje com eixos e níveis | **Existe** — datum, federado vivo Vulcano/Jupiter/Netuno, OA estrutural | NBR 6118, NBR 6120 (ações) | P0 |
| Modelo analítico automático a partir do físico | **Parcial** — pórtico ELU/ELS executado; associação físico↔analítico editável não provada na matriz | NBR 6118 (rigidez, fissuração), NBR 8681 (combinações) | P1 |
| Análise pórtico espacial / grelha de lajes | **Parcial** — pórtico provado; grelha/MEF de placa não nomeada | NBR 6118 ELS (flecha, fissura) | P1 |
| Vento, estabilidade global, 2ª ordem | **Existe** — vento (rodada 66), P-Δ + P-δ + flambagem (rodada 71) | NBR 6123:2023, NBR 6118 (γz, efeitos globais/locais) | P0 mostrar relatório |
| Não-linearidade física, fluência e retração | **Existe** — rodada 72 | NBR 6118 (fluência/retração, ELS) | P0; P1 análise incremental construtiva = P2 |
| Dimensionamento viga/pilar/laje com avisos normativos | **Parcial** — dimensionamento completo dos complementares (rodada 64/65); avisos por elemento a provar | NBR 6118 ELU/ELS, cobrimento, armadura mínima/máxima | P1 |
| Detalhamento de armadura editável (barra, dobra, tabela de aço) | **Lacuna principal vs Eberick/TQS** — quantitativo existe via Saturno, editor de armadura não consta | NBR 6118 (ancoragem, emenda, detalhamento), NBR 7480 (aço) | **P1 alto** — é o entregável que o RT assina |
| Fundações: sapata, bloco, estaca, tubulão, radier | **Parcial** — sondagem e fundações (campo/circuito RT) executado | NBR 6122, NBR 6118 (blocos), capacidade de carga por sondagem | P1; interação solo-estrutura (molas/recalque) P2 |
| Alvenaria estrutural: parede, verga, graute, elevação | **Parcial forte** — paginação Vesta + clash; dimensionamento de parede (fp) não nomeado | NBR 16868-1/-2/-3 | P1 ligar Vesta→Vulcano |
| Aço: perfil, ligação, verificação completa | **Parcial** — fila steel/wood e perfis; ligações paramétricas não nomeadas | NBR 8800, NBR 14762 (formados a frio/LSF) | P1 verificação; P2 editor de ligação |
| Madeira / wood frame / LSF com painel e corte de fábrica | **Existe amplo** — ArchiFrame, cadwork/Dietrich's/hsbcad, FRAMECAD, MiTek, SEMA, Vertex, mCalcLSF, Strucsoft/Be.Smart (equivalentes funcionais executados) | NBR 7190 (madeira), NBR 14762/15253 (LSF) | P0 consolidar numa tela só |
| Laje treliçada / nervurada / protendida | **Lacuna** — não consta na matriz | NBR 6118 (protensão ELS-D/F, ELU), NBR 14859 (treliçada) | P2 (protendida), P1 (treliçada residencial) |
| Pré-moldado, parede de concreto moldada in loco | **Lacuna** | NBR 9062, NBR 16055 | P2 |
| Escada/rampa estrutural, reservatório, muro de arrimo | **Parcial** — peso de água em calha p/ RT é exemplo; elementos especiais não nomeados | NBR 6118, empuxo NBR 6122/geotecnia | P1 reservatório/muro (demanda local) |
| Planta de cargas nas fundações, relatório de cálculo | **Parcial** — relatórios executam; planta de cargas nomeada a provar | NBR 6122, memória p/ RT | P1 |
| Quantitativo forma/concreto/aço → orçamento | **Existe** — Saturno SINAPI por UF, candidato por elemento | SINAPI da UF, regime/data-base declarados, RT confirma 0/147 | P0; P3 confirmação RT |

## 3. Jupiter — elétrica, SPDA e fotovoltaico

Referência funcional: AltoQi Builder (instalações elétricas/SPDA/FV com cálculo
normativo brasileiro) e Revit MEP (circuitos, quadros, cargas).

| Ferramenta concorrente (genérica) | Equivalente Aurion / lacuna | Norma / cálculo | Prioridade |
|---|---|---|---|
| Ponto elétrico/iluminação com carga e comando | **Existe** — OA Jupiter, redes executivas | NBR 5410 (previsão de cargas), NBR ISO/CIE 8995 (iluminância) | P0 |
| Eletroduto/caixa com traçado e fiação automática por caminho econômico | **Parcial** — redes em grafo; roteamento automático de fiação não nomeado | NBR 5410 (taxa de ocupação, condutor) | P1 |
| Circuito, quadro de cargas, balanceamento de fases | **Existe** — quadro e unifilar (rodada 67) | NBR 5410, demanda por concessionária local | P0; P1 balanceamento automático |
| Dimensionamento condutor/disjuntor, queda de tensão | **Parcial/por premissa** — DR/SPDA declarados "por premissa" | NBR 5410 (capacidade, queda ≤ limites, proteção) | **P1 alto** — sem isso não é equivalente ao Builder |
| Curto-circuito, seletividade, coordenação de proteção | **Lacuna** | NBR 5410, NBR IEC 60909 (curto), curvas de fabricante | P2 |
| Aterramento, DR, DPS | **Parcial por premissa** | NBR 5410, NBR 5419 (DPS) | P1 |
| SPDA: avaliação de risco, captor, descida, malha | **Parcial por premissa** — concorrente já anuncia adequação à edição nova da norma de SPDA | NBR 5419 (risco, nível de proteção, método) | P1 risco + método; não vender só premissa |
| Entrada de energia / padrão concessionária | **Lacuna** — depende de norma da distribuidora (MG: concessionária local) | Norma da concessionária + NBR 5410 | P1 (kitnet/comercial em Lavras) |
| Fotovoltaico: arranjo, inversor, geração estimada | **Parcial** — alerta rufo×FV existe; dimensionamento FV não nomeado | NBR 16690, NBR 16274, regulação de GD vigente | P1 |
| Luminotécnica (lux por ambiente, luminária) | **Lacuna** — aberturas luz/ventilação (Apolo) é natural, não artificial | NBR ISO/CIE 8995-1 | P2 |
| Cabeamento estruturado / telecom | **Lacuna** (Builder tem) | NBR 14565 | P2 |
| Barramento blindado, gerador, nobreak | **Lacuna** | NBR 5410, NBR 14039 (média tensão quando aplicável) | P3/P2 por demanda |

## 4. Netuno — hidrossanitário, pluvial e irrigação

Referência funcional: AltoQi Builder (hidrossanitário com dimensionamento
normativo) e Revit/Archicad MEP (tubulação com declividade e sistema).

| Ferramenta concorrente (genérica) | Equivalente Aurion / lacuna | Norma / cálculo | Prioridade |
|---|---|---|---|
| Aparelho sanitário/ponto de água com peça e vazão | **Existe** — OA Netuno, biblioteca hidráulica (rodada 69) | NBR 5626 (água fria), NBR 8160 (esgoto) | P0 |
| Rede de água fria: traçado, diâmetro, pressão, perda de carga | **Parcial** — redes em grafo; cálculo de pressão trecho a trecho a provar | NBR 5626 (pressões mín./máx., velocidade, perda de carga) | **P1 alto** |
| Reservatório, barrilete, coluna, bombeamento | **Lacuna nomeada** — não consta comando dedicado | NBR 5626 (reserva, recalque), NBR 12214 (bombeamento, referência) | P1 |
| Água quente (aquecedor, recirculação, isolamento) | **Lacuna** | NBR 7198 | P2 |
| Esgoto: ramal, tubo de queda, ventilação, caixa de inspeção/gordura | **Parcial** — OA hidrossanitário; ventilação dimensionada a provar | NBR 8160 (UHC, declividades, ventilação) | P1 |
| Pluvial de cobertura: calha, condutor, extravasor | **Existe e é diferencial** — área (a+h/2)·b, Q=I·A/60, Manning, auto-seção, Ø mín. 70 mm, tampas/bocais | NBR 10844 | P0 demo |
| Pluvial de terreno, drenagem, caixa de areia, destino final | **Parcial** — destino pluvial separado alertado (Flora/Naiade); rede de terreno a provar | NBR 10844, lei municipal de drenagem | P1 |
| Irrigação externa por setor/emissor | **Existe** — E7 irrigação | Vazão/pressão do emissor, perda de carga | P0 |
| Piscina: filtragem, retorno, casa de máquinas | **Parcial** — Naiade espelho d'água/piscina; hidráulica de piscina não nomeada | NBR 10339 | P1 (quintal/pousada é demanda da casa) |
| Reuso de água cinza/pluvial, fossa séptica/sumidouro | **Lacuna** | NBR 15527 (pluvial), NBR 17076 (fossa/sumidouro, verificar edição vigente) | P1 rural/sem rede |
| Gás predial (GLP/GN): rede, regulador, ventilação | **Lacuna** (Builder tem) | NBR 15526, NBR 13523 (central GLP) | P2 |
| PPCI: hidrante, extintor, rota de fuga, sinalização | **Lacuna** (Builder tem) — depende de norma estadual do Corpo de Bombeiros MG | NBR 13714 (hidrantes), ITs estaduais MG | P1 comercial; RT/AVCB é do profissional |
| Climatização: carga térmica por ambiente, duto, equipamento | **Lacuna** — concorrente anuncia carga térmica vinculada ao ambiente | NBR 16401, NBR 15575-4/-5 | P2; P1 carga térmica simplificada |

## 5. MEP transversal — sistemas que cruzam Jupiter/Netuno/Vulcano

Referência funcional: Revit MEP e Archicad MEP Designer (sistema conectado,
conexão automática, declividade sem quebrar ligação, conexões abertas
destacadas) e Builder (planta de passagens, compatibilização IFC/BCF).

| Ferramenta concorrente (genérica) | Equivalente Aurion / lacuna | Norma / cálculo | Prioridade |
|---|---|---|---|
| Sistema conectado (circuito/rede) com fluxo/carga propagados | **Existe** — `ger.sistemas`, redes em grafo | Conforme disciplina (5410/5626/8160) | P0 |
| Conexão automática de ramal, curva, tê ao traçar | **Parcial** — a provar na tela; biblioteca de peças existe | Peças por catálogo próprio (sem copiar fabricante) | P1 |
| Declividade editável sem desconectar a rede | **Parcial** — pluvial recusa abaixo de 0,5% sem clamp (correto); edição interativa a provar | NBR 8160/10844 declividades mínimas | P1 |
| Alerta de conexão aberta / ponto sem sistema | **Parcial** — `ger.avisos` existe; regra MEP específica a nomear | — (qualidade do modelo) | P1 barato e vendável |
| Planta de passagens / furos em viga/laje/parede | **Lacuna** — clash nas fiadas existe, furo com reforço não | NBR 6118 (furos em viga/laje), NBR 16868 | **P1 alto** — dor clássica obra |
| Suportes, abraçadeiras, hangers e espaçamento | **Parcial** — suportes de calha a cada 0,60 m; rede interna não | NBR 5626/8160 (fixação), fabricante | P2 |
| Isolamento térmico/acústico de tubo/duto | **Lacuna** | NBR 16401, NBR 15575 | P2 |
| Quantitativo por rede (tubo, conexão, fio, eletroduto) → SINAPI | **Existe** — materiais/peças rodada 67, Saturno por UF | SINAPI UF, perda declarada | P0 |
| Isométrico / esquema vertical automático | **Parcial** — unifilar elétrico existe; isométrico hidráulico a provar | Representação NBR 5626/8160 | P1 |
| Detalhamento de fabricação (spool, lista de corte) | **Parcial** — corte de chapa de calha/rufo com transpasse/perda; spool de tubo não | — (execução) | P2 |

## 6. Mercurio — compatibilização, colaboração e interoperabilidade

Referência funcional: Revit (worksharing, interferência), Archicad (detecção de
colisão + issue em BCF, colaboração em nuvem), Builder/Eberick (IFC/BCF entre
estrutura e instalações), TQS (BIM estrutural).

| Ferramenta concorrente (genérica) | Equivalente Aurion / lacuna | Norma / cálculo | Prioridade |
|---|---|---|---|
| Detecção de interferência entre disciplinas | **Existe** — `ger.clash`, clash 3D rodada 73, alertas nomeados (condutor×esquadria, calha×platibanda, rufo×FV, descida×deck/piscina) | Tolerância declarada; regra por par de disciplinas | P0; P1 regras configuráveis |
| Issue BCF com vista, responsável, status | **Existe** — colaboração BCF rodada 73 | BCF (buildingSMART), fluxo de aprovação do RT | P0; P1 prazos/responsável |
| Exportar/importar IFC | **Parcial** — exportação executa; importação é parser STEP subset com candidatos inseridos (28/12) | IFC4, MVD de referência; validar com arquivo de terceiro | P1 robustez; P3 prometer round-trip total |
| Importar modelo externo (arquitetura de terceiro) como referência | **Parcial** — via IFC subset; referência travada/não editável a nomear | — | P1 |
| Worksets, reserva de elemento, conflito | **Existe local** — worksets com reserva/conflito; central de ensaio com conflito por revisão | — | P0 local; **P3 central multiusuário de produção (gate nomeado)** |
| CDE: conta, versões, PDM, trilha de auditoria | **Existe** — OA CDE conta/PDM | ISO 19650 (conceito de CDE, sem alegar certificação) | P0; P1 permissões por papel |
| Comparar revisões / o que mudou entre entregas | **Parcial** — comparar opções existe; diff de revisão de modelo a nomear | — | P1 |
| Checagem de regras (código de obras, acessibilidade, desempenho) | **Parcial** — DAP Lavras checklist+memorial, leis municipais, aberturas luz/ventilação | LC municipal Lavras, NBR 9050, NBR 15575 | P1 expandir regras com fonte/data |
| Quantitativo federado único (arquitetura+estrutura+MEP) | **Existe** — projeto completo ponta a ponta `ger.projeto-completo`, SINAPI por UF | SINAPI UF/regime/data-base; RT confirma | P0 demo; P3 cliente real |
| Render/apresentação a partir do modelo federado | **Existe via Colab** — pacote com hash, nenhum render fingido | — | P0 (regra da casa) |

---

## Ordem de implementação tela→API recomendada

1. **P0 — ligar e provar o que já executa** (213/213): Vesta paginação+rufos/calhas,
   Vulcano pórtico/2ª ordem/fluência, Jupiter quadro/unifilar, Netuno pluvial,
   Mercurio clash/BCF, projeto completo num projeto só. Critério: screenshot da
   viewport branca por módulo, zero botão falso, teste HTTP por comando.
2. **P1 alto — fechar o entregável do RT**: editor de armadura Vulcano (barra,
   dobra, tabela de aço); Jupiter dimensionamento NBR 5410 (condutor, queda de
   tensão, DR/DPS) saindo do "por premissa"; Netuno pressão/perda de carga
   NBR 5626 + esgoto/ventilação NBR 8160; MEP planta de passagens/furos.
3. **P1 — completar residencial/kitnet Lavras**: escada/rampa/guarda-corpo
   (NBR 9050/9077), laje treliçada, alvenaria estrutural dimensionada ligando
   Vesta→Vulcano (NBR 16868), reservatório/bombeamento, entrada de energia da
   concessionária, FV dimensionado, PPCI MG, editor visual de família.
4. **P2 — ampliar mercado**: protensão, pré-moldado, parede cortina, gás,
   climatização/carga térmica, cabeamento, luminotécnica, curto-circuito/
   seletividade, interação solo-estrutura.
5. **P3 — gates, sem promessa antecipada**: central multiusuário de produção,
   selo oficial/RT assinando (0/21), SINAPI confirmado pelo RT (0/147),
   catálogos de fabricante licenciados, produção TLS/domínio e cliente.

## Riscos e honestidade comercial

- Eberick/TQS vencem hoje em **detalhamento de armadura e profundidade de
  concreto**; Builder vence em **cálculo normativo de instalações brasileiras**
  (elétrica, hidrossanitário, PPCI, SPDA, gás, climatização, FV, cabeamento);
  Revit/Archicad vencem em **modelagem geral, família/objeto e colaboração**.
  Aurion vence onde já provou: **fluxo único arquitetura→estrutura→MEP→clash→
  folha→SINAPI por UF**, paginação de alvenaria com clash nas fiadas e sistema
  de rufos/calhas gerado de uma vez — vender prova, não paridade total.
- Todo número de cálculo sai com premissa, norma e data; divergência SINAPI
  entre estados fica em quarentena, sem média (regra da casa).
- Nenhum item P1/P2 acima deve ser anunciado como pronto antes de kernel +
  teste + screenshot; item "por premissa" se rotula por premissa na tela.

## Fontes públicas consultadas (só função/dor, nada copiado)

- AltoQi — Eberick/Builder, estruturas e instalações, cálculo normativo BR,
  compatibilização IFC/BCF: https://altoqi.com.br/segmentos/projetistas
- AltoQi — release Eberick/Builder (telas soldadas, protensão, planta de
  passagens, carga térmica, SPDA): https://lps.altoqi.com.br/release-2026-eberick-e-builder
- TQS — análise, dimensionamento, detalhamento, BIM, vento NBR 6123:
  https://www.tqs.com.br/v25/ e https://www.tqs.com.br/systems/tqs-pleno-advanced/1i8l6m8nu6
- Autodesk Revit — modelo analítico, armadura 3D, MEP sistemas/circuitos:
  https://www.autodesk.com/au/products/revit/product-details
- Graphisoft Archicad — modelo analítico estrutural, MEP, clash/BCF:
  https://www.graphisoft.com/en-br/plans-and-products/archicad/ e
  https://support.graphisoft.com/hc/en-us/articles/52111350238225-MEP-Designer-Modeling-documentation-and-calculations
- Internos Aurion: `MATRIZ-COMANDOS.md` e `RELATORIO.md` em
  `projeto-completo-rufos-calhas-28dez/` (estado, comandos, limites nomeados).
