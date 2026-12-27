# Aurion BIM — seleção SINAPI por autonomia do dono (27/12/2026, noite11b)

Partida relatada pelo pai: **~98,28%** após F5, interface congelada,
base SINAPI oficial completa já ingerida (CAIXA 11/2026, MG), nada
publicar/contatar/gasto, Asaas por último, selo Lavras genérico com
caixa **NÃO APROVADO**, golden 10×20 dentro da lei. Dono 19:21: **total
autonomia para Muse escolher os candidatos SINAPI**. Escolher não é
confirmar — rótulo em tudo: **seleção Muse por autonomia do dono
27/12/2026; selo RT vazio 0/21; veredito profissional do RT**.
Cleber Dias, projetista.

## % honesto

**+0,01 → ~98,29% do produto, falta ~1,71%** (faixa 97,83–98,43%).
A seleção destrava o orçamento de ensaio com preço real da base, mas
seleção não é RT: **selecionado por Muse 54/147, confirmado RT 0/147,
RT 0/21, cliente 0, merge+CI/PR #2 pendente, gateway/NF/chave/termos
live 0, produção/TLS 0, corpus Minerva 0.** Incremento menor que o das
fatias F4/F5 de propósito: escolha de Muse é reversível pelo RT.

## Critério registrado (determinístico, reproduzível)

Motor `aurion_sinapi_selecao.py` + `gerar_pacote.py`, sobre a base
oficial em disco (`SINAPI-2026-11-formato-xlsx.zip`, SHA-256
`a0cc876c…4969c5` conferido — base trocada recusa e pede reauditoria;
15.795 registros MG). Módulos de ingestão/vínculo vendorizados byte a
byte de `sinapi-elementos-27dez`.

- **UF MG, mês 2026-11, regime sem desoneração (não desonerado)**,
  declarado: golden residencial unifamiliar sem declaração de
  enquadramento em desoneração (CPRB) — não se presume benefício
  fiscal; RT pode trocar, regime registrado em cada linha.
- **Gates duros**: categoria composição direta/insumo (receita/
  condicional só na allowlist de 10 fichas onde composição/kit oficial
  cobre o conjunto, com premissa escrita por ficha); tipo compatível;
  unidade exata; escore do vínculo ≥ 0,70; preço MG presente no regime;
  escore final ≥ 0,70. Fora do gate = não selecionado com motivo.
- **Escore final** = escore do vínculo + tokens do nome da ficha na
  descrição + aferição AF + especificação mais completa (tokens da
  descrição) + bônus de premissa declarada (residencial unifamiliar
  padrão médio, menor dimensão usual, circuitos terminais, embutir) −
  penalidades de contradição/falso amigo (rede aérea/enterrada, PCD sem
  ficha PCD, reassentamento, conjunto interruptor+tomada, variador de
  ventilador, espalhamento de terra p/ arbusto etc. — auditoria da 1ª
  passada derrubou 57→54, corrigindo regra, nunca código na mão).
- **Dimensão da ficha é gate**: parede 14 cm, porta 0,90 m, barra φ16,
  tomada de piso, piso permeável. **Preço nunca entra no escore**
  (testado: trocar preços não muda a escolha).
- **Desempate determinístico**: maior escore final → AF mais recente →
  especificação mais completa → código menor.

## Resultado — selecionado por Muse 54/147, confirmado RT 0/147

| Categoria | Selecionados | Não selecionados |
|---|---:|---:|
| Composição direta | 27 | 13 |
| Insumo | 17 | 3 |
| Receita a montar (allowlist kit/conjunto) | 5 | 25 |
| Condicional RT (allowlist kit/conjunto) | 5 | 16 |
| Não precificável por natureza | — | 36 (fora) |

Seleção completa com código/descrição/unidade/UF/mês/regime/preço/
fonte/premissa em `pacote/selecao-sinapi-autonomia.csv|json`
(hash da seleção `30a5d742…ec99b2d`). Não selecionados têm motivo
nomeado por linha: receita pede coeficientes do RT (pilar/viga/laje/
verga/circuitos…), condicional pede projeto (sondagem, concessionária,
classe…), e 16 direta/insumo sem candidato que passe nos gates —
luminária linear (base só tem plafon redondo/refletor/solar), caixa de
inspeção de esgoto (só aterramento), barra/estribo (só armação
secundária de rede elétrica), janela/bancada/deck/portão (só insumo,
sem composição), muro (só dreno de contenção), arbusto em m², piso
permeável (execução sem preço MG), tomada de piso, malha da laje, DR.
Ausência nomeada é resultado, não buraco escondido.

Aviso de sobreposição: fichas duplicadas do catálogo caem no mesmo
código (tomada baixa/média/alta → insumo:7528; QD + barramento + QD
unidade → insumo:39804; porta ×2, guarda-corpo ×2, tubos ×2) — somar
quantitativos sem o RT deduplicar é dupla contagem.

## F4 — parede e canaleta, orçamento de ensaio

- **Parede vedação 14 cm, 98,24 m² → composição 103324** — ALVENARIA
  DE VEDAÇÃO DE BLOCOS CERÂMICOS FURADOS NA VERTICAL DE 14X19X39 CM
  (ESPESSURA 14 CM) E ARGAMASSA DE ASSENTAMENTO COM PREPARO EM
  BETONEIRA. AF_08/2026 — **R$ 96,54/m²** (MG, 2026-11, sem
  desoneração, fonte SINAPI CAIXA/IBGE). Premissa declarada: bloco
  cerâmico furado na vertical casa a fixture F1 (nominal 400×200 com
  junta de 10 mm, espessura 140 mm); concreto vazado (103318,
  R$ 112,97/m²) e aparente (103338) são alternativas nomeadas p/ o RT.
  O topo antigo 101159 (espessura 10 cm) foi recusado pelo gate.
- **Canaleta de verga/contraverga, 4,40 m → nenhum código**: os 8
  candidatos da base são insumos de viga de madeira, incompatíveis com
  canaleta de alvenaria. Ausência de composição nomeada; receita/
  coeficiente é do RT, nada inventado.
- **Orçamento de ensaio** (`pacote/orcamento-ensaio-f4.csv|json`):
  98,24 × R$ 96,54 = **R$ 9.484,09 — total parcial nomeado** (só
  parede; canaleta sem preço fora do total). **BDI ausente declarado**,
  nenhum percentual inventado. Critério de medição não declarado
  (quantidade = área líquida paginada das fiadas; critério é do RT).

## Testes / interface congelada

- **8/8 novos OK** (`evidencia-testes.txt`): parede escolhe 103324 e
  não o topo 10 cm, preço fora do escore, canaleta não seleciona,
  total parcial R$ 9.484,09 com BDI ausente, sem preço no regime não
  seleciona, contradição simples×paralelo, terreno fora da lei recusa
  citando LC 156/2008 Anexo III, selecionado ≠ confirmado.
- **Interface congelada provada**: screenshot 1440×900
  (`screenshots/01-viewport-congelada.png`, erros/rede/overflow = 0,
  conferida visualmente) com SHA-256 **idêntico** ao das rodadas
  anteriores (`81d072b2ae27950f…`) e `index.html` idêntico
  (`843f17724f7d3ca9…`). Nenhum arquivo de UI tocado — a tela ainda diz
  "sem base SINAPI", desatualizado e intocado pela regra do dono.
- Regeneração: `python3 gerar_pacote.py && python3 -m unittest
  discover -s tests && node gerar_screenshots.mjs`

## Marketing (onda 0 Lavras, rascunho)

`MARKETING-ATUALIZACAO-27DEZ.md` atualizado: livro de prova (54
seleções com critério e preço da base, parede 103324, total parcial de
ensaio, canaleta sem código nomeada), legenda sem percentual, lacuna
no mesmo tamanho (confirmado 0/147, RT vazio, zero cliente), lista do
que não dizer. **Nada publicado, ninguém contatado.**

## Concorrentes — onde cada um ainda ganha

Valores relatados pelo dono (27/12; não reverificados nesta rodada).

| Concorrente | Ganha em | Aurion responde |
|---|---|---|
| AltoQi (~R$ 10.704/ano) | base de custos própria, orçamento pronto | seleção SINAPI MG com critério/premissa por item e preço da base oficial; falta RT confirmar (0/147) e BDI |
| Revit (~R$ 10.735/ano) | autoria BIM, famílias, quantitativo maduro | quantitativo das fiadas ligado a código/preço com gate de espessura; famílias/orçamento confirmado = falta |
| Archicad (~R$ 8.205–9.652/ano) | autoria/render/biblioteca | ausência nomeada por item em vez de código errado; biblioteca = falta (F6) |

Diferencial sustentado: o Aurion escolhe com critério auditável,
mostra a premissa de cada escolha, recusa o código errado (topo de
10 cm, viga de madeira p/ canaleta) e nomeia o que não tem código —
orçamento de ensaio que não nasce de chute.

## Rota de delegação / descartado

Skills da casa: paginacao-alvenaria-estrutural-aurion (F4) → SINAPI
extrator mensal → demo-prova-numero-um-por-vez →
terrenos-lavras-dentro-da-lei → no-ai-slop no texto. Código local
direto (CPU, stdlib); pool gratuito e Colab não usados. Descartado:
escolher pelo menor preço, selecionar receita/condicional sem kit que
cubra o conjunto, inventar coeficiente da canaleta ou BDI, chamar
seleção de confirmação RT, tocar UI, publicar/contatar, Asaas live,
merge, PR #2.

## Falta / próximos passos (dono/RT)

1. **RT habilitado**: confirmar/recusar as 54 seleções (0/147), trocar
   premissas/regime se for o caso, montar receita da canaleta e das
   demais receitas, fechar critério de medição e BDI, assinar (0/21).
2. **Software**: F6 catálogos de fabricante com fonte/data; deduplicar
   fichas sobrepostas antes de somar quantitativo; selo oficial da
   Prefeitura quando localizado; descongelar tela só com ordem do dono.
3. Merge+CI verde lido ao produto; **PR #2 só com o dono**. Gateway/NF/
   chave/termos (Asaas por último), produção/TLS, corpus Minerva,
   cliente.

## Push/commit (regra pétrea)

A preencher após o push e leitura de volta (branch
`aurion/sinapi-selecao-autonomia-27dez`, sem merge, PR #2 intocado).
