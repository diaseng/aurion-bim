# Aurion BIM, rodada 42 de 26/12/2026

Duas entregas: (a) pushes aprovados das rodadas 40 e 41 para o
PR#1 draft, conferidos, sem merge; (b) rodada 42 local, sem push —
cálculo RT consolidado (quadro demanda × declaração +
ancoragem/estribos com RT declarado), prancha EST-10 e índice R42
de 17 folhas, no mesmo federado um GUID, lote-base Lavras 10x20.
CI não afirmado, sem merge, deploy, contato, gasto ou dado real.
Rota: Muse local; código do produto é sensível e não foi ao pool
nem ao Colab.

Selo em tudo: anteprojeto; executivo só com responsável técnico
habilitado e ART/RRT assinando cada folha. Cleber é projetista,
nunca engenheiro ou arquiteto. Software é ferramenta, o veredito é
do profissional habilitado. Identidade do produto vigente
(grafite/aço, Minerva âmbar contida), fora identidade pessoal
Instagram/Cartografia do Passo, tela limpa sem bastidor.

## (a) Pushes das rodadas 40 e 41 — conferidos, sem merge

- Repo `diaseng/aurion-bim`, PR#1 draft, branch
  `fase0/ci-sem-mascara-glb-gitignore`: head
  `bb4c21bdc6fa5a95b5a6df396fb8e1cf003a7085` (rodada 39) ->
  `19f8de269573e5070a40fa5a5ca9b1df292798aa` (rodada 40, 93
  arquivos em `docs/rodada40-26dez/`) ->
  `4cdcb5bae5ed8115b98b4d73f117bfdce87cb3e0` (rodada 41, 101
  arquivos em `docs/rodada41-26dez/`). Arquivos do PR 765 -> 858
  -> 959, commits 21 -> 23, `draft=true`, `merged=false`, aberto
  (conferido via `pull_request_read` após cada push;
  `fundacao_solo.py` e `pranchas_executivas.py` relidos nos SHAs).
  Ausência remota dos dois caminhos conferida antes; nada
  sobrescrito; identidade não duplicada.
- Testes locais reconferidos antes do push: rodada 40 278/278,
  rodada 41 292/292 (classes unittest + funções pytest-style;
  `unittest discover` sozinho subconta, 196).
- Binários que o conector não sobe, nomeados e locais:
  `screenshots/desktop.png` das rodadas 40 e 41.
- Check runs do PR#1 após os pushes: **0**. CI não afirmado;
  primeiro check segue pendência do dono. Staging em
  `workspace/aurion-rodada40-push/` e `aurion-rodada41-push/` +
  registros de sync ao lado.

## (b) Rodada 42: cálculo RT consolidado

**`calculo_rt.py`** sobre o federado das rodadas 20-41 intacto. O
**quadro de demanda** reúne, sem espelho e com GUID por linha, o
que o modelo já calculou: P1 escada momento **10,915 kN·m** (vão
4,20 m), P2 rampa **10,547 kN·m** (vão 3,75 m), P3 fundação
reação total **93,322 kN**, fachadas 10,08/16,80 m² dos níveis.
**Ancoragem, emenda e estribos** não são inventados nem vêm de
tabela: declaração do RT com fonte nomeada, posição a posição
(comprimento de ancoragem, quantidade de barras, bitola/
espaçamento/perímetro do estribo, comprimento do elemento). Sem
declaração, ausência declarada com demanda pronta e campo vazio;
com declaração, só a aritmética conferível à mão do declarado:
ancoragem total = n·lb, quantidade de estribos =
teto(L/s)+1, comprimento = quantidade·perímetro — sem fórmula
normativa nem veredito. **Recusa sem clamp** sem alterar a
declaração anterior em 8 casos (sem fonte, incompleta, campo fora
do escopo, não positivo, não numérico, quantidade fracionária,
espaçamento maior que o elemento, elemento fora do escopo).
Declaração parcial vale.

**Exemplo fictício separado** (rotulado, não aplicado ao modelo
nem à folha): P1 ancoragem 10 × 0,40 = **4,00 m**; estribos
teto(4,20/0,15)+1 = **29**; comprimento 29 × 0,80 = **23,20 m**;
bitola 5 mm fictícia. Armadilha conferida: 4,20/0,15 em float dá
28,000…004 e o teto ingênuo contaria 30 estribos; o cálculo usa
epsilon e bate com a conta à mão. Normas citadas sem tabela:
ABNT NBR 6118, 7480, 6122, 8681 e 6492. Quantitativo Saturno:
comprimentos só com declaração, preço ausente, nunca zero.
Matriz par a par: 6 pares, GUIDs todos no modelo. Proxy 220
triângulos na viewport, 16.000 no render. Lavras na régua
intacta.

**Índice R42** (`indice-calculo-rt.csv` + memória MD/JSON):
**17 folhas** (16 da R41 + EST-10), escala 1:20 declarada,
revisão R42, estado anteprojeto, executivo
`bloqueado_sem_assinatura_rt_art_rrt`, pendência do RT por folha
e SHA-256 de cada SVG conferido byte a byte em teste.

**Prancha** (`pranchas_rodada42.py`, A3 paisagem, 1:20 declarada,
carimbo Rev. R42, GUIDs do mesmo modelo, selo anteprojeto e
assinatura do RT/ART-RRT vazia): **EST-10** quadro de cálculo —
demanda do modelo linha a linha e campo vazio de
ancoragem/emenda/estribo sem declaração. Na viewport, aba
**Cálculo RT** sobre a mesma planta com ficha (P1/P2 momentos,
93,32 kN, 17 folhas, EST-10, ancoragem/estribos/preço ausentes).
A barra de abas passou a rolar na horizontal
(`overflow-x:auto`): a aba nova estourou a largura de 1440 px e o
E2E reprovou por overflow antes da correção — ressalva honesta,
a faixa de disciplinas está cheia e pede agrupamento em rodada
de interface.

## Screenshot da viewport

`screenshots/desktop.png` (1440x900, SHA-256
`44d7772a85455ec8bd3f3b4af65de2b6e2093fe6c4eedb018d1e93487d3abbd0`,
conferido visualmente): aba Cálculo RT ativa, planta técnica
inteira do lote 10x20 m, overlay do quadro sobre a casa e ficha
"Cálculo RT — demanda e ancoragem", Minerva contida, selo
anteprojeto/ART-RRT e atribuição OpenStreetMap (ODbL). É a
viewport do projeto, não painel. A barra de abas aparece rolada
(Arquitetura cortada à esquerda) pelo excesso de disciplinas.

## Testes

306 testes, todos passando (`evidencia-testes.txt`): 14 novos da
rodada 42 (quadro de demanda sem espelho, sem declaração
ausência sem veredito, exemplo fictício 4,00/29/23,20 conferido à
mão e não aplicado, declaração registrada sem veredito com
parcial valendo, recusa sem clamp sem alterar em 8 casos, índice
R42 17 folhas com hash recomputado e bloqueio executivo, CSV,
GUIDs/normas/ausências/proxy, orçamento sem preço, matriz par a
par, folha EST-10 sem e com declaração, memória MD/JSON,
viewport e régua Lavras/selo) + 292 de regressão das rodadas
20-41, sem alteração em testes antigos. E2E desktop
(`evidencia-screenshot.txt`): zero erro de console, zero rede,
zero bastidor, sem rolagem da página, planta inteira (SVG
771x701); abas anteriores intactas e Cálculo RT com 93,32 kN,
17 folhas, EST-10 e ausências.

## Arquivos

- `calculo_rt.py` — quadro de demanda, ancoragem/estribos RT
  declarado, índice R42 com hash.
- `pranchas_rodada42.py`, `pranchas/EST-10-calculo-rt.svg`,
  `indice-calculo-rt.csv`, `memoria-calculo-rt.md`,
  `memoria-calculo-rt.json`.
- `propriedades.py` (ficha Cálculo RT), `gerar_viewport.py`
  (aba/overlay + rolagem da barra de abas), `index.html`,
  `gerar_screenshot.mjs` — ficha/aba/overlay/E2E novos.
- Base reaproveitada sem retrabalho: módulos das rodadas 20-41
  e `identidade/`.
- `tests/test_rodada42.py` (+ 20-41), `evidencia-testes.txt`,
  `evidencia-screenshot.txt`, `screenshots/desktop.png`. **Sem
  push da rodada 42** (pacote pronto aguardando aprovação: 108
  arquivos de texto no mesmo padrão `docs/rodada42-26dez/`,
  incluindo as 17 pranchas SVG, o índice CSV e as memórias
  MD/JSON; PNG fica local, conector só texto).

## Pronto comercial (estimativa honesta)

Aurion **~65% pronto, falta ~35%** (rodada 41: ~64%): pushes
40/41 no PR e o quadro de cálculo fecham demanda × declaração
numa folha só, mas executivo segue bloqueado sem RT assinando;
faltam cálculo de todos os projetos/sistemas (outros
materiais/vãos, distribuição entre sapatas, combinações), IFC em
viewer real, SINAPI mensal importado, merge/check do PR#1,
agrupamento da barra de disciplinas, instalação/cobrança,
campos RT e validação com cliente.

## Pendências do dono

- **Check do PR#1:** segue 0 check runs; CI não afirmado até
  aparecer check real. Merge não feito.
- **Branding no frontend** e **nomes Topos/Janus:** abertos.
- **Campos RT/fonte:** ancoragem/emenda/estribos reais por
  posição, além dos já abertos (aberturas/revestimento,
  dobra/raio/gancho, fundação/solo com sondagem, bitola/As
  requerido, seção/material/resistência, combinações, vão de
  700 mm, velocidade do local, aparelho real, circuito do
  forno, preço/BDI com fonte e data).
- Push da rodada 42 quando aprovar; P0 restantes do roadmap
  (check PR#1, SINAPI mensal, SBOM) sem pular fila.
- Próximo lógico na fila: IFC em viewer real ou SINAPI mensal
  importado — decisão do dono.

## Descartado

Merge, push da rodada 42 sem aprovação, clamp de declaração,
ancoragem/estribo inventados como tabela de norma, exemplo
fictício aplicado ao modelo ou à folha, declaração sem fonte,
veredito/conformidade pelo software, pacote chamado de executivo
sem RT/ART-RRT, preço sem fonte, espelho de modelo por
disciplina, identidade pessoal no software, bastidor na tela,
CI verde sem check, pool/Colab com código do produto, vídeo
nesta rota, dado real/contato/gasto, edição dos documentos
compartilhados (roadmap/panorama/aprendizado).
