# Aurion BIM, rodada 26 de 26/12/2026

Duas entregas: (a) push aprovado do pacote da rodada 25 para o
PR#1 draft, conferido, sem merge; (b) rodada 26 local, sem push —
acabamentos de piso e teto/forro (continuação dos acabamentos de
parede confirmados no Aurion pelo dono; P1 do roadmap: famílias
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

## (a) Push da rodada 25 — conferido, sem merge

- Repo `diaseng/aurion-bim`, PR#1 draft, branch
  `fase0/ci-sem-mascara-glb-gitignore`: head
  `821b2d08da8ae5510d4bd32472630a728e125bfd` →
  `e9cce40c22d8a12a5fb7cd05eca99bf1f02272ff`, arquivos do PR
  54 → 77, commits 6 → 7, `draft=true`, `merged=false`
  (conferido via `pull_request_read` após o push).
- 23 arquivos UTF-8 em `docs/rodada25-26dez/` (caminho novo, nada
  sobrescrito; identidade já estava em `docs/identidade/` e não
  foi duplicada): 11 módulos Python, `index.html`, `RELATORIO.md`,
  2 evidências, `gerar_screenshot.mjs` e 6 testes (rodadas 20–25).
- Binário que o conector não sobe, nomeado e local:
  `rodada25-26dez/screenshots/desktop.png` (idem PNGs anteriores).
- Check runs do PR#1 após o push: **0** (`get_check_runs`). CI não
  afirmado; primeiro check segue pendência do dono. Registro de
  sync: `workspace/aurion-rodada25-push.muse-github-snapshot-sync.json`
  (staging em `workspace/aurion-rodada25-push/`).

## (b) Rodada 26: acabamentos de piso e teto no federado

`piso_teto.py` sobre `acabamentos.modelo_caso_acabamentos()`
intacto (um GUID por instância, hospedados na parede da cozinha
ancorada térreo→cobertura 2,80 m, lote 10×20). Catálogo de
famílias 92 → 100: 8 novas de piso/teto (piso cerâmico,
porcelanato, madeira, vinílico, soleira de pedra, forro de gesso,
forro PVC, sanca de gesso), todas com dados para todos os
módulos; cerâmico/madeira/vinílico/PVC entram por
`adicionar_piso_teto` no mesmo ambiente; tipo fora do escopo é
recusado. Piso/soleira no nível térreo, forro/sanca na cobertura.

Caso fictício rotulado (ambiente da cozinha 3,60 × 2,40 m, paredes
do layout em L do caso), conta à mão da medida declarada:

- **Piso porcelanato:** 8,64 m²; peça declarada 0,60×0,60 m →
  24 peças sem perda. Material/marca, classe/PEI, escorregamento,
  rejunte/argamassa e perda/recorte: ausência declarada campo
  RT/fabricante.
- **Soleira:** vão declarado 0,90 m × largura 0,15 m = 0,135 m²,
  1 un; desnível/acessibilidade é campo do RT, sem limite afirmado.
- **Forro de gesso:** 8,64 m², placa declarada 0,60×1,20 m →
  12 placas sem perda; rebaixo declarado 0,15 m → pé-direito
  livre 2,65 m. Estrutura/pendurais e pé-direito mínimo de norma:
  ausência declarada.
- **Sanca:** perímetro bruto 2×(3,60+2,40) = 12,00 m; desconto de
  cantos declarado ausente, não presumido.
- **Norma citada sem tabela:** ABNT NBR 13818 (placas cerâmicas
  para revestimento) e ABNT NBR 15575 (desempenho de edificações
  habitacionais), número e assunto; edição vigente e limite do RT.
- **Propagação por níveis:** mover cobertura 2,80 → 3,00 m
  recalcula pé-direito livre (2,85 m) e, junto, o ripado da
  rodada 25 (3,60 m²), com os mesmos GUIDs; área de piso/forro
  (medida do ambiente) não muda sozinha.
- **Editar ambiente:** largura 3,60 → 3,00 m recalcula piso
  (7,20 m²/20 peças), forro (10 placas) e sanca (10,80 m) juntos;
  medida não positiva recusada. Rebaixo ≥ altura da parede
  recusado sem clamp.
- **Quantitativo Saturno:** 4 itens (m², un, m², m bruto); preço
  só com fonte e data — todos ausentes declarados, total
  parcial/geral e BDI ausentes, nunca zero.
- **Proxy × render:** piso/teto 320 triângulos no modelo leve da
  viewport × 58.000 no render, contados separados.
- **Matriz par a par:** 5 pares (piso-teto×arquitetura,
  arquitetura×piso-teto por nível, ×orçamento, ×luminotécnico,
  ×acessibilidade), GUIDs todos no modelo; compatibilidade do
  forro com luminária/MEP é campo do RT, sem clash afirmado.
  Lavras na régua intacta (10×20 só unifamiliar/popular;
  multifamiliar/misto 300 m²/12 m, certidão RT).

Na viewport, aba **Piso e teto** clicável sobre a mesma planta
(overlay contido na cozinha: malha do piso e contorno tracejado
do forro/sanca) com ficha própria vinda do modelo
(`propriedades.fichas_piso_teto`).

## Screenshot da viewport

`screenshots/desktop.png` (1440×900, SHA-256
`5481cdf67562bd5324db551fabe3beb6d40d85fbc37ccb6acc914a80c75ce9b5`,
conferido visualmente): aba Piso e teto ativa, planta técnica
inteira do lote 10×20 m, overlay na cozinha, propriedades "Piso e
teto — cozinha" (piso 8,64 m²/24 peças, forro 8,64 m²/12 placas,
pé-direito livre 2,65 m, sanca 12,00 m, material/classe, perda/
estrutura e preço ausentes declarados), Minerva contida, selo
anteprojeto/ART-RRT e atribuição OpenStreetMap (ODbL). É a
viewport do projeto, não painel.

## Testes

71 testes, todos passando (`evidencia-testes.txt`): 12 novos da
rodada 26 (catálogo 100, contas à mão, um GUID hospedado por
nível, propagação por nível junto com a rodada 25, edição de
ambiente/rebaixo com recusa sem clamp, quantitativo sem preço,
ausências e norma citada sem tabela, escopo, proxy×render,
matriz, viewport) + 59 de regressão das rodadas 20–25. Alterações
em testes antigos, declaradas: `test_rodada20` e `test_rodada25`
total do catálogo 92 → 100 e famílias de acabamento 8 → 16
(8 piso/teto novos). E2E desktop (`evidencia-screenshot.txt`):
zero erro de console, zero rede, zero bastidor, sem rolagem,
planta inteira (SVG 766×696); abas anteriores intactas e Piso e
teto com 8,64 m²/24 peças/2,65 m/ausências.

## Arquivos

- `piso_teto.py` — acabamentos de piso e teto no federado.
- `familias.py` (+8 famílias), `propriedades.py`
  (+`fichas_piso_teto`), `gerar_viewport.py`, `index.html` — aba
  e overlay novos.
- Base reaproveitada sem retrabalho: `acabamentos.py`, `caso.py`,
  `comum.py`, `cozinha.py`, `disciplinas.py`, `federado.py`,
  `geo_familias.py`, `modulos_par_a_par.py`, `topos.py`,
  `identidade/`.
- `tests/test_rodada26.py` (+ 20–25), `gerar_screenshot.mjs`,
  `evidencia-testes.txt`, `evidencia-screenshot.txt`,
  `screenshots/desktop.png`. **Sem push da rodada 26** (pacote
  pronto aguardando aprovação; PNG fica local, conector só texto).

## Pendências do dono

- **Check do PR#1:** segue 0 check runs após o push da rodada 25;
  CI não afirmado até aparecer check real.
- **Branding no frontend:** confirmar mapeamento e autorizar
  sobrescrever `frontend/public/branding/` com os SVG aprovados
  (hoje em `docs/identidade/`).
- **Nomes Topos/Janus:** seguem abertos.
- **Campos RT/fonte:** material/marca e classe/PEI do piso,
  rejunte/argamassa, perda/recorte, estrutura/pendurais do forro,
  pé-direito mínimo, desnível da soleira, compatibilidade
  forro×luminária/MEP, preço/BDI com fonte e data, além dos já
  abertos (parede rodada 25, estrutura, instalações, solar,
  piscina, flora, MEP, certidão de zoneamento, SINAPI mensal
  importado pelo usuário).
- Push da rodada 26 quando aprovar; P0 restantes do roadmap
  (check PR#1, SINAPI mensal, SBOM) sem pular fila.

## Descartado

Merge, push da rodada 26 sem aprovação, clamp de rebaixo, material/
classe/perda/preço inventados, desconto de cantos presumido,
clash do forro afirmado sem posição, tabela de norma embutida,
espelho de modelo por módulo, identidade pessoal no software,
bastidor na tela, CI verde sem check, vídeo/pool/Colab nesta
rota, dado real/contato/gasto, edição dos documentos
compartilhados (roadmap/panorama/aprendizado).
