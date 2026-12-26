# Aurion BIM, rodada 43 de 26/12/2026

Duas entregas: (a) push aprovado da rodada 42 para o PR#1 draft,
conferido, sem merge; (b) rodada 43 local, sem push — cálculo
completo RT por disciplinas (quadro geral EST/HID/ELE/ARQ de 16
linhas + comercial/real só com RT declarado), pranchas CAL-01,
HID-03 e ELE-03 e índice R43 de 20 folhas, no mesmo federado um
GUID, lote-base Lavras 10x20. CI não afirmado, sem merge, deploy,
contato, gasto ou dado real. Rota: Muse local; código do produto é
sensível e não foi ao pool nem ao Colab.

Selo em tudo: anteprojeto; executivo só com responsável técnico
habilitado e ART/RRT assinando cada folha, selo RT vazio. Cleber é
projetista, nunca engenheiro ou arquiteto. Software é ferramenta,
o veredito é do profissional habilitado. Identidade do produto
vigente (grafite/aço, Minerva âmbar contida), fora identidade
pessoal Instagram/Cartografia do Passo, tela limpa sem bastidor.

## (a) Push da rodada 42 — conferido, sem merge

- Repo `diaseng/aurion-bim`, PR#1 draft, branch
  `fase0/ci-sem-mascara-glb-gitignore`: head
  `4cdcb5bae5ed8115b98b4d73f117bfdce87cb3e0` (rodada 41) ->
  `60a8daa85e59c9ba6eafc127db59a84744adc43c` (rodada 42, 108
  arquivos em `docs/rodada42-26dez/`). Arquivos do PR 959 ->
  1067, commits 23 -> 24, `draft=true`, `merged=false`, aberto
  (conferido via `pull_request_read` após o push;
  `calculo_rt.py` relido no SHA novo). Ausência remota do caminho
  conferida antes; nada sobrescrito; identidade não duplicada.
- Testes locais reconferidos antes do push: rodada 42 306/306
  (196 classes unittest + 110 funções pytest-style; `unittest
  discover` sozinho subconta).
- Binário que o conector não sobe, nomeado e local:
  `screenshots/desktop.png` da rodada 42.
- Check runs do PR#1 após o push: **0** (status pending,
  total_count 0). CI não afirmado; primeiro check segue pendência
  do dono. Staging em `workspace/aurion-rodada42-push/` + registro
  de sync ao lado.

## (b) Rodada 43: cálculo completo RT por disciplinas

**`calculo_disciplinas.py`** sobre o federado das rodadas 20-42
intacto. O **quadro geral** reúne, sem espelho e com GUID + folha
de destino por linha, a demanda já calculada no modelo em 4
disciplinas, 16 linhas: Estrutural (momento da viga 18,144 kN·m,
faixa de laje 5,04 kN·m/m, normal do pilar 24,08 kN, pressão de
contato 36,87 kPa, P1 10,915 / P2 10,547 kN·m, P3 93,322 kN),
Hidráulica (ramal requerido 17,84 mm, pressão residual 1,297 mca,
esgoto requerido 25,94 mm, reservatório requerido 1.200 L),
Elétrica (corrente 16,577 A, seção requerida 2,763 mm², queda
1,06 V) e Arquitetura (fachadas 10,08/16,80 m²). O
**dimensionamento comercial/real** (diâmetro comercial do ramal e
do esgoto, volume comercial do reservatório, seção comercial e
proteção do circuito) não é inventado nem vem de tabela:
declaração do RT com fonte nomeada, item a item. Sem declaração,
ausência declarada com requerido pronto e campo vazio; com
declaração, só a aritmética conferível à mão do declarado:
diferença aritmética = declarado − requerido contínuo, nomeada
diferença, nunca suficiência nem veredito. **Recusa sem clamp**
sem alterar a declaração anterior em 10 casos (sem fonte, sem
item, campo fora do escopo, zero, negativo, não numérico,
booleano, infinito, não objeto, vazio). Declaração parcial vale.

**Exemplo fictício separado** (rotulado, não aplicado ao modelo
nem às folhas): ramal 25,00 − 17,84 = **7,16 mm**; reservatório
1.500 − 1.200 = **300 L**; seção 4,00 − 2,763 = **1,237 mm²**.
Normas citadas sem tabela: ABNT NBR 6118, 6122, 5626, 8160, 5410
e 6492. Quantitativo Saturno: itens declarados contados, preço
ausente, nunca zero. Matriz par a par: 18 pares, GUIDs todos no
modelo. Proxy 220 triângulos na viewport, 16.000 no render.
Lavras na régua intacta.

**Índice R43** (`indice-disciplinas-rt.csv` + memória MD/JSON):
**20 folhas** (17 da R42 + CAL-01/HID-03/ELE-03), escala 1:20
declarada, revisão R43, estado anteprojeto, executivo
`bloqueado_sem_assinatura_rt_art_rrt`, pendência do RT por folha
e SHA-256 de cada SVG conferido byte a byte em teste.

**Pranchas** (`pranchas_rodada43.py`, A3 paisagem, 1:20 declarada,
carimbo Rev. R43, GUIDs do mesmo modelo, selo anteprojeto e
assinatura do RT/ART-RRT vazia): **CAL-01** quadro geral das 16
linhas por disciplina; **HID-03** cálculo hidráulico com campo
vazio de diâmetros/volume comerciais; **ELE-03** cálculo elétrico
com campo vazio de seção comercial/proteção. Na viewport, aba
**Disciplinas RT** sobre a mesma planta com ficha (16 linhas,
17,84 mm, 1.200 L, 16,58 A, 2,763 mm², 20 folhas, CAL-01/HID-03/
ELE-03, comerciais/preço ausentes). Ressalva honesta repetida: a
barra de abas segue rolando na horizontal e pede agrupamento em
rodada de interface; a aba nova entra rolada, sem quebrar layout.

## Screenshot da viewport

`screenshots/desktop.png` (1440x900, SHA-256
`30a67f3bcca5971313bfef85125372518baf558a595bfa8f101d4138c3294681`,
conferido visualmente): aba Disciplinas RT ativa, planta técnica
inteira do lote 10x20 m, overlay do quadro geral sobre a casa e
ficha "Cálculo completo — disciplinas RT", Minerva contida, selo
anteprojeto/ART-RRT e atribuição OpenStreetMap (ODbL). É a
viewport do projeto, não painel.

## Testes

320 testes, todos passando (`evidencia-testes.txt`): 14 novos da
rodada 43 (quadro 16 linhas/4 disciplinas sem espelho, sem
declaração ausência sem veredito, exemplo fictício
7,16/300/1,237 conferido à mão e não aplicado, declaração
registrada com diferença sem veredito e parcial valendo, recusa
sem clamp sem alterar em 10 casos, índice R43 20 folhas com hash
recomputado e bloqueio executivo, CSV, GUIDs/normas/ausências/
proxy, orçamento sem preço, matriz par a par, pranchas CAL-01/
HID-03/ELE-03 sem e com declaração, memória MD/JSON, viewport e
régua Lavras/selo) + 306 de regressão das rodadas 20-42, sem
alteração em testes antigos. E2E desktop
(`evidencia-screenshot.txt`): zero erro de console, zero rede,
zero bastidor, sem rolagem da página, planta inteira (SVG
771x701); abas anteriores intactas e Disciplinas RT com 16
linhas, 20 folhas, CAL-01/HID-03/ELE-03 e ausências.

## Arquivos

- `calculo_disciplinas.py` — quadro geral por disciplinas,
  comercial/real RT declarado, índice R43 com hash.
- `pranchas_rodada43.py`, `pranchas/CAL-01-*.svg`,
  `pranchas/HID-03-*.svg`, `pranchas/ELE-03-*.svg`,
  `indice-disciplinas-rt.csv`, `memoria-disciplinas-rt.md`,
  `memoria-disciplinas-rt.json`.
- `propriedades.py` (ficha Disciplinas RT), `gerar_viewport.py`
  (aba/overlay), `index.html`, `gerar_screenshot.mjs` —
  ficha/aba/overlay/E2E novos.
- Base reaproveitada sem retrabalho: módulos das rodadas 20-42
  e `identidade/`.
- `tests/test_rodada43.py` (+ 20-42), `evidencia-testes.txt`,
  `evidencia-screenshot.txt`, `screenshots/desktop.png`. **Sem
  push da rodada 43** (pacote pronto aguardando aprovação: 117
  arquivos de texto no mesmo padrão `docs/rodada43-26dez/`,
  incluindo as 20 pranchas SVG, o índice CSV e as memórias
  MD/JSON; PNG fica local, conector só texto).

## Pronto comercial (estimativa honesta)

Aurion **~66% pronto, falta ~34%** (rodada 42: ~65%): push 42 no
PR e o quadro geral fecham a demanda das 4 disciplinas numa folha
só, mas executivo segue bloqueado sem RT assinando; faltam
comercial/real declarado de cada disciplina, cálculo de outros
materiais/vãos e combinações, IFC em viewer real, SINAPI mensal
importado, merge/check do PR#1, agrupamento da barra de
disciplinas, instalação/cobrança, campos RT e validação com
cliente.

**Estimativa para segunda-feira, 28/12/2026** (estimativa, não
compromisso): com aprovação do push da rodada 43 e mais uma fatia
do roadmap (IFC em viewer real ou SINAPI mensal, decisão do
dono), o pronto comercial sobe para **~67%**; sem a fatia nova,
fica em ~66% com o PR atualizado. Check do PR#1 e campos RT
dependem do dono/RT e não entram na estimativa.

## Pendências do dono

- **Check do PR#1:** segue 0 check runs; CI não afirmado até
  aparecer check real. Merge não feito.
- **Branding no frontend** e **nomes Topos/Janus:** abertos.
- **Campos RT/fonte:** diâmetros/volume/seção/proteção comerciais
  reais, além dos já abertos (ancoragem/emenda/estribos,
  aberturas/revestimento, dobra/raio/gancho, fundação/solo com
  sondagem, bitola/As requerido, seção/material/resistência,
  combinações, vão de 700 mm, velocidade do local, aparelho
  real, circuito do forno, preço/BDI com fonte e data).
- Push da rodada 43 quando aprovar; P0 restantes do roadmap
  (check PR#1, SINAPI mensal, SBOM) sem pular fila.
- Próximo lógico na fila: IFC em viewer real ou SINAPI mensal
  importado — decisão do dono.

## Descartado

Merge, push da rodada 43 sem aprovação, clamp de declaração,
comercial inventado como tabela de norma, diferença aritmética
chamada de suficiência, exemplo fictício aplicado ao modelo ou às
folhas, declaração sem fonte, veredito/conformidade pelo
software, pacote chamado de executivo sem RT/ART-RRT, preço sem
fonte, espelho de modelo por disciplina, identidade pessoal no
software, bastidor na tela, CI verde sem check, pool/Colab com
código do produto, vídeo nesta rota, dado real/contato/gasto,
edição dos documentos compartilhados (roadmap/panorama/
aprendizado).
