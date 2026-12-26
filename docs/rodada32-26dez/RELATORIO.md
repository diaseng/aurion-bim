# Aurion BIM, rodada 32 de 26/12/2026

Duas entregas: (a) push aprovado do pacote da rodada 31 para o
PR#1 draft, conferido, sem merge; (b) rodada 32 local, sem push —
rampa de acesso/acessibilidade posicionada no federado, próximo
indicado da rodada 31 (parede 25 → piso/teto 26 → vãos 27 →
cobertura 28 → fundação 29 → laje 30 → escada 31 → rampa; P1:
famílias instanciadas no federado, módulos escrevendo de volta
par a par). CI não afirmado, sem merge, deploy, contato, gasto
ou dado real. Rota: Muse local, nada em pool ou Colab.

Selo em tudo: anteprojeto; executivo só com responsável técnico
habilitado e ART/RRT. Cleber é projetista, nunca engenheiro ou
arquiteto. Software é ferramenta, o veredito é do profissional
habilitado. Campo sem fonte/RT sai declarado ausente, nunca
presumido. Identidade do produto vigente (grafite/aço, Minerva
âmbar), fora identidade pessoal Instagram/Cartografia do Passo,
tela limpa sem bastidor.

## (a) Push da rodada 31 — conferido, sem merge

- Repo `diaseng/aurion-bim`, PR#1 draft, branch
  `fase0/ci-sem-mascara-glb-gitignore`: head
  `072b1b8466c5473097c6500617794f40672c14d9` →
  `e3717afd952aee2d061c4576530c755a8c19c12d`, arquivos do PR
  222 → 257, commits 12 → 13, `draft=true`, `merged=false`
  (conferido via `pull_request_read` após o push; arquivo
  `docs/rodada31-26dez/escada.py` relido nesse SHA, blob
  `5c254988…` idêntico ao local).
- 35 arquivos UTF-8 em `docs/rodada31-26dez/` (caminho novo,
  conferida a ausência remota antes do push, nada sobrescrito;
  identidade já estava em `docs/identidade/` e não foi
  duplicada): 18 módulos Python, `index.html`, `RELATORIO.md`,
  2 evidências, `gerar_screenshot.mjs` e 12 testes (rodadas
  20–31).
- Binário que o conector não sobe, nomeado e local:
  `rodada31-26dez/screenshots/desktop.png` (idem PNGs anteriores).
- Check runs do PR#1 antes e depois do push: **0**
  (`get_check_runs`, `total_count: 0`). CI não afirmado; primeiro
  check segue pendência do dono. Registro de sync:
  `workspace/aurion-rodada31-push.muse-github-snapshot-sync.json`
  (staging em `workspace/aurion-rodada31-push/`).

## (b) Rodada 32: rampa de acesso/acessibilidade no federado

`rampa.py` sobre `escada.modelo_caso_escada()` intacto (um GUID
por instância, hospedadas na parede da cozinha ancorada
térreo→cobertura 2,80 m, lote 10×20). Catálogo de famílias
140 → 148: 8 novas de circulação (rampa reta/L/U, patamar,
corrimão, guarda-corpo, piso tátil alerta e direcional), todas
com dados para todos os módulos; tipo fora do escopo é recusado.
Posiciona e deriva — não afirma conformidade, carga nem material.

Caso fictício rotulado (rampa reta de acesso ao térreo; partida
declarada −0,60 m, chegada no nível térreo 0,00 m; inclinação
declarada 8%, largura declarada 1,20 m, subida alvo por lance
declarada 0,30 m, patamar declarado 1,20 m — premissas do caso,
não norma nem recomendação), conta à mão:

- **Rampa:** desnível 0,00 − (−0,60) = 0,60 m; projeção dos
  lances 0,60 / 0,08 = 7,50 m; **lances** teto(0,60 / 0,30) = 2
  (projeção 3,75 m e subida 0,30 m por lance); **patamar
  intermediário** 1 × 1,20 m; **desenvolvimento horizontal**
  7,50 + 1,20 = 8,70 m; **área de projeção** 8,70 × 1,20 =
  10,44 m² (cabe no lote-base 10×20; posição no lote é campo
  do RT, não afirmada).
- **Corrimão e guarda:** comprimento inclinado derivado
  √(7,50² + 0,60²) = 7,524 m; com o patamar, 2 lados declarados:
  2 × (7,524 + 1,20) = 17,448 m cada; altura, continuidade e
  resistência ausência declarada. Piso tátil direcional no
  desenvolvimento: 8,70 m; posição e padrão ausência declarada.
- **Norma citada sem tabela:** ABNT NBR 9050 (acessibilidade),
  NBR 16537 (sinalização tátil no piso), NBR 15575 (desempenho),
  NBR 6120 (ações) e NBR 6118 (estruturas de concreto, se o
  material for concreto), número e assunto; edição vigente,
  limite e rota do RT.
- **Propagação por níveis:** mover térreo 0,00 → 0,20 m recalcula
  a rampa (desnível 0,80 m, projeção 10,00 m, 3 lances,
  2 patamares, desenvolvimento 12,40 m, área 14,88 m²), mesmos
  GUIDs. Mover cobertura 2,80 → 3,00 m propaga parede/laje/
  escada (desnível da escada 3,00 m) e não altera o desnível da
  rampa (chegada no térreo; desenvolvimento segue 8,70 m).
- **Editar inclinação** 8% → 10%: projeção 6,00 m,
  desenvolvimento 7,20 m, área 8,64 m² juntos. **Editar subida
  alvo** 0,30 → 0,20 m: 3 lances, 2 patamares, desenvolvimento
  9,90 m, área 11,88 m²; **editar largura** para 1,50 m: área
  14,85 m². Medida não positiva, desenvolvimento maior que o
  fundo do lote-base (20 m, ex. inclinação 2% → 30 m), largura
  maior que a frente (10 m), partida na cota de chegada ou
  inclinação que não forma lance é recusado sem clamp e sem
  alterar o modelo; traçado e posição são decisão do RT.
- **Quantitativo Saturno:** 5 itens (rampa m², patamar un,
  corrimão m, guarda m, piso tátil m); preço só com fonte e
  data — todos ausentes declarados, total parcial/geral e BDI
  ausentes, nunca zero.
- **Proxy × render:** lances/patamar/corrimão/guarda/piso tátil
  510 triângulos no modelo leve da viewport × 33.000 no render,
  contados separados.
- **Matriz par a par:** 6 pares (rampa×arquitetura,
  arquitetura×rampa pelo nível térreo, ×orçamento, ×escada pela
  chegada junto à partida da escada interna, ×fundação pelo
  apoio, ×terreno pela cota de partida), GUIDs todos no modelo.
  Lavras na régua intacta e testada (10×20 não serve
  multifamiliar; 12×25 cabe na régua, certidão ausência
  declarada campo RT).

Na viewport, aba **Rampa** clicável sobre a mesma planta
(overlay contido no lote: dois lances, patamar e seta de subida
com linha tátil tracejada) com ficha própria vinda do modelo
(`propriedades.fichas_rampa`). Padding das abas apertado
(5 → 4 px, sem quebra) para a 17ª aba caber sem rolagem.

## Screenshot da viewport

`screenshots/desktop.png` (1440×900, SHA-256
`069f910b2837bdaf6ec912c2610d13c4731f6489ea25a750b1c224696f7cdc9b`,
conferido visualmente): aba Rampa ativa, planta técnica inteira
do lote 10×20 m, overlay dos lances com patamar junto à casa,
propriedades "Rampa de acesso — acessibilidade" (desnível
0,60 m · 2 lances, desenvolvimento 8,70 m · 10,44 m²,
inclinação/largura declaradas 8%/1,20 m, patamar 1 un · 1,20 m,
conformidade/corrimão/guarda, piso tátil/carga/rota e preço
ausentes declarados), Minerva contida, selo anteprojeto/ART-RRT
e atribuição OpenStreetMap (ODbL). É a viewport do projeto, não
painel.

## Testes

161 testes, todos passando (`evidencia-testes.txt`): 16 novos da
rodada 32 (catálogo 148, contas à mão da rampa e de
corrimão/guarda/piso tátil, um GUID hospedado com rodada 31
intacta, propagação por nível térreo e independência da
cobertura, edição de inclinação/subida/largura propagando
lances/desenvolvimento/área, recusa sem clamp sem alterar o
modelo, quantitativo sem preço, ausências e norma citada sem
tabela, escopo, proxy×render, matriz + régua Lavras, viewport,
identidade vigente) + 145 de regressão das rodadas 20–31.
Alterações em testes antigos, declaradas: `test_rodada20`,
`test_rodada25`, `test_rodada26`, `test_rodada27`,
`test_rodada28`, `test_rodada29`, `test_rodada30` e
`test_rodada31` total do catálogo 140 → 148. E2E desktop
(`evidencia-screenshot.txt`): zero erro de console, zero rede,
zero bastidor, sem rolagem, planta inteira (SVG 766×696); abas
anteriores intactas e Rampa com 2 lances, 8,70 m, 10,44 m² e
ausências.

## Arquivos

- `rampa.py` — rampa de acesso/acessibilidade no federado.
- `familias.py` (+8 famílias), `propriedades.py`
  (+`fichas_rampa`), `gerar_viewport.py`, `index.html` — aba e
  overlay novos.
- Base reaproveitada sem retrabalho: `acabamentos.py`, `caso.py`,
  `cobertura.py`, `comum.py`, `cozinha.py`, `disciplinas.py`,
  `escada.py`, `esquadrias.py`, `federado.py`, `fundacao.py`,
  `geo_familias.py`, `laje.py`, `modulos_par_a_par.py`,
  `piso_teto.py`, `topos.py`, `identidade/`.
- `tests/test_rodada32.py` (+ 20–31), `gerar_screenshot.mjs`,
  `evidencia-testes.txt`, `evidencia-screenshot.txt`,
  `screenshots/desktop.png`. **Sem push da rodada 32** (pacote
  pronto aguardando aprovação: 37 arquivos de texto no mesmo
  padrão `docs/rodada32-26dez/`; PNG fica local, conector só
  texto).

## Pendências do dono

- **Check do PR#1:** segue 0 check runs após o push da rodada 31;
  CI não afirmado até aparecer check real.
- **Branding no frontend:** confirmar mapeamento e autorizar
  sobrescrever `frontend/public/branding/` com os SVG aprovados
  (hoje em `docs/identidade/`).
- **Nomes Topos/Janus:** seguem abertos.
- **Campos RT/fonte:** conformidade de inclinação/largura/
  patamar, corrimão/guarda (altura, continuidade, resistência),
  piso tátil (posição e padrão), carga e estrutura da rampa,
  material, rota acessível completa, posição/recuos e certidão,
  preço/BDI com fonte e data, além dos já abertos (parede,
  piso/teto, esquadrias, cobertura, fundação/geotecnia, laje,
  escada, instalações, solar, piscina, flora, MEP, SINAPI
  mensal importado pelo usuário).
- Push da rodada 32 quando aprovar; P0 restantes do roadmap
  (check PR#1, SINAPI mensal, SBOM) sem pular fila.
- Próximo lógico: disciplina par a par seguinte do roadmap
  (famílias instanciadas no federado) — envelope, circulação
  interna e acesso fechados; candidato: abertura da laje sobre
  o lance da escada ou porta de entrada acessível, no mesmo GUID.

## Descartado

Merge, push da rodada 32 sem aprovação, clamp de
inclinação/largura/patamar, conformidade/carga/material/preço
inventados, rota acessível completa afirmada, inclinação do caso
vendida como limite de norma, espelho de modelo por módulo,
identidade pessoal no software, bastidor na tela, CI verde sem
check, vídeo/pool/Colab nesta rota, dado real/contato/gasto,
edição dos documentos compartilhados (roadmap/panorama/
aprendizado).
