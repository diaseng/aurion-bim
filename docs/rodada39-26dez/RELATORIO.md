# Aurion BIM, rodada 39 de 26/12/2026

Duas entregas: (a) push aprovado do pacote da rodada 38 para o PR#1
draft, conferido, sem merge; (b) rodada 39 local, sem push — armadura
e detalhamento com RT declarado (quadro de barras P1-P3), sobre a
demanda já calculada no mesmo modelo federado um GUID (lote-base
Lavras 10x20), com prancha EST-07. CI não afirmado, sem merge,
deploy, contato, gasto ou dado real. Rota: Muse local, nada em pool
ou Colab.

Selo em tudo: anteprojeto; executivo só com responsável técnico
habilitado e ART/RRT. Cleber é projetista, nunca engenheiro ou
arquiteto. Software é ferramenta, o veredito é do profissional
habilitado; bitola, quantidade, comprimento, cobrimento, espaçamento,
seção útil e densidade são declaração do RT com fonte nomeada — sem
declaração, ausência declarada, nunca tabela inventada. Identidade do
produto vigente (grafite/aço, Minerva âmbar contida), fora identidade
pessoal Instagram/Cartografia do Passo, tela limpa sem bastidor.

## (a) Push da rodada 38 — conferido, sem merge

- Repo `diaseng/aurion-bim`, PR#1 draft, branch
  `fase0/ci-sem-mascara-glb-gitignore`: head
  `b79c23392234b7c707b697d5b729e9b85782a251` ->
  `d16ccbfb47b002cb30df20c9d1864e734f94d459`, arquivos do PR
  597 -> 678, commits 19 -> 20, `draft=true`, `merged=false`, estado
  aberto (conferido via `pull_request_read` após o push;
  `docs/rodada38-26dez/resistencia_secoes.py` relido nesse SHA).
- 81 arquivos UTF-8 em `docs/rodada38-26dez/` (caminho novo, conferida
  a ausência remota antes do push, nada sobrescrito; identidade já
  estava em `docs/identidade/` e não foi duplicada).
- Binário que o conector não sobe, nomeado e local:
  `rodada38-26dez/screenshots/desktop.png` (idem PNGs anteriores).
- Check runs do PR#1 após o push: **0** (`get_check_runs`,
  `total_count: 0`). CI não afirmado; primeiro check segue pendência
  do dono. Staging em `workspace/aurion-rodada38-push/` + registro de
  sync ao lado.

## (b) Rodada 39: armadura/detalhamento com RT declarado

**`armadura.py`** sobre o federado das rodadas 20-38 intacto. A
demanda vem do modelo, sem espelho: momento do lance da escada
**10,915 kN·m**, lance da rampa **10,547 kN·m** e reação total
nomeada na fundação **93,322 kN** (rodadas 37-38). Bitola,
quantidade, comprimento, cobrimento, espaçamento, b/d_util e
densidade **não são inventados nem vêm de tabela**: são declaração do
RT, elemento a elemento (escada P1, rampa P2, fundação P3), **com
fonte nomeada obrigatória**. Modelo do caso nasce **sem declaração**:
as 3 posições saem `ausencia_declarada`, demanda pronta e quadro
vazio para o RT, nenhum passo de cálculo, nenhum veredito. Declaração
parcial vale (declarado calcula, resto ausência; sem densidade
declarada, massa é ausência). Com declaração, o software faz só a
aritmética conferível à mão do declarado: As = n·π·d²/4, comprimento
total = n·L, massa = As·L·densidade declarada e taxa geométrica
As/(b·d_util) quando o RT declara b e altura útil. **As requerido
não é calculado**: coeficientes, combinações, ancoragem/emenda/
gancho, estribos/cisalhamento, fissuração e classe de agressividade
seguem ausência declarada do RT com a cópia licenciada. **Recusa sem
clamp** sem alterar a declaração anterior: sem fonte, incompleta,
campo/elemento fora do escopo, quantidade não inteira, não positivo,
não numérico, b sem d_util (e vice-versa).

**Exemplo fictício separado** (`memoria_exemplo_ficticio`, rotulado na
memória MD/JSON, **não aplicado ao modelo**, não é tabela de norma
nem recomendação de bitola) confere a aritmética: P1 escada
10 × Ø10 mm, As **785,398 mm²** (7,854 cm²), L total 45,00 m, massa
**27,744 kg**, taxa **0,009696**; P2 rampa 12 × Ø10 mm, As
**942,478 mm²**, L total 48,00 m, massa **29,594 kg**, taxa
**0,008727**; P3 fundação 8 × Ø10 mm, As **628,319 mm²**, L total
12,80 m, massa **7,892 kg**; massa total do exemplo **65,230 kg** com
densidade declarada no exemplo. **Propagação:** com declaração
registrada, mover o nível cobertura 2,80 -> 3,00 m recalcula o
momento da escada (14,019 kN·m), mesmos GUIDs, e a armadura declarada
não muda sozinha — mudar barra é decisão do RT. Normas citadas sem
tabela: ABNT NBR 6118, 7480, 6122, 6120, 8681, 9050 e 6492.
Quantitativo Saturno: kg só com declaração e densidade do RT, preço
ausente, nunca zero. Matriz par a par: 6 pares, GUIDs todos no
modelo. Proxy 180 triângulos na viewport, 12.000 no render. Lavras
na régua intacta.

**Prancha** (`pranchas_rodada39.py`, A3 paisagem, 1:20 declarada,
carimbo Rev. R39, GUIDs do mesmo modelo, selo anteprojeto e
assinatura do RT/ART-RRT vazia): **EST-07** quadro de barras P1-P3 —
demanda do modelo, campo de bitola/quantidade/cobrimento vazio
nomeado ausência declarada sem declaração do RT; com declaração,
mostra barras, As, comprimento total, massa e estado sem veredito.
Exemplo fictício não entra na folha. Soma-se às 12 folhas anteriores
(13 no total). Na viewport, aba **Armadura** sobre a mesma planta com
ficha (momentos 10,91/10,55 kN·m, total 93,32 kN, P1-P3, EST-07,
bitola/cobrimento/As requerido e preço ausentes).

## Screenshot da viewport

`screenshots/desktop.png` (1440x900, SHA-256
`90008cfbd5d2694f5ff4d120ffea20f75ae85b842fc3aa56b7f16088f1f4258f`,
conferido visualmente): aba Armadura ativa, planta técnica inteira do
lote 10x20 m, overlay do quadro P1-P3 sobre a casa e ficha "Armadura
e detalhamento — RT declarado", Minerva contida, selo
anteprojeto/ART-RRT e atribuição OpenStreetMap (ODbL). É a viewport
do projeto, não painel.

## Testes

266 testes, todos passando (`evidencia-testes.txt`): 12 novos da
rodada 39 (demandas do federado, sem declaração quadro ausência sem
veredito, exemplo fictício As/massa/taxa/quadro conferidos à mão com
recomputação independente, exemplo não aplicado ao modelo, declaração
parcial sem densidade, recusa sem clamp sem alterar em 10 casos,
propagação de demanda com declaração sem mudar a barra,
GUIDs/normas/ausências/proxy, orçamento sem preço, folha EST-07 sem e
com declaração, memória MD/JSON e viewport) + 254 de regressão das
rodadas 20-38, sem alteração em testes antigos. E2E desktop
(`evidencia-screenshot.txt`): zero erro de console, zero rede, zero
bastidor, sem rolagem, planta inteira (SVG 771x701); abas anteriores
intactas e Armadura com 10,91 e 10,55 kN·m, 93,32 kN, P1 escada,
EST-07 e ausências.

## Arquivos

- `armadura.py` — armadura/detalhamento com RT declarado (demanda do
  federado, fonte obrigatória, exemplo fictício separado).
- `pranchas_rodada39.py`, `pranchas/EST-07-armadura-rt-declarado.svg`,
  `memoria-armadura.md`, `memoria-armadura.json`.
- `propriedades.py` (ficha Armadura e detalhamento),
  `gerar_viewport.py`, `index.html`, `gerar_screenshot.mjs` —
  ficha/aba/overlay/E2E novos.
- Base reaproveitada sem retrabalho: módulos das rodadas 20-38 e
  `identidade/`.
- `tests/test_rodada39.py` (+ 20-38), `evidencia-testes.txt`,
  `evidencia-screenshot.txt`, `screenshots/desktop.png`. **Sem push da
  rodada 39** (pacote pronto aguardando aprovação: 87 arquivos de
  texto no mesmo padrão `docs/rodada39-26dez/`, incluindo as 13
  pranchas SVG e as memórias MD/JSON; PNG fica local, conector só
  texto).

## Pronto comercial (estimativa honesta)

Aurion **~62% pronto, falta ~38%** (rodada 38: ~61%): o detalhamento
agora existe como fluxo completo — demanda do modelo, declaração do
RT com fonte, quadro de barras e prancha — mas bitola/As requerido
reais seguem dependendo do RT; faltam cálculo de todos os
projetos/sistemas (outros materiais/vãos, ancoragem/estribos,
fundação com solo real), pranchas executivas completas (detalhes de
dobra, fachadas), IFC em viewer real, SINAPI mensal importado,
merge/check do PR#1, instalação/cobrança, campos RT e validação com
cliente.

## Pendências do dono

- **Check do PR#1:** segue 0 check runs após o push da rodada 38; CI
  não afirmado até aparecer check real.
- **Branding no frontend:** confirmar mapeamento e autorizar
  sobrescrever `frontend/public/branding/` com os SVG aprovados.
- **Nomes Topos/Janus:** seguem abertos.
- **Campos RT/fonte:** bitola/quantidade/comprimento/cobrimento reais
  de escada/rampa/fundação, As requerido, ancoragem/emenda/estribos,
  classe de agressividade, além dos já abertos (seção/material/
  resistência/E/solo, flambagem/ligações, combinações, deslocamento
  admissível, medida de campo e resolução do vão de 700 mm,
  impermeabilização do rodapé, velocidade do local, aparelho/manual
  real, circuito do forno, carga real, bitola/proteção elétrica,
  preço/BDI com fonte e data).
- Push da rodada 39 quando aprovar; P0 restantes do roadmap (check
  PR#1, SINAPI mensal, SBOM) sem pular fila.
- Próximo lógico: pranchas executivas (detalhes de dobra/fachadas) ou
  fundação/solo com RT declarado — decisão do dono na fila.

## Descartado

Merge, push da rodada 39 sem aprovação, clamp de declaração,
bitola/As requerido inventados como tabela de norma, exemplo fictício
aplicado ao modelo ou à prancha, declaração sem fonte,
veredito/conformidade pelo software, ancoragem/estribos afirmados sem
RT, preço sem fonte, espelho de modelo por disciplina, identidade
pessoal no software, bastidor na tela, CI verde sem check,
vídeo/pool/Colab nesta rota, dado real/contato/gasto, edição dos
documentos compartilhados (roadmap/panorama/aprendizado).
