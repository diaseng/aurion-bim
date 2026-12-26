# Aurion BIM, rodada 24 de 26/12/2026

Dono aprovou os pushes da rodada 23 e seguir. Duas entregas:
(a) push do pacote de identidade da rodada 23 para o PR#1 draft,
conferido, sem merge; (b) fatia da rodada 24 local, sem push —
Apolo/Naiade/Flora/MEP par a par no mesmo federado, próximo item
de código nomeado no relatório da rodada 23 (vídeo no Colab segue
fora desta rota: sensível só local, nada pool/Colab). CI não
afirmado, sem merge, deploy, contato, gasto ou dado real.
Rota: Muse local, nada em pool ou Colab.

Selo em tudo: anteprojeto; executivo só com responsável técnico
habilitado e ART/RRT. Software é ferramenta, o veredito é do
profissional habilitado. Campo sem fonte/RT sai declarado ausente,
nunca preenchido por presunção; tabela licenciada não é embutida
nem copiada. Identidade do produto vigente (grafite/aço, acentos
por disciplina, Minerva âmbar), fora identidade pessoal
Instagram/Cartografia do Passo, tela limpa sem bastidor.

## (a) Push da identidade rodada 23 — conferido, sem merge

- Repo `diaseng/aurion-bim`, PR#1 draft, branch
  `fase0/ci-sem-mascara-glb-gitignore`: head
  `828bd7113858d82c519e937a34836e68bbc14ddc` →
  `2e8de110f83e3198320db710dc6efc64c551f0f2`, arquivos do PR
  4 → 33, commits 4 → 5, `draft=true`, `merged=false`.
- 29 arquivos UTF-8 em `docs/identidade/` (caminho do manual
  vigente; `docs/identidade/` não existia na branch, nenhum
  arquivo sobrescrito): manual, manifesto, folha, 3 geradores,
  20 logos SVG e Minerva 3 estados SVG — mesmos arquivos
  aprovados, nada redesenhado.
- Binários que o conector não sobe, nomeados e locais:
  `rodada23-26dez/screenshots/desktop.png` e
  `rodada23-26dez/screenshots/identidade-vigente.png`.
- Substituição dos ícones em `frontend/public/branding/` NÃO foi
  feita: sobrescreveria ícones existentes sem mapeamento
  módulo→arquivo confirmado — pendência nomeada do dono.
- Check runs do PR#1 após o push: **0** (conferido via
  `get_check_runs`). CI não afirmado; primeiro check segue
  pendência do dono. Registro de sync ao lado do staging
  `workspace/aurion-identidade-push.muse-github-snapshot-sync.json`.

## (b) Rodada 24: Apolo/Naiade/Flora/MEP no mesmo federado

`modulos_par_a_par.py` sobre `disciplinas.modelo_caso()` intacto
(um GUID por instância, parede ancorada a níveis): painel solar
hospedado na parede/cobertura, piscina e canteiro no lote 10×20,
luminária hospedada na parede, caixa-d'água e valeta — famílias
do catálogo próprio, sem espelho por módulo. Matriz par a par
ampliada com 9 pares, todos os GUIDs presentes no modelo.

- **Apolo:** área do painel derivada da dimensão declarada do
  caso fictício (1,0×2,0 = 2,00 m²); editar para 1,1×2,0 mantém
  GUID e propaga 2,20 m² ao Saturno ampliado. Potência, geração,
  inversor/proteção: ausência declarada campo RT/fabricante.
- **Naiade:** volume derivado da geometria declarada
  (2×3×1,4 = 8,4 m³; profundidade 1,5 → 9,0 m³ no orçamento),
  espelho 6,00 m². Bomba/filtro, estrutura/impermeabilização:
  ausência declarada.
- **Flora:** área de copa π·r² do raio declarado (r=1,5 →
  7,069 m²; r=2,0 propaga), canteiro e instâncias geo no mesmo
  lote. Espécie/porte e irrigação: ausência declarada.
- **MEP:** luminária/caixa-d'água/valeta posicionadas, item novo
  do escopo entra na quantidade, tipo fora do escopo recusado.
  Carga, vazão, proteção e incêndio: ausência declarada, sem
  tabela licenciada embutida.
- **Saturno ampliado:** quantidades e áreas/volume derivados;
  preço só com fonte e data, total parcial/geral e BDI ausentes
  declarados, nunca zero. Proxy da viewport × render contados
  separados. Lavras na régua da rodada 23 intacta (10×20 só
  unifamiliar/popular; multifamiliar 300 m²/12 m, certidão RT).

Na viewport, abas Solar/Piscina/Flora/MEP clicáveis sobre a mesma
planta, com overlay contido (painel na cobertura, espelho da
piscina, copa tracejada, luminária/caixa-d'água) e ficha própria
vinda do modelo (`propriedades.fichas_modulos`).

## Screenshot da viewport

`screenshots/desktop.png` (1440×900, SHA-256
`b75e93617ba3c3e1b52ad37f4385e6958c3f0c8f05d5ef63750bd0dabb20a73e`,
conferido visualmente): aba Solar ativa, planta técnica inteira
do lote 10×20 m, painel solar âmbar na cobertura da casa, cozinha
em L selecionada, propriedades "Solar — Apolo" (área 2,00 m²,
potência/geração e inversor/proteção campo do RT ausente),
Minerva contida, selo anteprojeto/ART-RRT e atribuição
OpenStreetMap (ODbL). É a viewport do projeto, não painel.

## Testes

48 testes, todos passando (`evidencia-testes.txt`): 9 novos da
rodada 24 (área/volume/copa à mão, propagação com GUID estável,
recusa fora de escopo, matriz, ausências, viewport) + 39 de
regressão das rodadas 20–23 intactos. E2E desktop
(`evidencia-screenshot.txt`): zero erro de console, zero rede,
zero bastidor, sem rolagem, planta inteira (SVG 766×696);
seleção troca ficha, cota 3,00 propaga ao Orçamento (10,80 m²),
Estrutura fecha 2,80 m/10,08 m², Piscina 8,40 m³, Flora
7,07 m², MEP e Solar com ausências declaradas.

## Arquivos

- `modulos_par_a_par.py` — Apolo/Naiade/Flora/MEP par a par.
- `propriedades.py` (+`fichas_modulos`), `gerar_viewport.py`,
  `index.html` — abas e overlays novos.
- Base reaproveitada sem retrabalho: `caso.py`, `comum.py`,
  `cozinha.py`, `disciplinas.py`, `familias.py`, `federado.py`,
  `geo_familias.py`, `topos.py`, `identidade/`.
- `tests/test_rodada24.py` (+ 20–23), `gerar_screenshot.mjs`,
  `evidencia-testes.txt`, `evidencia-screenshot.txt`,
  `screenshots/desktop.png`. Sem push da rodada 24.

## Pendências do dono

- **Check do PR#1:** segue 0 check runs mesmo após o push da
  identidade; CI não afirmado até aparecer check real.
- **Branding no frontend:** confirmar mapeamento e autorizar
  sobrescrever `frontend/public/branding/modules/` e
  `avatars/minerva/` com os SVG aprovados (hoje em
  `docs/identidade/`).
- **Nomes Topos/Janus:** seguem abertos (Janus sem função
  confirmada, sem logo).
- **Campos RT/fonte:** potência/geração solar, bomba/filtro e
  estrutura da piscina, espécie/porte/irrigação, carga/vazão/
  proteção/incêndio do MEP, além dos já abertos (estrutura,
  instalações, preço/BDI, certidão de zoneamento, SINAPI mensal
  com base importada pelo usuário, nunca embutida).
- Push da rodada 24 quando aprovar; P0 restantes do roadmap
  (check PR#1, SINAPI mensal, SBOM) sem pular fila.

## Descartado

Merge, push da rodada 24 sem aprovação, sobrescrever branding do
frontend sem mapeamento confirmado, vídeo/pool/Colab nesta rota,
dimensionamento solar/piscina/MEP pelo software, espécie ou
potência inventadas, preço/total/BDI inventados ou zero
disfarçado, espelho de modelo por módulo, identidade pessoal no
software, bastidor na tela, CI verde sem check, dado
real/contato/gasto.
