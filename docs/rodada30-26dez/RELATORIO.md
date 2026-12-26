# Aurion BIM, rodada 30 de 26/12/2026

Duas entregas: (a) push aprovado do pacote da rodada 29 para o
PR#1 draft, conferido, sem merge; (b) rodada 30 local, sem push —
laje/forro estrutural posicionada no federado, próximo lógico do
roadmap após a fundação (parede 25 → piso/teto 26 → vãos 27 →
cobertura 28 → fundação 29 → laje; P1: famílias instanciadas no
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

## (a) Push da rodada 29 — conferido, sem merge

- Repo `diaseng/aurion-bim`, PR#1 draft, branch
  `fase0/ci-sem-mascara-glb-gitignore`: head
  `df990ae0e88b8747329065126fca82833babcdb2` →
  `f3663e647225190e35e7c0a72d93c972d90d1bf6`, arquivos do PR
  158 → 189, commits 10 → 11, `draft=true`, `merged=false`
  (conferido via `pull_request_read` após o push; arquivo
  `docs/rodada29-26dez/fundacao.py` relido nesse SHA, idêntico
  ao local, SHA-256 `0894f248…cab1`).
- 31 arquivos UTF-8 em `docs/rodada29-26dez/` (caminho novo,
  conferida a ausência remota antes do push, nada sobrescrito;
  identidade já estava em `docs/identidade/` e não foi
  duplicada): 16 módulos Python, `index.html`, `RELATORIO.md`,
  2 evidências, `gerar_screenshot.mjs` e 10 testes (rodadas
  20–29).
- Binário que o conector não sobe, nomeado e local:
  `rodada29-26dez/screenshots/desktop.png` (idem PNGs anteriores).
- Check runs do PR#1 antes e depois do push: **0**
  (`get_check_runs`, `total_count: 0`). CI não afirmado; primeiro
  check segue pendência do dono. Registro de sync:
  `workspace/aurion-rodada29-push.muse-github-snapshot-sync.json`
  (staging em `workspace/aurion-rodada29-push/`).

## (b) Rodada 30: laje/forro estrutural posicionada no federado

`laje.py` sobre `fundacao.modelo_caso_fundacao()` intacto (um
GUID por instância, hospedadas na parede da cozinha ancorada
térreo→cobertura 2,80 m, lote 10×20). Catálogo de famílias
124 → 132: 8 novas de laje (maciça, treliçada, vigota
pré-fabricada, alveolar, nervurada, steel deck, abertura/shaft,
escoramento), todas com dados para todos os módulos; tipo fora
do escopo é recusado. Posiciona e deriva — não dimensiona, não
afirma carga nem material.

Caso fictício rotulado (ambiente 3,60 × 2,40 m; laje treliçada,
espessura declarada 0,12 m, topo no nível cobertura; vigotas no
menor vão, espaçamento declarado 0,40 m; escoramento em malha
declarada 1,20 × 1,20 m — premissas do caso, não norma nem
recomendação), conta à mão:

- **Laje:** área 3,60 × 2,40 = 8,64 m²; perímetro de apoio
  12,00 m; vãos 3,60 / 2,40 m; volume geométrico bruto
  8,64 × 0,12 = 1,037 m³ (sem descontar vigotas/enchimento,
  nunca concreto especificado); **cota de topo** 2,80 m, **cota
  de fundo** 2,80 − 0,12 = 2,68 m.
- **Folga laje–forro:** face do forro 2,80 − 0,15 (rebaixo
  declarado, rodada 26) = 2,65 m; folga 2,68 − 2,65 = 0,03 m,
  derivada dos dois modelos, conflito acusado sem clamp.
- **Vigotas:** 3,60 / 0,40 = 9 faixas de 2,40 m, total 21,60 m,
  espaçamento derivado 0,40 m. **Escoramento:** malha 1,20 m →
  (3+1) × (2+1) = 12 escoras, altura derivada dos níveis
  2,80 m.
- **Norma citada sem tabela:** ABNT NBR 6118 (estruturas de
  concreto), NBR 14859 (lajes pré-fabricadas), NBR 15696 (fôrmas
  e escoramentos), NBR 6120 (ações), NBR 8681 (ações e
  segurança) e NBR 15575 (desempenho), número e assunto; edição
  vigente, carga e limite do RT.
- **Propagação por níveis:** mover cobertura 2,80 → 3,00 m
  recalcula parede líquida (7,11 m², rodada 27), cumeeira
  (3,51 m, rodada 28), pilar/viga (3,00 m, rodada 29) e laje
  (topo 3,00 m, fundo 2,88 m, folga intacta 0,03 m, escoras
  3,00 m), mesmos GUIDs. Mover térreo 0,00 → 0,20 m: fundo da
  sapata −0,80 m, laje intacta no nível cobertura.
- **Editar espessura** 0,12 → 0,10 m: fundo 2,70 m, folga
  0,05 m, volume 0,864 m³ juntos. **Editar espaçamento**
  0,40 → 0,45 m: 8 vigotas, 19,20 m; 0,50 m: 8 faixas com
  espaçamento derivado 0,45 m declarado (teto aritmético, sem
  clamp). **Editar o ambiente** (piso 3,60 → 4,20 m) reflete na
  área (10,08 m²), perímetro (13,20 m), vigotas (11, 26,40 m),
  escoras (15) e baldrame (13,20 m). Espessura que conflita com
  o forro (> 0,15 m), espaçamento maior que o maior lado ou
  medida não positiva é recusado sem clamp e sem alterar o
  modelo; ajustar forro/espessura é decisão do RT.
- **Quantitativo Saturno:** 4 itens (m², un, un, m³ geométrico
  bruto); preço só com fonte e data — todos ausentes
  declarados, total parcial/geral e BDI ausentes, nunca zero.
- **Proxy × render:** laje/vigotas/escoramento 206 triângulos no
  modelo leve da viewport × 28.500 no render, contados
  separados.
- **Matriz par a par:** 6 pares (laje×arquitetura,
  arquitetura×laje por nível, ×orçamento, ×piso-teto pela folga
  do forro, ×fundação pelo apoio nas vigas, ×cobertura pelo
  topo), GUIDs todos no modelo. Lavras na régua intacta e
  testada (10×20 não serve multifamiliar; 12×25 cabe na régua,
  certidão ausência declarada campo RT).

Na viewport, aba **Laje** clicável sobre a mesma planta (overlay
contido na casa: laje treliçada com vigotas sobre a cozinha) com
ficha própria vinda do modelo (`propriedades.fichas_laje`).
Padding das abas apertado (9 → 7 px) para a 15ª aba caber sem
rolagem.

## Screenshot da viewport

`screenshots/desktop.png` (1440×900, SHA-256
`8b2fa47a944b1fe94e3e7deabf4e444cdb3763c07bf98ee6e36e3832710d872b`,
conferido visualmente): aba Laje ativa, planta técnica inteira
do lote 10×20 m, overlay de vigotas sobre a cozinha,
propriedades "Laje — estrutura" (área 8,64 m² · espessura
0,12 m, vigotas 9 un · 21,60 m, cotas 2,80/2,68 m, folga
0,03 m · 12 escoras, carga/dimensionamento/flecha, armadura/
concreto/aço e preço ausentes declarados), Minerva contida,
selo anteprojeto/ART-RRT e atribuição OpenStreetMap (ODbL). É a
viewport do projeto, não painel.

## Testes

129 testes, todos passando (`evidencia-testes.txt`): 16 novos da
rodada 30 (catálogo 132, contas à mão da laje, vigotas e
escoramento, um GUID hospedado com rodadas 26–29 intactas,
propagação por nível cobertura e térreo, edição de
espessura/espaçamento/ambiente propagando fundo/folga/vigotas,
recusa sem clamp sem alterar o modelo, quantitativo sem preço,
ausências e norma citada sem tabela, escopo, proxy×render,
matriz + régua Lavras, viewport) + 113 de regressão das rodadas
20–29. Alterações em testes antigos, declaradas: `test_rodada20`,
`test_rodada25`, `test_rodada26`, `test_rodada27`, `test_rodada28`
e `test_rodada29` total do catálogo 124 → 132. E2E desktop
(`evidencia-screenshot.txt`): zero erro de console, zero rede,
zero bastidor, sem rolagem, planta inteira (SVG 766×696); abas
anteriores intactas e Laje com 8,64 m², 9 un, 2,68 m e
ausências.

## Arquivos

- `laje.py` — laje/forro estrutural posicionada no federado.
- `familias.py` (+8 famílias), `propriedades.py`
  (+`fichas_laje`), `gerar_viewport.py`, `index.html` — aba e
  overlay novos.
- Base reaproveitada sem retrabalho: `acabamentos.py`, `caso.py`,
  `cobertura.py`, `comum.py`, `cozinha.py`, `disciplinas.py`,
  `esquadrias.py`, `federado.py`, `fundacao.py`,
  `geo_familias.py`, `modulos_par_a_par.py`, `piso_teto.py`,
  `topos.py`, `identidade/`.
- `tests/test_rodada30.py` (+ 20–29), `gerar_screenshot.mjs`,
  `evidencia-testes.txt`, `evidencia-screenshot.txt`,
  `screenshots/desktop.png`. **Sem push da rodada 30** (pacote
  pronto aguardando aprovação: 33 arquivos de texto no mesmo
  padrão `docs/rodada30-26dez/`; PNG fica local, conector só
  texto).

## Pendências do dono

- **Check do PR#1:** segue 0 check runs após o push da rodada 29;
  CI não afirmado até aparecer check real.
- **Branding no frontend:** confirmar mapeamento e autorizar
  sobrescrever `frontend/public/branding/` com os SVG aprovados
  (hoje em `docs/identidade/`).
- **Nomes Topos/Janus:** seguem abertos.
- **Campos RT/fonte:** carga/uso, dimensionamento/armadura,
  fck/concreto/aço, flecha/contraflecha, apoio/engaste, capa e
  enchimento, escoramento (segurança, prazo de desforma),
  impermeabilização, posição/recuos e certidão, preço/BDI com
  fonte e data, além dos já abertos (parede, piso/teto,
  esquadrias, cobertura, fundação/geotecnia, instalações, solar,
  piscina, flora, MEP, SINAPI mensal importado pelo usuário).
- Push da rodada 30 quando aprovar; P0 restantes do roadmap
  (check PR#1, SINAPI mensal, SBOM) sem pular fila.
- Próximo lógico: disciplina par a par seguinte do roadmap
  (famílias instanciadas no federado) — envelope fechado de
  fundação a cobertura com laje; candidato: escada interna
  posicionada sobre o mesmo GUID.

## Descartado

Merge, push da rodada 30 sem aprovação, clamp de
espessura/espaçamento, carga/dimensionamento/armadura/flecha/
material/preço inventados, apoio ou desforma afirmados, volume
geométrico vendido como concreto especificado, espelho de modelo
por módulo, identidade pessoal no software, bastidor na tela, CI
verde sem check, vídeo/pool/Colab nesta rota, dado
real/contato/gasto, edição dos documentos compartilhados
(roadmap/panorama/aprendizado).
