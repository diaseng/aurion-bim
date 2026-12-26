# Aurion BIM, rodada 25 de 26/12/2026

Duas entregas: (a) push aprovado do pacote da rodada 24 para o
PR#1 draft, conferido, sem merge; (b) rodada 25 local, sem push —
acabamentos de paredes (adendo do dono). CI não afirmado, sem
merge, deploy, contato, gasto ou dado real. Rota: Muse local,
nada em pool ou Colab.

**Correção presumida sinalizada:** o dono escreveu "harpya" no
adendo de acabamentos de paredes (cerâmica, nichos, madeira
ripada, rodapé); pelo contexto (parede é do Aurion BIM, Harpya é
aeronave) foi executado no Aurion. Se era Harpya mesmo, dizer —
nada foi feito no Harpya nesta frente.

Selo em tudo: anteprojeto; executivo só com responsável técnico
habilitado e ART/RRT. Cleber é projetista, nunca engenheiro ou
arquiteto. Software é ferramenta, o veredito é do profissional
habilitado. Campo sem fonte/RT sai declarado ausente, nunca
presumido. Identidade do produto vigente (grafite/aço, Minerva
âmbar), fora identidade pessoal Instagram/Cartografia do Passo,
tela limpa sem bastidor.

## (a) Push da rodada 24 — conferido, sem merge

- Repo `diaseng/aurion-bim`, PR#1 draft, branch
  `fase0/ci-sem-mascara-glb-gitignore`: head
  `2e8de110f83e3198320db710dc6efc64c551f0f2` →
  `821b2d08da8ae5510d4bd32472630a728e125bfd`, arquivos do PR
  33 → 54, commits 5 → 6, `draft=true`, `merged=false`
  (conferido via `pull_request_read` após o push).
- 21 arquivos UTF-8 em `docs/rodada24-26dez/` (caminho novo, nada
  sobrescrito; identidade da rodada 23 já estava em
  `docs/identidade/` e não foi duplicada): 10 módulos Python,
  `index.html`, `RELATORIO.md`, 2 evidências, `gerar_screenshot.mjs`
  e 5 testes (rodadas 20–24).
- Binário que o conector não sobe, nomeado e local:
  `rodada24-26dez/screenshots/desktop.png` (idem PNGs da rodada 23).
- Check runs do PR#1 após o push: **0** (`get_check_runs`). CI não
  afirmado; primeiro check segue pendência do dono. Registro de
  sync: `workspace/aurion-rodada24-push.muse-github-snapshot-sync.json`
  (staging em `workspace/aurion-rodada24-push/`).

## (b) Rodada 25: acabamentos de paredes no federado

`acabamentos.py` sobre `modulos_par_a_par.modelo_caso_ampliado()`
intacto (um GUID por instância, parede da cozinha ancorada
térreo→cobertura 2,80 m, lote 10×20). Catálogo de famílias
84 → 92: 8 novas de acabamento (revestimento cerâmico, nicho
embutido, rodapé, pintura, textura, papel de parede, boiserie,
revestimento em pedra), todas com dados para todos os módulos;
ripado reusa `painel-ripado` da marcenaria. Textura/papel/
boiserie/pedra entram por `adicionar_acabamento` na mesma parede;
tipo fora do escopo é recusado.

Caso fictício rotulado, conta à mão da medida declarada:

- **Cerâmica:** parede 3,60 m × faixa 1,50 m = 5,40 m²; peça
  declarada 0,30×0,60 m → 30 peças sem perda. Perda/recorte,
  argamassa e impermeabilização: ausência declarada campo RT.
- **Nicho:** 0,40×0,60×0,10 m, abertura 0,24 m², volume
  0,024 m³, hospedado na mesma parede da tomada/ponto de água —
  compatibilidade com instalações/estrutura é campo do RT, sem
  clash afirmado sem posição.
- **Ripado:** 1,20 m × altura da parede 2,80 m = 3,36 m², passo
  declarado 0,08 m → 15 ripas. Espécie da madeira: ausência
  declarada (sem fonte, nada afirmado).
- **Rodapé:** comprimento bruto 3,60 m, altura declarada 0,10 m
  (0,36 m²); vãos descontados: ausência declarada.
- **Pintura:** área restante derivada 10,08 − 5,40 − 3,36 =
  1,32 m²; desconto do nicho declarado ausente, não presumido.
- **Propagação por níveis:** mover cobertura 2,80 → 3,00 m
  recalcula ripado (3,60 m²) e pintura (1,80 m²) com os mesmos
  GUIDs; faixa cerâmica e rodapé (medidas declaradas) não mudam
  sozinhos. Editar a faixa para 1,20 m → 4,32 m²/24 peças e
  pintura 2,40 m²; faixa maior que a parede é recusada sem clamp.
- **Quantitativo Saturno:** 5 itens (m², m bruto, un, peças,
  ripas); preço só com fonte e data — todos ausentes declarados,
  total parcial/geral e BDI ausentes, nunca zero.
- **Proxy × render:** acabamentos 490 triângulos no modelo leve
  da viewport × 73.000 no render, contados separados.
- **Matriz par a par:** 5 pares (acabamentos×arquitetura,
  arquitetura×acabamentos por nível, ×orçamento, ×instalações,
  ×marcenaria), GUIDs todos no modelo. Lavras na régua intacta
  (10×20 só unifamiliar/popular; multifamiliar/misto 300 m²/12 m,
  certidão RT).

Na viewport, aba **Acabamentos** clicável sobre a mesma planta
(overlay contido na parede: faixa cerâmica, nicho, linha do
rodapé) com ficha própria vinda do modelo
(`propriedades.fichas_acabamentos`).

## Screenshot da viewport

`screenshots/desktop.png` (1440×900, SHA-256
`5b5e375d26e59254878b2e366a49c11068ce43f980e2bca23d3292cf4fb751db`,
conferido visualmente): aba Acabamentos ativa, planta técnica
inteira do lote 10×20 m, overlay na parede da cozinha,
propriedades "Acabamentos — parede" (cerâmica 5,40 m²/30 peças,
ripado 3,36 m²/15 ripas, rodapé 3,60 m, pintura 1,32 m²,
material/espécie, perda/vãos e preço ausentes declarados),
Minerva contida, selo anteprojeto/ART-RRT e atribuição
OpenStreetMap (ODbL). É a viewport do projeto, não painel.

## Testes

59 testes, todos passando (`evidencia-testes.txt`): 11 novos da
rodada 25 (catálogo 92, contas à mão, um GUID hospedado,
propagação por nível, edição/recusa sem clamp, quantitativo sem
preço, escopo, proxy×render, matriz, viewport) + 48 de regressão
das rodadas 20–24. Única alteração em teste antigo, declarada:
`test_rodada20` total do catálogo 84 → 92 (8 acabamentos novos).
Achado corrigido com regressão: `ceil(5,40/0,18)` dava 31 por
ponto flutuante; razão arredondada antes do teto → 30 peças.
E2E desktop (`evidencia-screenshot.txt`): zero erro de console,
zero rede, zero bastidor, sem rolagem, planta inteira
(SVG 766×696); abas anteriores intactas e Acabamentos com
5,40 m²/30 peças/3,36 m²/ausências.

## Arquivos

- `acabamentos.py` — acabamentos de parede no federado.
- `familias.py` (+8 famílias), `propriedades.py`
  (+`fichas_acabamentos`), `gerar_viewport.py`, `index.html` —
  aba e overlay novos.
- Base reaproveitada sem retrabalho: `caso.py`, `comum.py`,
  `cozinha.py`, `disciplinas.py`, `federado.py`, `geo_familias.py`,
  `modulos_par_a_par.py`, `topos.py`, `identidade/`.
- `tests/test_rodada25.py` (+ 20–24), `gerar_screenshot.mjs`,
  `evidencia-testes.txt`, `evidencia-screenshot.txt`,
  `screenshots/desktop.png`. **Sem push da rodada 25** (pacote
  pronto aguardando aprovação; PNG fica local, conector só texto).

## Pendências do dono

- **Confirmar a correção presumida** "harpya" → Aurion nos
  acabamentos de parede.
- **Check do PR#1:** segue 0 check runs após o push da rodada 24;
  CI não afirmado até aparecer check real.
- **Branding no frontend:** confirmar mapeamento e autorizar
  sobrescrever `frontend/public/branding/` com os SVG aprovados
  (hoje em `docs/identidade/`).
- **Nomes Topos/Janus:** seguem abertos.
- **Campos RT/fonte:** material/marca e espécie do ripado,
  perda/recorte, vãos do rodapé, argamassa/impermeabilização,
  compatibilidade do nicho, preço/BDI com fonte e data, além dos
  já abertos (estrutura, instalações, solar, piscina, flora, MEP,
  certidão de zoneamento, SINAPI mensal importado pelo usuário).
- Push da rodada 25 quando aprovar; P0 restantes do roadmap
  (check PR#1, SINAPI mensal, SBOM) sem pular fila.

## Descartado

Merge, push da rodada 25 sem aprovação, clamp de faixa maior que
a parede, material/espécie/perda/preço inventados, desconto de
vão/nicho presumido, clash do nicho afirmado sem posição,
espelho de modelo por módulo, identidade pessoal no software,
bastidor na tela, CI verde sem check, vídeo/pool/Colab nesta
rota, dado real/contato/gasto.
