# Aurion BIM, rodada 27 de 26/12/2026

Duas entregas: (a) push aprovado do pacote da rodada 26 para o
PR#1 draft, conferido, sem merge; (b) rodada 27 local, sem push —
esquadrias (porta e janela) no federado, próximo lógico depois de
acabamentos de parede (25) e piso/teto (26): os vãos que atravessam
a parede e o ambiente já modelados (P1 do roadmap: famílias
instanciadas no federado, módulos escrevendo de volta par a par).
CI não afirmado, sem merge, deploy, contato, gasto ou dado real.
Rota: Muse local, nada em pool ou Colab.

Selo em tudo: anteprojeto; executivo só com responsável técnico
habilitado e ART/RRT. Cleber é projetista, nunca engenheiro ou
arquiteto. Software é ferramenta, o veredito é do profissional
habilitado. Campo sem fonte/RT sai declarado ausente, nunca
presumido. Identidade do produto vigente (grafite/aço, Minerva
âmbar), fora identidade pessoal Instagram/Cartografia do Passo,
tela limpa sem bastidor.

## (a) Push da rodada 26 — conferido, sem merge

- Repo `diaseng/aurion-bim`, PR#1 draft, branch
  `fase0/ci-sem-mascara-glb-gitignore`: head
  `e9cce40c22d8a12a5fb7cd05eca99bf1f02272ff` →
  `3734a1b86cd761fe73e54b4bf9bd236a7a0792c6`, arquivos do PR
  77 → 102, commits 7 → 8, `draft=true`, `merged=false`
  (conferido via `pull_request_read` após o push; arquivo
  `docs/rodada26-26dez/piso_teto.py` relido nesse SHA).
- 25 arquivos UTF-8 em `docs/rodada26-26dez/` (caminho novo, nada
  sobrescrito; identidade já estava em `docs/identidade/` e não
  foi duplicada): 12 módulos Python, `index.html`, `RELATORIO.md`,
  2 evidências, `gerar_screenshot.mjs` e 7 testes (rodadas 20–26).
- Binário que o conector não sobe, nomeado e local:
  `rodada26-26dez/screenshots/desktop.png` (idem PNGs anteriores).
- Check runs do PR#1 antes e depois do push: **0**
  (`get_check_runs`, `total_count: 0`). CI não afirmado; primeiro
  check segue pendência do dono. Registro de sync:
  `workspace/aurion-rodada26-push.muse-github-snapshot-sync.json`
  (staging em `workspace/aurion-rodada26-push/`).

## (b) Rodada 27: esquadrias no federado

`esquadrias.py` sobre `piso_teto.modelo_caso_piso_teto()` intacto
(um GUID por instância, hospedadas na parede da cozinha ancorada
térreo→cobertura 2,80 m, lote 10×20). Catálogo de famílias
100 → 108: 8 novas de esquadria (porta pivotante, porta
veneziana, janela de correr, janela veneziana, tela mosquiteiro,
peitoril de pedra, batente de porta, guarnição), todas com dados
para todos os módulos; o escopo soma as 5 esquadrias da base
(porta abrir/correr, janela abrir/maximar, brise) e tipo fora do
escopo é recusado.

Caso fictício rotulado (parede 3,60 × 2,80 m = 10,08 m²), conta à
mão da medida declarada:

- **Porta de abrir:** vão 0,90 × 2,10 m = 1,89 m², de 0,30 a
  1,20 m — o mesmo vão da soleira da rodada 26.
- **Janela de correr:** vão 1,50 × 1,20 m = 1,80 m², de 1,80 a
  3,30 m, peitoril 1,10 m, topo 2,30 m, margem sobre a janela
  0,50 m; peitoril de pedra 1,50 m (largura ausência declarada,
  espessura da parede não declarada); tela mosquiteiro 1,80 m².
- **Parede líquida:** vãos 3,69 m²; 10,08 − 3,69 = 6,39 m².
  **Janela/piso:** 1,80 / 8,64 = 20,83% derivado; limite de
  luz/ventilação é ausência declarada campo RT, sem atendimento
  afirmado. **Rodapé líquido derivado:** 3,60 − 0,90 = 2,70 m
  (outros vãos do rodapé seguem ausência declarada).
- **Sobreposição com acabamentos:** posição de cerâmica/ripado/
  pintura não declarada, então a pintura da rodada 25 não é
  descontada automaticamente — ausência declarada, não presumida.
- **Norma citada sem tabela:** ABNT NBR 10821 (esquadrias para
  edificações), ABNT NBR 7199 (vidros na construção civil),
  ABNT NBR 15575 (desempenho) e ABNT NBR 9050 (acessibilidade),
  número e assunto; edição vigente e limite do RT.
- **Propagação por níveis:** mover cobertura 2,80 → 3,00 m
  recalcula parede líquida (7,11 m²) e margem (0,70 m) e, junto,
  o pé-direito livre do forro (2,85 m), com os mesmos GUIDs.
- **Editar janela:** largura 1,50 → 1,20 m recalcula vão/tela
  (1,44 m²), peitoril (1,20 m), líquida (6,75 m²) e razão
  (16,67%) juntos. **Editar porta:** 0,90 → 0,80 m propaga para
  a soleira da rodada 26 (0,12 m²) e rodapé líquido (2,80 m).
  Vão além da parede, topo além da altura ou sobreposto à porta
  é recusado sem clamp e sem alterar o modelo.
- **Quantitativo Saturno:** 4 itens (un, un, m, m²); preço só
  com fonte e data — todos ausentes declarados, total
  parcial/geral e BDI ausentes, nunca zero.
- **Proxy × render:** esquadrias 330 triângulos no modelo leve da
  viewport × 28.000 no render, contados separados.
- **Matriz par a par:** 6 pares (esquadrias×arquitetura,
  arquitetura×esquadrias por nível, ×orçamento, ×piso-teto pela
  soleira, ×acabamentos pelo rodapé, ×conforto-acessibilidade),
  GUIDs todos no modelo. Lavras na régua intacta e testada
  (10×20 não serve multifamiliar; 12×25 cabe na régua, certidão
  ausência declarada campo RT).

Na viewport, aba **Esquadrias** clicável sobre a mesma planta
(overlay contido na parede: vão da porta com arco de giro, janela
em faixa dupla) com ficha própria vinda do modelo
(`propriedades.fichas_esquadrias`).

## Screenshot da viewport

`screenshots/desktop.png` (1440×900, SHA-256
`236d853f169ef1735dd1b0ac9447e56f132c21483526d4bb7de95b8269c215b1`,
conferido visualmente): aba Esquadrias ativa, planta técnica
inteira do lote 10×20 m, overlay na parede da cozinha,
propriedades "Esquadrias — parede" (porta 0,90 × 2,10 m ·
1,89 m², janela 1,50 × 1,20 m · 1,80 m², peitoril 1,10 m,
parede líquida 6,39 m², janela/piso 20,83% com limite ausente
campo RT, material/vidro/ferragens e preço ausentes declarados),
Minerva contida, selo anteprojeto/ART-RRT e atribuição
OpenStreetMap (ODbL). É a viewport do projeto, não painel.

## Testes

84 testes, todos passando (`evidencia-testes.txt`): 13 novos da
rodada 27 (catálogo 108, contas à mão dos vãos, um GUID hospedado
com rodadas 25/26 intactas, propagação por nível junto com
piso/teto, edição de janela/porta propagando tela/peitoril/
soleira/rodapé, recusa sem clamp sem alterar o modelo,
quantitativo sem preço, ausências e norma citada sem tabela,
escopo, proxy×render, matriz + régua Lavras, viewport) + 71 de
regressão das rodadas 20–26. Alterações em testes antigos,
declaradas: `test_rodada20`, `test_rodada25` e `test_rodada26`
total do catálogo 100 → 108. E2E desktop
(`evidencia-screenshot.txt`): zero erro de console, zero rede,
zero bastidor, sem rolagem, planta inteira (SVG 766×696); abas
anteriores intactas e Esquadrias com 1,89/1,80/6,39 m² e
ausências.

## Arquivos

- `esquadrias.py` — esquadrias no federado.
- `familias.py` (+8 famílias), `propriedades.py`
  (+`fichas_esquadrias`), `gerar_viewport.py`, `index.html` — aba
  e overlay novos.
- Base reaproveitada sem retrabalho: `acabamentos.py`, `caso.py`,
  `comum.py`, `cozinha.py`, `disciplinas.py`, `federado.py`,
  `geo_familias.py`, `modulos_par_a_par.py`, `piso_teto.py`,
  `topos.py`, `identidade/`.
- `tests/test_rodada27.py` (+ 20–26), `gerar_screenshot.mjs`,
  `evidencia-testes.txt`, `evidencia-screenshot.txt`,
  `screenshots/desktop.png`. **Sem push da rodada 27** (pacote
  pronto aguardando aprovação; PNG fica local, conector só texto).

## Pendências do dono

- **Check do PR#1:** segue 0 check runs após o push da rodada 26;
  CI não afirmado até aparecer check real.
- **Branding no frontend:** confirmar mapeamento e autorizar
  sobrescrever `frontend/public/branding/` com os SVG aprovados
  (hoje em `docs/identidade/`).
- **Nomes Topos/Janus:** seguem abertos.
- **Campos RT/fonte:** material/perfil, vidro, ferragens, vedação,
  desempenho térmico/acústico, verga/contraverga, espessura da
  parede/folgas, giro da folha, limites de luz/ventilação e de
  vão acessível, sobreposição vãos×acabamentos, preço/BDI com
  fonte e data, além dos já abertos (parede, piso/teto, estrutura,
  instalações, solar, piscina, flora, MEP, certidão de
  zoneamento, SINAPI mensal importado pelo usuário).
- Push da rodada 27 quando aprovar; P0 restantes do roadmap
  (check PR#1, SINAPI mensal, SBOM) sem pular fila.
- Próximo lógico: cobertura/telhado sobre o nível cobertura
  (fecha o envelope parede→piso/teto→vãos→cobertura) ou a
  disciplina par a par seguinte do roadmap.

## Descartado

Merge, push da rodada 27 sem aprovação, clamp de vão, material/
vidro/desempenho/preço inventados, limite de luz/ventilação ou
acessibilidade afirmado, desconto de pintura presumido sem
posição dos acabamentos, espelho de modelo por módulo, identidade
pessoal no software, bastidor na tela, CI verde sem check,
vídeo/pool/Colab nesta rota, dado real/contato/gasto, edição dos
documentos compartilhados (roadmap/panorama/aprendizado).
