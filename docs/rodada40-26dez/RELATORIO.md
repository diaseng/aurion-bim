# Aurion BIM, rodada 40 de 26/12/2026

Duas entregas: (a) push aprovado do pacote da rodada 39 para o PR#1
draft, conferido, sem merge; (b) rodada 40 local, sem push —
fundação/solo com RT declarado (sapata sobre a reação já calculada
no mesmo modelo federado um GUID, lote-base Lavras 10x20), com
prancha EST-08. CI não afirmado, sem merge, deploy, contato, gasto
ou dado real. Rota: Muse local, nada em pool ou Colab.

Selo em tudo: anteprojeto; executivo só com responsável técnico
habilitado e ART/RRT. Cleber é projetista, nunca engenheiro ou
arquiteto. Software é ferramenta, o veredito é do profissional
habilitado; tipo, dimensões, profundidade e tensão admissível do
solo são declaração do RT/geotecnia com fonte nomeada (sondagem) —
sem declaração, ausência declarada, nunca tabela inventada.
Identidade do produto vigente (grafite/aço, Minerva âmbar contida),
fora identidade pessoal Instagram/Cartografia do Passo, tela limpa
sem bastidor.

## (a) Push da rodada 39 — conferido, sem merge

- Repo `diaseng/aurion-bim`, PR#1 draft, branch
  `fase0/ci-sem-mascara-glb-gitignore`: head
  `d16ccbfb47b002cb30df20c9d1864e734f94d459` ->
  `bb4c21bdc6fa5a95b5a6df396fb8e1cf003a7085`, arquivos do PR
  678 -> 765, commits 20 -> 21, `draft=true`, `merged=false`, estado
  aberto (conferido via `pull_request_read` após o push;
  `docs/rodada39-26dez/armadura.py` relido nesse SHA).
- 87 arquivos UTF-8 em `docs/rodada39-26dez/` (caminho novo, conferida
  a ausência remota antes do push, nada sobrescrito; identidade já
  estava em `docs/identidade/` e não foi duplicada).
- Binário que o conector não sobe, nomeado e local:
  `rodada39-26dez/screenshots/desktop.png` (idem PNGs anteriores).
- Check runs do PR#1 após o push: **0** (`pull_request_read`
  `get_check_runs`, `total_count: 0`). CI não afirmado; primeiro
  check segue pendência do dono. Staging em
  `workspace/aurion-rodada39-push/` + registro de sync ao lado.

## (b) Rodada 40: fundação/solo com RT declarado

**`fundacao_solo.py`** sobre o federado das rodadas 20-39 intacto. A
demanda vem do modelo, sem espelho: reação total nomeada na fundação
**93,322 kN** (rodadas 37-39), GUID da sapata do mesmo modelo. Tipo,
largura, comprimento, altura, profundidade de assentamento e tensão
admissível **não são inventados nem vêm de tabela**: são declaração
do RT/geotecnia, conjunto mínimo obrigatório, **com fonte nomeada**
(sondagem/ensaio). Modelo do caso nasce **sem declaração**: a sapata
sai `ausencia_declarada`, demanda pronta e campo vazio para o RT,
nenhum passo de cálculo, nenhum veredito. Com declaração, o software
faz só a aritmética conferível à mão do declarado: área de contato
A = B·L, pressão de contato q = N/A, razão q/q_adm declarada (**sem
veredito**), volume de concreto A·h e volume de escavação
A·profundidade declarada. **Capacidade de carga não é calculada**:
recalque, punção, armadura da sapata, nível d'água, distribuição
real entre sapatas/baldrame e coeficientes seguem ausência declarada
do RT com sondagem e cópia licenciada. **Recusa sem clamp** sem
alterar a declaração anterior: sem fonte, incompleta, campo fora do
escopo, não positivo, não numérico, tipo vazio.

**Exemplo fictício separado** (`memoria_exemplo_ficticio`, rotulado na
memória MD/JSON, **não aplicado ao modelo**, não é sondagem, tabela
de norma nem recomendação de dimensão/tensão): sapata fictícia
1,20 × 1,20 m, altura 0,40 m, assentamento 1,00 m, q_adm fictícia
150 kPa — A **1,44 m²**, q **64,807 kPa**, razão q/q_adm **0,432046**,
concreto **0,576 m³**, escavação **1,44 m³**. Normas citadas sem
tabela: ABNT NBR 6122, 6484, 6118, 6120, 8681 e 6492. Quantitativo
Saturno: m³ só com declaração do RT, preço ausente, nunca zero.
Matriz par a par: 6 pares, GUIDs todos no modelo. Proxy 160
triângulos na viewport, 10.000 no render. Lavras na régua intacta.

**Prancha** (`pranchas_rodada40.py`, A3 paisagem, 1:20 declarada,
carimbo Rev. R40, GUIDs do mesmo modelo, selo anteprojeto e
assinatura do RT/ART-RRT vazia): **EST-08** fundação/solo — demanda
do modelo, campo de tipo/dimensão/tensão admissível vazio nomeado
ausência declarada sem declaração do RT; com declaração, mostra
dimensões, q, razão sem veredito e volumes. Exemplo fictício não
entra na folha. Soma-se às 13 folhas anteriores (14 no total). Na
viewport, aba **Fund. solo** sobre a mesma planta com ficha (reação
93,32 kN, EST-08, tipo/dimensões, tensão admissível/sondagem,
q/q_adm, recalque/punção e preço ausentes). Abas compactadas
(fonte 9,5 px) para caber a nova disciplina sem rolagem.

## Screenshot da viewport

`screenshots/desktop.png` (1440x900, SHA-256
`745d00596f244d713dfbf65086affe70be20b8437b67877830365e9fcf2150e5`,
conferido visualmente): aba Fund. solo ativa, planta técnica inteira
do lote 10x20 m, overlay da sapata sobre a casa e ficha "Fundação e
solo — RT declarado", Minerva contida, selo anteprojeto/ART-RRT e
atribuição OpenStreetMap (ODbL). É a viewport do projeto, não painel.

## Testes

278 testes, todos passando (`evidencia-testes.txt`): 12 novos da
rodada 40 (demanda do federado, sem declaração ausência sem veredito,
exemplo fictício q/razão/volumes conferidos à mão com recomputação
independente, exemplo não aplicado ao modelo, declaração registrada
sem veredito, recusa sem clamp sem alterar em 8 casos,
GUIDs/normas/ausências/proxy, orçamento sem preço, matriz par a par,
folha EST-08 sem e com declaração, memória MD/JSON e viewport) + 266
de regressão das rodadas 20-39, sem alteração em testes antigos. E2E
desktop (`evidencia-screenshot.txt`): zero erro de console, zero
rede, zero bastidor, sem rolagem, planta inteira (SVG 771x701); abas
anteriores intactas e Fund. solo com 93,32 kN, EST-08 e ausências.

## Arquivos

- `fundacao_solo.py` — fundação/solo com RT declarado (demanda do
  federado, fonte/sondagem obrigatória, exemplo fictício separado).
- `pranchas_rodada40.py`, `pranchas/EST-08-fundacao-solo-rt-declarado.svg`,
  `memoria-fundacao-solo.md`, `memoria-fundacao-solo.json`.
- `propriedades.py` (ficha Fundação e solo), `gerar_viewport.py`,
  `index.html`, `gerar_screenshot.mjs` — ficha/aba/overlay/E2E novos.
- Base reaproveitada sem retrabalho: módulos das rodadas 20-39 e
  `identidade/`.
- `tests/test_rodada40.py` (+ 20-39), `evidencia-testes.txt`,
  `evidencia-screenshot.txt`, `screenshots/desktop.png`. **Sem push da
  rodada 40** (pacote pronto aguardando aprovação: 93 arquivos de
  texto no mesmo padrão `docs/rodada40-26dez/`, incluindo as 14
  pranchas SVG e as memórias MD/JSON; PNG fica local, conector só
  texto).

## Pronto comercial (estimativa honesta)

Aurion **~63% pronto, falta ~37%** (rodada 39: ~62%): a fundação
agora existe como fluxo completo — demanda do modelo, declaração do
RT/geotecnia com fonte, pressão de contato/razão e prancha — mas
solo real, capacidade e recalque seguem dependendo do RT; faltam
cálculo de todos os projetos/sistemas (outros materiais/vãos,
ancoragem/estribos, distribuição entre sapatas), pranchas executivas
completas (detalhes de dobra, fachadas), IFC em viewer real, SINAPI
mensal importado, merge/check do PR#1, instalação/cobrança, campos RT
e validação com cliente.

## Pendências do dono

- **Check do PR#1:** segue 0 check runs após o push da rodada 39; CI
  não afirmado até aparecer check real.
- **Branding no frontend:** confirmar mapeamento e autorizar
  sobrescrever `frontend/public/branding/` com os SVG aprovados.
- **Nomes Topos/Janus:** seguem abertos.
- **Campos RT/fonte:** tipo/dimensões/profundidade/tensão admissível
  reais da fundação com sondagem, capacidade/recalque/punção, além
  dos já abertos (bitola/As requerido/ancoragem/estribos, classe de
  agressividade, seção/material/resistência/E, flambagem/ligações,
  combinações, deslocamento admissível, medida de campo e resolução
  do vão de 700 mm, impermeabilização do rodapé, velocidade do local,
  aparelho/manual real, circuito do forno, carga real,
  bitola/proteção elétrica, preço/BDI com fonte e data).
- Push da rodada 40 quando aprovar; P0 restantes do roadmap (check
  PR#1, SINAPI mensal, SBOM) sem pular fila.
- Próximo lógico: pranchas executivas (detalhes de dobra/fachadas) ou
  distribuição de carga entre sapatas/baldrame com RT declarado —
  decisão do dono na fila.

## Descartado

Merge, push da rodada 40 sem aprovação, clamp de declaração,
dimensão/tensão admissível inventadas como tabela de norma, exemplo
fictício aplicado ao modelo ou à prancha, declaração sem fonte,
veredito/conformidade pelo software (razão q/q_adm não é veredito),
capacidade/recalque/punção afirmados sem RT, preço sem fonte,
espelho de modelo por disciplina, identidade pessoal no software,
bastidor na tela, CI verde sem check, vídeo/pool/Colab nesta rota,
dado real/contato/gasto, edição dos documentos compartilhados
(roadmap/panorama/aprendizado).
