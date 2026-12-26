# Aurion BIM, rodada 31 de 26/12/2026

Duas entregas: (a) push aprovado do pacote da rodada 30 para o
PR#1 draft, conferido, sem merge; (b) rodada 31 local, sem push —
escada interna posicionada no federado, próximo indicado da
rodada 30 (parede 25 → piso/teto 26 → vãos 27 → cobertura 28 →
fundação 29 → laje 30 → escada; P1: famílias instanciadas no
federado, módulos escrevendo de volta par a par). CI não afirmado,
sem merge, deploy, contato, gasto ou dado real. Rota: Muse local,
nada em pool ou Colab.

Selo em tudo: anteprojeto; executivo só com responsável técnico
habilitado e ART/RRT. Cleber é projetista, nunca engenheiro ou
arquiteto. Software é ferramenta, o veredito é do profissional
habilitado. Campo sem fonte/RT sai declarado ausente, nunca
presumido. Identidade do produto vigente (grafite/aço, Minerva
âmbar), fora identidade pessoal Instagram/Cartografia do Passo,
tela limpa sem bastidor.

## (a) Push da rodada 30 — conferido, sem merge

- Repo `diaseng/aurion-bim`, PR#1 draft, branch
  `fase0/ci-sem-mascara-glb-gitignore`: head
  `f3663e647225190e35e7c0a72d93c972d90d1bf6` →
  `072b1b8466c5473097c6500617794f40672c14d9`, arquivos do PR
  189 → 222, commits 11 → 12, `draft=true`, `merged=false`
  (conferido via `pull_request_read` após o push; arquivo
  `docs/rodada30-26dez/laje.py` relido nesse SHA, blob
  `02012c9a…` idêntico ao local).
- 33 arquivos UTF-8 em `docs/rodada30-26dez/` (caminho novo,
  conferida a ausência remota antes do push, nada sobrescrito;
  identidade já estava em `docs/identidade/` e não foi
  duplicada): 17 módulos Python, `index.html`, `RELATORIO.md`,
  2 evidências, `gerar_screenshot.mjs` e 11 testes (rodadas
  20–30).
- Binário que o conector não sobe, nomeado e local:
  `rodada30-26dez/screenshots/desktop.png` (idem PNGs anteriores).
- Check runs do PR#1 antes e depois do push: **0**
  (`get_check_runs`, `total_count: 0`). CI não afirmado; primeiro
  check segue pendência do dono. Registro de sync:
  `workspace/aurion-rodada30-push.muse-github-snapshot-sync.json`
  (staging em `workspace/aurion-rodada30-push/`).

## (b) Rodada 31: escada interna posicionada no federado

`escada.py` sobre `laje.modelo_caso_laje()` intacto (um GUID por
instância, hospedadas na parede da cozinha ancorada
térreo→cobertura 2,80 m, lote 10×20). Catálogo de famílias
132 → 140: 8 novas de circulação (escada interna reta/L/U,
caracol, degrau, patamar, corrimão, guarda-corpo), todas com
dados para todos os módulos; tipo fora do escopo é recusado.
Posiciona e deriva — não afirma conformidade, carga nem material.

Caso fictício rotulado (lance reto entre térreo e cobertura;
espelho alvo declarado 0,175 m, pisada declarada 0,28 m, largura
de lance declarada 0,90 m — premissas do caso, não norma nem
recomendação), conta à mão:

- **Escada:** desnível 2,80 − 0,00 = 2,80 m; espelhos
  teto(2,80 / 0,175) = 16, espelho derivado 2,80 / 16 =
  0,175 m; **degraus** 16 − 1 = 15 un; **projeção horizontal**
  15 × 0,28 = 4,20 m; **área de projeção** 4,20 × 0,90 =
  3,78 m² (cabe no lote-base 10×20; posição no lote é campo
  do RT, não afirmada).
- **Relação e inclinação (aritmética, não conformidade):**
  2e + p = 2 × 0,175 + 0,28 = 0,63 m; inclinação
  atan(0,175 / 0,28) = 32,0°. Limite e conformidade são do RT.
- **Corrimão e guarda:** comprimento inclinado derivado
  √(4,20² + 2,80²) = 5,048 m cada, 1 lado declarado; altura,
  continuidade e resistência ausência declarada.
- **Norma citada sem tabela:** ABNT NBR 9050 (acessibilidade),
  NBR 9077 (saídas de emergência), NBR 15575 (desempenho),
  NBR 6120 (ações) e NBR 6118 (estruturas de concreto, se o
  material for concreto), número e assunto; edição vigente,
  limite e rota do RT.
- **Propagação por níveis:** mover cobertura 2,80 → 3,00 m
  recalcula laje (topo 3,00 m, rodada 30) e escada (desnível
  3,00 m, 18 espelhos, 17 degraus, espelho derivado 0,1667 m,
  projeção 4,76 m, área 4,284 m²), mesmos GUIDs. Mover térreo
  0,00 → 0,20 m: desnível 2,60 m, 15 espelhos, 14 degraus,
  projeção 3,92 m; topo da laje intacto no nível cobertura.
- **Editar pisada** 0,28 → 0,25 m: projeção 3,75 m, área
  3,375 m², 2e + p = 0,60 m juntos. **Editar espelho alvo**
  0,175 → 0,20 m: 14 espelhos, 13 degraus, projeção 3,64 m;
  **editar largura** para 1,00 m: área 3,64 m². Medida não
  positiva, projeção maior que o fundo do lote-base (20 m),
  largura maior que a frente (10 m) ou espelho alvo que não
  forma lance é recusado sem clamp e sem alterar o modelo;
  traçado e posição são decisão do RT.
- **Quantitativo Saturno:** 4 itens (degraus un, projeção m²,
  corrimão m, guarda m); preço só com fonte e data — todos
  ausentes declarados, total parcial/geral e BDI ausentes,
  nunca zero.
- **Proxy × render:** lance/degraus/corrimão/guarda 476
  triângulos no modelo leve da viewport × 30.000 no render,
  contados separados.
- **Matriz par a par:** 6 pares (escada×arquitetura,
  arquitetura×escada por nível, ×orçamento, ×laje pela chegada
  no nível cobertura, ×fundação pela partida no térreo,
  ×cobertura pela cota de chegada), GUIDs todos no modelo.
  Lavras na régua intacta e testada (10×20 não serve
  multifamiliar; 12×25 cabe na régua, certidão ausência
  declarada campo RT).

Na viewport, aba **Escada** clicável sobre a mesma planta
(overlay contido na casa: lance reto com degraus e seta de
subida) com ficha própria vinda do modelo
(`propriedades.fichas_escada`). Padding das abas apertado
(7 → 5 px, sem quebra) para a 16ª aba caber sem rolagem;
espelho derivado exibido com 3 casas (0,175 m).

## Screenshot da viewport

`screenshots/desktop.png` (1440×900, SHA-256
`7fdb4e74747f5ce82208535a8a0ef050c368bd8df59c2763314bc677e74d3620`,
conferido visualmente): aba Escada ativa, planta técnica inteira
do lote 10×20 m, overlay do lance com degraus na casa,
propriedades "Escada interna — circulação" (desnível 2,80 m ·
16 espelhos, 15 un · 0,175 m, projeção 4,20 m · 3,78 m²,
pisada/largura 0,28/0,90 m, conformidade/corrimão/guarda,
carga/estrutura/abertura na laje e preço ausentes declarados),
Minerva contida, selo anteprojeto/ART-RRT e atribuição
OpenStreetMap (ODbL). É a viewport do projeto, não painel.

## Testes

145 testes, todos passando (`evidencia-testes.txt`): 16 novos da
rodada 31 (catálogo 140, contas à mão da escada e de
corrimão/guarda, um GUID hospedado com rodada 30 intacta,
propagação por nível cobertura e térreo, edição de
pisada/espelho/largura propagando degraus/projeção/área, recusa
sem clamp sem alterar o modelo, quantitativo sem preço,
ausências e norma citada sem tabela, escopo, proxy×render,
matriz + régua Lavras, viewport, identidade vigente) + 129 de
regressão das rodadas 20–30. Alterações em testes antigos,
declaradas: `test_rodada20`, `test_rodada25`, `test_rodada26`,
`test_rodada27`, `test_rodada28`, `test_rodada29` e
`test_rodada30` total do catálogo 132 → 140. E2E desktop
(`evidencia-screenshot.txt`): zero erro de console, zero rede,
zero bastidor, sem rolagem, planta inteira (SVG 766×696); abas
anteriores intactas e Escada com 15 un, 4,20 m, 3,78 m² e
ausências.

## Arquivos

- `escada.py` — escada interna posicionada no federado.
- `familias.py` (+8 famílias), `propriedades.py`
  (+`fichas_escada`), `gerar_viewport.py`, `index.html` — aba e
  overlay novos.
- Base reaproveitada sem retrabalho: `acabamentos.py`, `caso.py`,
  `cobertura.py`, `comum.py`, `cozinha.py`, `disciplinas.py`,
  `esquadrias.py`, `federado.py`, `fundacao.py`,
  `geo_familias.py`, `laje.py`, `modulos_par_a_par.py`,
  `piso_teto.py`, `topos.py`, `identidade/`.
- `tests/test_rodada31.py` (+ 20–30), `gerar_screenshot.mjs`,
  `evidencia-testes.txt`, `evidencia-screenshot.txt`,
  `screenshots/desktop.png`. **Sem push da rodada 31** (pacote
  pronto aguardando aprovação: 35 arquivos de texto no mesmo
  padrão `docs/rodada31-26dez/`; PNG fica local, conector só
  texto).

## Pendências do dono

- **Check do PR#1:** segue 0 check runs após o push da rodada 30;
  CI não afirmado até aparecer check real.
- **Branding no frontend:** confirmar mapeamento e autorizar
  sobrescrever `frontend/public/branding/` com os SVG aprovados
  (hoje em `docs/identidade/`).
- **Nomes Topos/Janus:** seguem abertos.
- **Campos RT/fonte:** conformidade de espelho/pisada/largura,
  corrimão/guarda (altura, continuidade, resistência), carga e
  estrutura do lance, material, abertura na laje e pé-direito
  sobre os degraus, rota de fuga/incêndio, acessibilidade,
  posição/recuos e certidão, preço/BDI com fonte e data, além
  dos já abertos (parede, piso/teto, esquadrias, cobertura,
  fundação/geotecnia, laje, instalações, solar, piscina, flora,
  MEP, SINAPI mensal importado pelo usuário).
- Push da rodada 31 quando aprovar; P0 restantes do roadmap
  (check PR#1, SINAPI mensal, SBOM) sem pular fila.
- Próximo lógico: disciplina par a par seguinte do roadmap
  (famílias instanciadas no federado) — envelope e circulação
  fechados de fundação a cobertura; candidato: rampa/
  acessibilidade ou abertura da laje sobre o lance, no mesmo
  GUID.

## Descartado

Merge, push da rodada 31 sem aprovação, clamp de
pisada/largura/espelho, conformidade/carga/material/preço
inventados, abertura na laje ou pé-direito afirmados, relação
2e + p vendida como conformidade, espelho de modelo por módulo,
identidade pessoal no software, bastidor na tela, CI verde sem
check, vídeo/pool/Colab nesta rota, dado real/contato/gasto,
edição dos documentos compartilhados (roadmap/panorama/
aprendizado).
