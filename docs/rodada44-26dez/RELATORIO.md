# Aurion BIM, rodada 44 de 26/12/2026

Duas entregas: (a) push aprovado da rodada 43 para o PR#1 draft,
conferido, sem merge; (b) rodada 44 local, sem push — cálculo RT
de combinações e vãos declarados sobre as 7 ações estruturais do
quadro geral das disciplinas, pranchas EST-11 e CAL-02 e índice
R44 de 22 folhas, no mesmo federado um GUID, lote-base Lavras
10x20. CI não afirmado, sem merge, deploy, contato, gasto ou
dado real. Rota: Muse local; código do produto é sensível e não
foi ao pool nem ao Colab.

Selo em tudo: anteprojeto; executivo só com responsável técnico
habilitado e ART/RRT assinando cada folha, selo RT vazio. Cleber
é projetista, nunca engenheiro ou arquiteto. Software é
ferramenta, o veredito é do profissional habilitado. Identidade
do produto vigente (grafite/aço, Minerva âmbar contida), fora
identidade pessoal Instagram/Cartografia do Passo, tela limpa
sem bastidor.

## (a) Push da rodada 43 — conferido, sem merge

- Repo `diaseng/aurion-bim`, PR#1 draft, branch
  `fase0/ci-sem-mascara-glb-gitignore`: head
  `60a8daa85e59c9ba6eafc127db59a84744adc43c` (rodada 42) ->
  `82f9dab676e13c609e939ac15031426a8ba35585` (rodada 43, 117
  arquivos em `docs/rodada43-26dez/`). Arquivos do PR 1067 ->
  1184, commits 24 -> 25, `draft=true`, `merged=false`, aberto
  (conferido via `pull_request_read` após o push;
  `calculo_disciplinas.py` relido no SHA novo). Ausência remota
  do caminho conferida antes; nada sobrescrito; identidade não
  duplicada.
- Testes locais reconferidos antes do push: rodada 43 320/320.
- Binário que o conector não sobe, nomeado e local:
  `screenshots/desktop.png` da rodada 43.
- Check runs do PR#1 após o push: **0** (total_count 0). CI não
  afirmado; primeiro check segue pendência do dono. Staging em
  `workspace/aurion-rodada43-push/` + registro de sync ao lado.

## (b) Rodada 44: combinações e vãos RT declarados

**`calculo_combinacoes.py`** sobre o federado das rodadas 20-43
intacto. As **7 ações estruturais** do quadro geral da rodada 43
ficam prontas com GUID e folha por linha (momento da viga
18,144 kN·m, faixa de laje 5,04 kN·m/m, normal do pilar
24,08 kN, pressão de contato 36,87 kPa, P1 10,915 / P2
10,547 kN·m, P3 93,322 kN). **Coeficiente de combinação e vão
adicional** não são inventados nem vêm de tabela: declaração do
RT com fonte nomeada. Sem declaração, ausência declarada com
demanda pronta e campo vazio; com declaração, só a aritmética
conferível à mão do declarado: demanda combinada = coeficiente
declarado × demanda do modelo, soma aritmética por unidade
nomeada soma, nunca limite nem veredito; no vão declarado, na
premissa nomeada do RT (viga biapoiada, carga uniforme
declarada), momento = w·L²/8 e reação = w·L/2. **Recusa sem
clamp** sem alterar a declaração anterior em 14 casos (sem
fonte, sem coeficiente nem vão, campo/ação fora do escopo, zero,
negativo, não numérico, booleano, infinito, vão incompleto,
nome repetido, não objeto, vazio). Declaração parcial vale.

**Exemplo fictício separado** (rotulado, não aplicado ao modelo
nem às folhas): viga 1,25 × 18,144 = **22,680 kN·m**; pilar
1,25 × 24,08 = **30,100 kN**; vão fictício de 0,70 m com
w 2,00 kN/m: momento **0,1225 kN·m**, reação **0,700 kN**.
Normas citadas sem tabela: ABNT NBR 8681, 6118, 6122 e 6492.
Quantitativo Saturno: ações/vãos declarados contados, preço
ausente, nunca zero. Matriz par a par: 9 pares, GUIDs todos no
modelo. Proxy 220 triângulos na viewport, 16.000 no render.
Lavras na régua intacta.

**Índice R44** (`indice-combinacoes-rt.csv` + memória MD/JSON):
**22 folhas** (20 da R43 + EST-11/CAL-02), escala 1:20
declarada, revisão R44, estado anteprojeto, executivo
`bloqueado_sem_assinatura_rt_art_rrt`, pendência do RT por folha
e SHA-256 de cada SVG conferido byte a byte em teste.

**Pranchas** (`pranchas_rodada44.py`, A3 paisagem, 1:20
declarada, carimbo Rev. R44, GUIDs do mesmo modelo, selo
anteprojeto e assinatura do RT/ART-RRT vazia): **EST-11**
combinações e vãos com campo vazio de coeficiente/vão; **CAL-02**
quadro de combinações por disciplina (16 linhas do quadro geral
+ soma aritmética combinada por unidade, HID/ELE/ARQ sem
coeficiente inventado). Na viewport, aba **Combinações RT**
sobre a mesma planta com ficha (7 ações, 18,14 kN·m, 93,32 kN,
22 folhas, EST-11/CAL-02, coeficientes/vãos/preço ausentes).
Ressalva honesta repetida: a barra de abas segue rolando na
horizontal e pede agrupamento em rodada de interface; a aba nova
entra rolada, sem quebrar layout.

## Screenshot da viewport

`screenshots/desktop.png` (1440x900, SHA-256
`bf1b784dd09ef3e30421f00392a3458af9c8685a914002cece2de5186c98420e`,
conferido visualmente): aba Combinações RT ativa, planta técnica
inteira do lote 10x20 m, overlay de combinações/vãos sobre a
casa e ficha "Combinações e vãos — RT declarado", Minerva
contida, selo anteprojeto/ART-RRT e atribuição OpenStreetMap
(ODbL). É a viewport do projeto, não painel.

## Testes

335 testes, todos passando (`evidencia-testes.txt`): 15 novos da
rodada 44 (7 ações/demanda do quadro R43, sem declaração
ausência sem veredito, exemplo fictício 22,680/30,100/0,1225/
0,700 conferido à mão e não aplicado, combinada e soma por
unidade sem veredito e parcial valendo, vão declarado momento/
reação à mão, recusa sem clamp sem alterar em 14 casos, índice
R44 22 folhas com hash recomputado e bloqueio executivo, CSV,
GUIDs/normas/ausências/proxy, orçamento sem preço, matriz par a
par, pranchas EST-11/CAL-02 sem e com declaração, memória
MD/JSON, viewport e régua Lavras/selo) + 320 de regressão das
rodadas 20-43, sem alteração em testes antigos. E2E desktop
(`evidencia-screenshot.txt`): zero erro de console, zero rede,
zero bastidor, sem rolagem da página, planta inteira (SVG
771x701); abas anteriores intactas e Combinações RT com 7 ações,
22 folhas, EST-11/CAL-02 e ausências.

## Arquivos

- `calculo_combinacoes.py` — ações do modelo, coeficientes/vãos
  RT declarados, índice R44 com hash.
- `pranchas_rodada44.py`, `pranchas/EST-11-*.svg`,
  `pranchas/CAL-02-*.svg`, `indice-combinacoes-rt.csv`,
  `memoria-combinacoes-rt.md`, `memoria-combinacoes-rt.json`.
- `propriedades.py` (ficha Combinações RT), `gerar_viewport.py`
  (aba/overlay), `index.html`, `gerar_screenshot.mjs` —
  ficha/aba/overlay/E2E novos.
- Base reaproveitada sem retrabalho: módulos das rodadas 20-43
  e `identidade/`.
- `tests/test_rodada44.py` (+ 20-43), `evidencia-testes.txt`,
  `evidencia-screenshot.txt`, `screenshots/desktop.png`. **Sem
  push da rodada 44** (pacote pronto aguardando aprovação: 125
  arquivos de texto no mesmo padrão `docs/rodada44-26dez/`,
  incluindo as 22 pranchas SVG, o índice CSV e as memórias
  MD/JSON; PNG fica local, conector só texto).

## Pronto comercial (estimativa honesta)

Aurion **~67% pronto, falta ~33%** (rodada 43: ~66%): push 43 no
PR e combinações/vãos fecham a aritmética declarada do RT sobre
a demanda das disciplinas, mas executivo segue bloqueado sem RT
assinando; faltam coeficientes/vãos/limites reais declarados,
comercial/real de cada disciplina, cálculo de outros
materiais, IFC em viewer real, SINAPI mensal importado,
merge/check do PR#1, agrupamento da barra de disciplinas,
instalação/cobrança, campos RT e validação com cliente.

**Estimativa para segunda-feira, 28/12/2026** (estimativa, não
compromisso): com aprovação do push da rodada 44 e mais uma
fatia do roadmap (IFC em viewer real ou SINAPI mensal, decisão
do dono), o pronto comercial sobe para **~68%**; sem a fatia
nova, fica em ~67% com o PR atualizado. Check do PR#1 e campos
RT dependem do dono/RT e não entram na estimativa.

## Pendências do dono

- **Check do PR#1:** segue 0 check runs; CI não afirmado até
  aparecer check real. Merge não feito.
- **Branding no frontend** e **nomes Topos/Janus:** abertos.
- **Campos RT/fonte:** coeficientes de combinação, vãos/premissas
  e limites de serviço reais, além dos já abertos (comercial
  HID/ELE, ancoragem/emenda/estribos, aberturas/revestimento,
  dobra/raio/gancho, fundação/solo com sondagem, bitola/As
  requerido, seção/material/resistência, velocidade do local,
  aparelho real, circuito do forno, preço/BDI com fonte e data).
- Push da rodada 44 quando aprovar; P0 restantes do roadmap
  (check PR#1, SINAPI mensal, SBOM) sem pular fila.
- Próximo lógico na fila: IFC em viewer real ou SINAPI mensal
  importado — decisão do dono.

## Descartado

Merge, push da rodada 44 sem aprovação, clamp de declaração,
coeficiente/vão inventado como tabela de norma, soma aritmética
chamada de limite ou suficiência, exemplo fictício aplicado ao
modelo ou às folhas, declaração sem fonte, veredito/conformidade
pelo software, pacote chamado de executivo sem RT/ART-RRT, preço
sem fonte, espelho de modelo por disciplina, identidade pessoal
no software, bastidor na tela, CI verde sem check, pool/Colab
com código do produto, vídeo nesta rota, dado real/contato/
gasto, edição dos documentos compartilhados (roadmap/panorama/
aprendizado).
