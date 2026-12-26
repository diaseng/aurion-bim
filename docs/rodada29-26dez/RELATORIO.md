# Aurion BIM, rodada 29 de 26/12/2026

Duas entregas: (a) push aprovado do pacote da rodada 28 para o
PR#1 draft, conferido, sem merge; (b) rodada 29 local, sem push —
fundação/estrutura posicionada no federado, próximo lógico que
fecha o envelope por baixo (parede 25 → piso/teto 26 → vãos 27 →
cobertura 28 → fundação; P1 do roadmap: famílias instanciadas no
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

## (a) Push da rodada 28 — conferido, sem merge

- Repo `diaseng/aurion-bim`, PR#1 draft, branch
  `fase0/ci-sem-mascara-glb-gitignore`: head
  `a6d71c1e0bf9c07c0b5614b501354b6cf581a7cb` →
  `df990ae0e88b8747329065126fca82833babcdb2`, arquivos do PR
  129 → 158, commits 9 → 10, `draft=true`, `merged=false`
  (conferido via `pull_request_read` após o push; arquivo
  `docs/rodada28-26dez/cobertura.py` relido nesse SHA, idêntico
  ao local, SHA-256 `c718092a…76267`).
- 29 arquivos UTF-8 em `docs/rodada28-26dez/` (caminho novo, nada
  sobrescrito; identidade já estava em `docs/identidade/` e não
  foi duplicada): 15 módulos Python, `index.html`, `RELATORIO.md`,
  2 evidências, `gerar_screenshot.mjs` e 9 testes (rodadas 20–28).
- Binário que o conector não sobe, nomeado e local:
  `rodada28-26dez/screenshots/desktop.png` (idem PNGs anteriores).
- Check runs do PR#1 antes e depois do push: **0**
  (`get_check_runs`, `total_count: 0`). CI não afirmado; primeiro
  check segue pendência do dono. Registro de sync:
  `workspace/aurion-rodada28-push.muse-github-snapshot-sync.json`
  (staging em `workspace/aurion-rodada28-push/`).

## (b) Rodada 29: fundação/estrutura posicionada no federado

`fundacao.py` sobre `cobertura.modelo_caso_cobertura()` intacto
(um GUID por instância, hospedadas na parede da cozinha ancorada
térreo→cobertura 2,80 m, lote 10×20). Catálogo de famílias
116 → 124: 8 novas de estrutura (sapata isolada, bloco de
fundação, viga baldrame, estaca, tubulão, radier, pilar de
concreto, viga de concreto), todas com dados para todos os
módulos; tipo fora do escopo é recusado. Posiciona e deriva —
não dimensiona, não afirma solo, carga nem material.

Caso fictício rotulado (ambiente 3,60 × 2,40 m; 4 sapatas nos
cantos, lado declarado 0,80 m, altura declarada 0,40 m,
profundidade declarada 1,00 m abaixo do térreo; baldrame no
perímetro, seção declarada 0,20 × 0,40 m; 4 pilares, seção
declarada 0,20 × 0,20 m; 2 vigas no maior lado — premissas do
caso, não norma nem recomendação), conta à mão:

- **Sapatas:** base unitária 0,80² = 0,64 m², total 2,56 m²;
  volume geométrico bruto 4 × 0,64 × 0,40 = 1,024 m³; escavação
  geométrica bruta 4 × 0,64 × 1,00 = 2,56 m³; **cota de fundo**
  0,00 − 1,00 = −1,00 m. Volume é geométrico bruto da medida
  declarada (sem descontar interseções), nunca quantidade de
  concreto especificada.
- **Baldrame:** perímetro 2 × (3,60 + 2,40) = 12,00 m; volume
  geométrico bruto 12,00 × 0,20 × 0,40 = 0,960 m³.
- **Pilares:** altura derivada dos níveis 2,80 m; vãos 3,60 /
  2,40 m; volume geométrico bruto 4 × 0,20 × 0,20 × 2,80 =
  0,448 m³. **Vigas:** 2 × 3,60 = 7,20 m, vão 3,60 m, cota no
  nível cobertura 2,80 m.
- **Norma citada sem tabela:** ABNT NBR 6122 (fundações),
  NBR 6118 (estruturas de concreto), NBR 6120 (ações para
  cálculo), NBR 8681 (ações e segurança) e NBR 15575
  (desempenho), número e assunto; edição vigente, solo, carga e
  limite do RT/geotecnia.
- **Propagação por níveis:** mover cobertura 2,80 → 3,00 m
  recalcula parede líquida (7,11 m², rodada 27), cumeeira
  (3,51 m, rodada 28), altura do pilar (3,00 m, volume 0,480 m³)
  e cota da viga (3,00 m), fundo da sapata intacto (−1,00 m),
  mesmos GUIDs. Mover térreo 0,00 → 0,20 m: fundo −0,80 m,
  pilar 2,60 m.
- **Editar sapata** lado 0,80 → 1,00 m: base 4,00 m², escavação
  4,00 m³, volume 1,60 m³ juntos. **Editar profundidade**
  1,00 → 1,50 m: fundo −1,50 m, escavação 3,84 m³. **Editar o
  ambiente** (piso 3,60 → 4,20 m) reflete no baldrame
  (13,20 m), no vão da viga (4,20 m) e na projeção do telhado
  (5,20 × 3,40 m). Lado/profundidade não positivos ou sapata
  sobreposta à vizinha (lado > metade do menor lado do
  ambiente, 1,20 m) é recusado sem clamp e sem alterar o
  modelo; posição/recuos são campo do RT com certidão.
- **Quantitativo Saturno:** 5 itens (un, m, un, m, m³ geométrico
  bruto); preço só com fonte e data — todos ausentes
  declarados, total parcial/geral e BDI ausentes, nunca zero.
- **Proxy × render:** fundação/estrutura 188 triângulos no
  modelo leve da viewport × 25.500 no render, contados
  separados.
- **Matriz par a par:** 6 pares (fundação×arquitetura,
  arquitetura×fundação por nível, ×orçamento, ×piso-teto pelo
  perímetro, ×cobertura pela viga, ×terreno pelo fundo/solo),
  GUIDs todos no modelo. Lavras na régua intacta e testada
  (10×20 não serve multifamiliar; 12×25 cabe na régua,
  certidão ausência declarada campo RT).

Na viewport, aba **Fundação** clicável sobre a mesma planta
(overlay contido na casa: baldrame tracejado no perímetro da
cozinha, 4 sapatas nos cantos) com ficha própria vinda do
modelo (`propriedades.fichas_fundacao`). Padding das abas
apertado (14 → 9 px) para a 14ª aba caber sem rolagem.

## Screenshot da viewport

`screenshots/desktop.png` (1440×900, SHA-256
`debd944f18d59748b742350d5ead1f6732c502f8b2f2214ea2a7f1b74ff31fd9`,
conferido visualmente): aba Fundação ativa, planta técnica
inteira do lote 10×20 m, overlay de sapatas/baldrame sobre a
cozinha, propriedades "Fundação — estrutura" (sapatas 4 un ·
2,56 m², baldrame 12,00 m, pilares/viga 2,80/3,60 m, cota de
fundo −1,00 m profundidade declarada, solo/carga/
dimensionamento, armadura/concreto/aço e preço ausentes
declarados), Minerva contida, selo anteprojeto/ART-RRT e
atribuição OpenStreetMap (ODbL). É a viewport do projeto, não
painel.

## Testes

113 testes, todos passando (`evidencia-testes.txt`): 15 novos da
rodada 29 (catálogo 124, contas à mão da fundação, um GUID
hospedado com rodadas 26–28 intactas, propagação por nível
cobertura e térreo, edição de sapata/profundidade/ambiente
propagando base/escavação/baldrame/vão, recusa sem clamp sem
alterar o modelo, quantitativo sem preço, ausências e norma
citada sem tabela, escopo, proxy×render, matriz + régua Lavras,
viewport) + 98 de regressão das rodadas 20–28. Alterações em
testes antigos, declaradas: `test_rodada20`, `test_rodada25`,
`test_rodada26`, `test_rodada27` e `test_rodada28` total do
catálogo 116 → 124. E2E desktop (`evidencia-screenshot.txt`):
zero erro de console, zero rede, zero bastidor, sem rolagem,
planta inteira (SVG 766×696); abas anteriores intactas e
Fundação com 2,56 m², 12,00 m, −1,00 m e ausências.

## Arquivos

- `fundacao.py` — fundação/estrutura posicionada no federado.
- `familias.py` (+8 famílias), `propriedades.py`
  (+`fichas_fundacao`), `gerar_viewport.py`, `index.html` — aba
  e overlay novos.
- Base reaproveitada sem retrabalho: `acabamentos.py`, `caso.py`,
  `cobertura.py`, `comum.py`, `cozinha.py`, `disciplinas.py`,
  `esquadrias.py`, `federado.py`, `geo_familias.py`,
  `modulos_par_a_par.py`, `piso_teto.py`, `topos.py`,
  `identidade/`.
- `tests/test_rodada29.py` (+ 20–28), `gerar_screenshot.mjs`,
  `evidencia-testes.txt`, `evidencia-screenshot.txt`,
  `screenshots/desktop.png`. **Sem push da rodada 29** (pacote
  pronto aguardando aprovação: 31 arquivos de texto no mesmo
  padrão `docs/rodada29-26dez/`; PNG fica local, conector só
  texto).

## Pendências do dono

- **Check do PR#1:** segue 0 check runs após o push da rodada 28;
  CI não afirmado até aparecer check real.
- **Branding no frontend:** confirmar mapeamento e autorizar
  sobrescrever `frontend/public/branding/` com os SVG aprovados
  (hoje em `docs/identidade/`).
- **Nomes Topos/Janus:** seguem abertos.
- **Campos RT/fonte:** sondagem/solo, tensão admissível, carga,
  dimensionamento/armadura, fck/concreto/aço, cobrimento,
  profundidade definitiva/lençol, talude/escoramento,
  impermeabilização do baldrame, recalque, posição/recuos e
  certidão, preço/BDI com fonte e data, além dos já abertos
  (parede, piso/teto, esquadrias, cobertura, instalações, solar,
  piscina, flora, MEP, SINAPI mensal importado pelo usuário).
- Push da rodada 29 quando aprovar; P0 restantes do roadmap
  (check PR#1, SINAPI mensal, SBOM) sem pular fila.
- Próximo lógico: disciplina par a par seguinte do roadmap
  (famílias instanciadas no federado) — envelope fechado de
  fundação a cobertura; candidato: laje/forro estrutural ou
  escada interna posicionada sobre o mesmo GUID.

## Descartado

Merge, push da rodada 29 sem aprovação, clamp de sapata/
profundidade, solo/carga/dimensionamento/armadura/material/
preço inventados, tensão admissível ou recalque afirmados,
volume geométrico vendido como concreto especificado, espelho
de modelo por módulo, identidade pessoal no software, bastidor
na tela, CI verde sem check, vídeo/pool/Colab nesta rota, dado
real/contato/gasto, edição dos documentos compartilhados
(roadmap/panorama/aprendizado).
