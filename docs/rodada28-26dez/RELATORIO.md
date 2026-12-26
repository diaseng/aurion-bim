# Aurion BIM, rodada 28 de 26/12/2026

Duas entregas: (a) push aprovado do pacote da rodada 27 para o
PR#1 draft, conferido, sem merge; (b) rodada 28 local, sem push —
cobertura/telhado de duas águas no federado, próximo lógico que
fecha o envelope parede (25) → piso/teto (26) → vãos (27) →
cobertura (P1 do roadmap: famílias instanciadas no federado,
módulos escrevendo de volta par a par). CI não afirmado, sem
merge, deploy, contato, gasto ou dado real. Rota: Muse local,
nada em pool ou Colab.

Selo em tudo: anteprojeto; executivo só com responsável técnico
habilitado e ART/RRT. Cleber é projetista, nunca engenheiro ou
arquiteto. Software é ferramenta, o veredito é do profissional
habilitado. Campo sem fonte/RT sai declarado ausente, nunca
presumido. Identidade do produto vigente (grafite/aço, Minerva
âmbar), fora identidade pessoal Instagram/Cartografia do Passo,
tela limpa sem bastidor.

## (a) Push da rodada 27 — conferido, sem merge

- Repo `diaseng/aurion-bim`, PR#1 draft, branch
  `fase0/ci-sem-mascara-glb-gitignore`: head
  `3734a1b86cd761fe73e54b4bf9bd236a7a0792c6` →
  `a6d71c1e0bf9c07c0b5614b501354b6cf581a7cb`, arquivos do PR
  102 → 129, commits 8 → 9, `draft=true`, `merged=false`
  (conferido via `pull_request_read` após o push; arquivo
  `docs/rodada27-26dez/esquadrias.py` relido nesse SHA, idêntico
  ao local, SHA-256 `4da38714…353e`).
- 27 arquivos UTF-8 em `docs/rodada27-26dez/` (caminho novo, nada
  sobrescrito; identidade já estava em `docs/identidade/` e não
  foi duplicada): 14 módulos Python, `index.html`, `RELATORIO.md`,
  2 evidências, `gerar_screenshot.mjs` e 8 testes (rodadas 20–27).
- Binário que o conector não sobe, nomeado e local:
  `rodada27-26dez/screenshots/desktop.png` (idem PNGs anteriores).
- Check runs do PR#1 antes e depois do push: **0**
  (`get_check_runs`, `total_count: 0`). CI não afirmado; primeiro
  check segue pendência do dono. Registro de sync:
  `workspace/aurion-rodada27-push.muse-github-snapshot-sync.json`
  (staging em `workspace/aurion-rodada27-push/`).

## (b) Rodada 28: cobertura/telhado no federado

`cobertura.py` sobre `esquadrias.modelo_caso_esquadrias()` intacto
(um GUID por instância, hospedadas na parede da cozinha ancorada
térreo→cobertura 2,80 m, lote 10×20). Catálogo de famílias
108 → 116: 8 novas de cobertura (telha fibrocimento, telha
concreto, cumeeira, rufo, condutor pluvial, manta subcobertura,
forro de beiral, claraboia), todas com dados para todos os
módulos; o escopo soma telha cerâmica/metálica e calha da base e
tipo fora do escopo é recusado.

Caso fictício rotulado (ambiente 3,60 × 2,40 m, beiral declarado
0,50 m em todo o perímetro, duas águas, inclinação declarada de
30% como premissa do caso, não norma nem mínimo de fabricante),
conta à mão da medida declarada:

- **Projeção:** (3,60 + 1,00) × (2,40 + 1,00) = 4,60 × 3,40 m =
  15,64 m². Corrida de cada água 1,70 m; desnível 0,30 × 1,70 =
  0,51 m; pano inclinado √(1,70² + 0,51²) = 1,775 m; **área
  inclinada** 2 × 4,60 × 1,775 = 16,329 m²; ângulo derivado
  16,70°.
- **Cotas:** apoio no nível cobertura 2,80 m; cumeeira
  2,80 + 0,51 = 3,31 m. **Cumeeira** 4,60 m; **calha** nos dois
  lados baixos 9,20 m; **condutores** 2 un × 2,80 m derivados da
  cota; **rufo** nas 4 testadas 4 × 1,775 = 7,099 m.
- **Peças de telha:** rendimento em peças/m² é do fabricante —
  ausência declarada, quantitativo sai em m² inclinado, nunca
  peça presumida.
- **Norma citada sem tabela:** ABNT NBR 15575 (desempenho),
  NBR 10844 (águas pluviais), NBR 6123 (forças devidas ao vento)
  e NBR 7190 (estruturas de madeira, conforme aplicável), número
  e assunto; edição vigente, limite e carga do RT.
- **Propagação por níveis:** mover cobertura 2,80 → 3,00 m
  recalcula parede líquida (7,11 m², rodada 27), pé-direito do
  forro (2,85 m, rodada 26), cota base/cumeeira (3,00/3,51 m) e
  condutor (3,00 m), com os mesmos GUIDs e a área inclinada
  intacta.
- **Editar inclinação** 30% → 40%: desnível 0,68 m, pano 1,831 m,
  área 16,845 m², cumeeira 3,48 m, rufo 7,324 m juntos.
  **Editar beiral** 0,50 → 0,60 m: projeção 4,80 × 3,60 m =
  17,28 m², área inclinada 18,041 m², cumeeira 4,80 m, calha
  9,60 m. **Editar o ambiente** (piso 3,60 → 4,20 m) reflete na
  projeção (5,20 × 3,40 m) e na cumeeira. Inclinação não
  positiva, beiral negativo ou projeção além do lote-base 10×20
  é recusado sem clamp e sem alterar o modelo; posição do beiral
  e recuos são campo do RT com certidão.
- **Quantitativo Saturno:** 5 itens (m² inclinado, m, m, un, m);
  preço só com fonte e data — todos ausentes declarados, total
  parcial/geral e BDI ausentes, nunca zero.
- **Proxy × render:** cobertura 266 triângulos no modelo leve da
  viewport × 57.500 no render, contados separados.
- **Matriz par a par:** 6 pares (cobertura×arquitetura,
  arquitetura×cobertura por nível, ×orçamento, ×piso-teto pelo
  forro, ×águas pluviais pela calha/condutor, ×estrutura pelo
  telhado), GUIDs todos no modelo. Lavras na régua intacta e
  testada (10×20 não serve multifamiliar; 12×25 cabe na régua,
  certidão ausência declarada campo RT).

Na viewport, aba **Cobertura** clicável sobre a mesma planta
(overlay contido na casa: projeção com beiral, linha da cumeeira,
calhas nos dois lados) com ficha própria vinda do modelo
(`propriedades.fichas_cobertura`).

## Screenshot da viewport

`screenshots/desktop.png` (1440×900, SHA-256
`2490aa96c7cf8d18b94a5063debb7f08e470e965d53d9b20a9329c3e2f978ad6`,
conferido visualmente): aba Cobertura ativa, planta técnica
inteira do lote 10×20 m, overlay do telhado sobre a cozinha,
propriedades "Cobertura — telhado" (projeção 4,60 × 3,40 m ·
15,64 m², área inclinada 16,33 m² · inclinação 30% declarada,
cota base/cumeeira 2,80/3,31 m, calha/rufo 9,20/7,10 m,
material/rendimento e preço ausentes declarados, estrutura/
vento/vazão campo do RT), Minerva contida, selo
anteprojeto/ART-RRT e atribuição OpenStreetMap (ODbL). É a
viewport do projeto, não painel.

## Testes

98 testes, todos passando (`evidencia-testes.txt`): 14 novos da
rodada 28 (catálogo 116, contas à mão do telhado, um GUID
hospedado com rodadas 26/27 intactas, propagação por nível junto
com esquadrias e piso/teto, edição de inclinação/beiral/ambiente
propagando área/cumeeira/calha/rufo, recusa sem clamp sem
alterar o modelo, quantitativo sem preço e peças ausentes,
ausências e norma citada sem tabela, escopo, proxy×render,
matriz + régua Lavras, viewport) + 84 de regressão das rodadas
20–27. Alterações em testes antigos, declaradas: `test_rodada20`,
`test_rodada25`, `test_rodada26` e `test_rodada27` total do
catálogo 108 → 116. E2E desktop (`evidencia-screenshot.txt`):
zero erro de console, zero rede, zero bastidor, sem rolagem,
planta inteira (SVG 766×696); abas anteriores intactas e
Cobertura com 15,64/16,33 m², 3,31 m e ausências.

## Arquivos

- `cobertura.py` — cobertura/telhado no federado.
- `familias.py` (+8 famílias), `propriedades.py`
  (+`fichas_cobertura`), `gerar_viewport.py`, `index.html` — aba
  e overlay novos.
- Base reaproveitada sem retrabalho: `acabamentos.py`, `caso.py`,
  `comum.py`, `cozinha.py`, `disciplinas.py`, `esquadrias.py`,
  `federado.py`, `geo_familias.py`, `modulos_par_a_par.py`,
  `piso_teto.py`, `topos.py`, `identidade/`.
- `tests/test_rodada28.py` (+ 20–27), `gerar_screenshot.mjs`,
  `evidencia-testes.txt`, `evidencia-screenshot.txt`,
  `screenshots/desktop.png`. **Sem push da rodada 28** (pacote
  pronto aguardando aprovação: 29 arquivos de texto no mesmo
  padrão `docs/rodada28-26dez/`; PNG fica local, conector só
  texto).

## Pendências do dono

- **Check do PR#1:** segue 0 check runs após o push da rodada 27;
  CI não afirmado até aparecer check real.
- **Branding no frontend:** confirmar mapeamento e autorizar
  sobrescrever `frontend/public/branding/` com os SVG aprovados
  (hoje em `docs/identidade/`).
- **Nomes Topos/Janus:** seguem abertos.
- **Campos RT/fonte:** material/tipo definitivo e rendimento da
  telha, inclinação mínima, estrutura do telhado, carga de vento,
  manta/impermeabilização, seção/vazão da calha, diâmetro do
  condutor, material do rufo/fixação, desempenho térmico/
  acústico, posição do beiral/recuos e certidão, preço/BDI com
  fonte e data, além dos já abertos (parede, piso/teto,
  esquadrias, estrutura, instalações, solar, piscina, flora,
  MEP, SINAPI mensal importado pelo usuário).
- Push da rodada 28 quando aprovar; P0 restantes do roadmap
  (check PR#1, SINAPI mensal, SBOM) sem pular fila.
- Próximo lógico: disciplina par a par seguinte do roadmap
  (famílias instanciadas no federado) ou fechar o envelope com
  fundação/estrutura posicionada sobre o mesmo GUID.

## Descartado

Merge, push da rodada 28 sem aprovação, clamp de beiral/
inclinação, material/rendimento/estrutura/vento/vazão/preço
inventados, inclinação mínima ou desempenho afirmados, peças de
telha presumidas sem rendimento do fabricante, espelho de modelo
por módulo, identidade pessoal no software, bastidor na tela,
CI verde sem check, vídeo/pool/Colab nesta rota, dado real/
contato/gasto, edição dos documentos compartilhados
(roadmap/panorama/aprendizado).
