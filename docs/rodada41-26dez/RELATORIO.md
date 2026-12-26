# Aurion BIM, rodada 41 de 26/12/2026

Rodada 41 local, sem push e sem merge: pranchas executivas-ready
conforme a fila do roadmap (detalhes de dobra/fachadas antes de
IFC em viewer real e SINAPI mensal), no mesmo federado um GUID,
lote-base Lavras 10x20. CI não afirmado, sem deploy, contato,
gasto ou dado real. Rota: Muse local, nada em pool ou Colab.

Selo em tudo: anteprojeto; executivo só com responsável técnico
habilitado e ART/RRT assinando cada folha — o pacote é
"executivas-ready", não executivo. Cleber é projetista, nunca
engenheiro ou arquiteto. Software é ferramenta, o veredito é do
profissional habilitado. Identidade do produto vigente
(grafite/aço, Minerva âmbar contida), fora identidade pessoal
Instagram/Cartografia do Passo, tela limpa sem bastidor.

## Entrega: fachadas + dobra RT + índice de compatibilização

**`pranchas_executivas.py`** sobre o federado das rodadas 20-40
intacto. **Fachadas derivam do modelo, sem espelho:** frontal
3,60 × 2,80 m (10,08 m²) e lateral 2,40 × 2,80 m (6,72 m²),
total 16,80 m², da parede ancorada nos níveis térreo 0,00 /
cobertura 2,80 — mover o nível propaga altura/área com o mesmo
GUID (provado em teste). Abertura, revestimento, soleira e
esquadria real: ausência declarada do projeto/RT, tracejado na
folha. **Detalhes de dobra** P1 escada / P2 rampa / P3 fundação:
tipo, ângulo, raio interno, comprimentos e gancho **não são
inventados nem vêm de tabela** — declaração do RT com fonte
nomeada, posição a posição; sem declaração, ausência declarada
com campo vazio; com declaração, só a soma conferível à mão do
declarado (desenvolvido = reto + dobra + gancho), sem fórmula
normativa nem veredito. **Recusa sem clamp** sem alterar a
declaração anterior: sem fonte, incompleta, campo fora do
escopo, não positivo, não numérico, ângulo > 180°, elemento
fora do escopo. **Exemplo fictício separado** (rotulado, não
aplicado ao modelo nem à folha): P1 reto 4,20 + dobra 0,30 +
gancho 0,20 = desenvolvido **4,70 m**, ângulo 90° e raio 40 mm
fictícios. Normas citadas sem tabela: ABNT NBR 6492, 6118,
7480, 6122 e 15575 (conforme aplicável). Quantitativo Saturno:
comprimento desenvolvido só com declaração, preço ausente,
nunca zero. Matriz par a par: 6 pares, GUIDs todos no modelo.
Proxy 200 triângulos na viewport, 14.000 no render. Lavras na
régua intacta.

**Índice executivo-ready** (`indice-pranchas-executivas.csv` +
memória MD/JSON): **16 folhas** (14 anteriores + ARQ-01 +
EST-09), cada uma com disciplina, escala 1:20 declarada,
revisão de pacote R41, estado anteprojeto, executivo
`bloqueado_sem_assinatura_rt_art_rrt`, pendência do RT nomeada
folha a folha e **SHA-256 do SVG** conferido byte a byte em
teste, mais o manifesto do modelo federado. Compatibilização é
índice + hash + GUID, não promessa de executivo.

**Pranchas** (`pranchas_rodada41.py`, A3 paisagem, 1:20
declarada, carimbo Rev. R41, GUIDs do mesmo modelo, selo
anteprojeto e assinatura do RT/ART-RRT vazia): **ARQ-01**
fachadas derivadas dos níveis com aberturas tracejadas em
ausência declarada; **EST-09** detalhes de dobra com campo
vazio sem declaração e soma declarada sem veredito com
declaração. Na viewport, aba **Executivas** sobre a mesma
planta com ficha (frontal 3,60 × 2,80 m · 10,08 m², 16 folhas,
ARQ-01/EST-09, aberturas/dobra/preço ausentes).

## Screenshot da viewport

`screenshots/desktop.png` (1440x900, SHA-256
`3c42b38e47f36c6c400cec0006a626c786be80acacc5bfe171590124ad035e66`,
conferido visualmente): aba Executivas ativa, planta técnica
inteira do lote 10x20 m, overlay de fachada sobre a casa e
ficha "Pranchas executivas — fachadas e dobra", Minerva
contida, selo anteprojeto/ART-RRT e atribuição OpenStreetMap
(ODbL). É a viewport do projeto, não painel.

## Testes

292 testes, todos passando (`evidencia-testes.txt`): 14 novos
da rodada 41 (fachadas derivadas, propagação de nível mesmo
GUID, sem declaração ausência sem veredito, exemplo fictício
4,70 m conferido à mão e não aplicado, declaração registrada
sem veredito, recusa sem clamp sem alterar em 8 casos, índice
16 folhas com hash recomputado e bloqueio executivo, CSV,
GUIDs/normas/ausências/proxy, orçamento sem preço, matriz par
a par, folhas ARQ-01/EST-09 sem e com declaração, memória
MD/JSON e viewport) + 278 de regressão das rodadas 20-40, sem
alteração em testes antigos. E2E desktop
(`evidencia-screenshot.txt`): zero erro de console, zero rede,
zero bastidor, sem rolagem, planta inteira (SVG 771x701);
abas anteriores intactas e Executivas com 16 folhas,
ARQ-01/EST-09 e ausências.

## Arquivos

- `pranchas_executivas.py` — fachadas, dobra RT declarado,
  índice de compatibilização com hash.
- `pranchas_rodada41.py`, `pranchas/ARQ-01-fachadas.svg`,
  `pranchas/EST-09-detalhes-dobra-rt.svg`,
  `indice-pranchas-executivas.csv`,
  `memoria-pranchas-executivas.md`,
  `memoria-pranchas-executivas.json`.
- `propriedades.py` (ficha Pranchas executivas),
  `gerar_viewport.py`, `index.html`, `gerar_screenshot.mjs` —
  ficha/aba/overlay/E2E novos.
- Base reaproveitada sem retrabalho: módulos das rodadas 20-40
  e `identidade/`.
- `tests/test_rodada41.py` (+ 20-40), `evidencia-testes.txt`,
  `evidencia-screenshot.txt`, `screenshots/desktop.png`. **Sem
  push da rodada 41** (pacote pronto aguardando aprovação: 101
  arquivos de texto no mesmo padrão `docs/rodada41-26dez/`,
  incluindo as 16 pranchas SVG, o índice CSV e as memórias
  MD/JSON; PNG fica local, conector só texto). Push da rodada
  40 segue aguardando aprovação do dono, sem merge.

## Pronto comercial (estimativa honesta)

Aurion **~64% pronto, falta ~36%** (rodada 40: ~63%): o pacote
de pranchas agora fecha fachadas, detalhe de dobra e índice de
compatibilização com hash/pendência por folha, mas executivo
segue bloqueado sem RT assinando; faltam cálculo de todos os
projetos/sistemas (outros materiais/vãos, ancoragem/estribos,
distribuição entre sapatas), IFC em viewer real, SINAPI mensal
importado, merge/check do PR#1, instalação/cobrança, campos RT
e validação com cliente.

## Pendências do dono

- **Check do PR#1:** segue sem check afirmado; CI não afirmado
  até aparecer check real.
- **Branding no frontend** e **nomes Topos/Janus:** abertos.
- **Campos RT/fonte:** aberturas/revestimento/soleira das
  fachadas, dobra/ângulo/raio/gancho reais por posição, além
  dos já abertos (fundação/solo com sondagem, bitola/As
  requerido/ancoragem/estribos, seção/material/resistência,
  combinações, vão de 700 mm, velocidade do local, aparelho
  real, circuito do forno, preço/BDI com fonte e data).
- Push das rodadas 40 e 41 quando aprovar; P0 restantes do
  roadmap (check PR#1, SINAPI mensal, SBOM) sem pular fila.
- Próximo lógico na fila: IFC em viewer real ou SINAPI mensal
  importado — decisão do dono.

## Descartado

Merge, push sem aprovação, clamp de declaração, dobra/raio/
gancho inventados como tabela de norma, exemplo fictício
aplicado ao modelo ou à folha, declaração sem fonte,
veredito/conformidade pelo software, pacote chamado de
executivo sem RT/ART-RRT, abertura/revestimento presumidos,
preço sem fonte, espelho de modelo por disciplina, identidade
pessoal no software, bastidor na tela, CI verde sem check,
vídeo/pool/Colab nesta rota, dado real/contato/gasto, edição
dos documentos compartilhados (roadmap/panorama/aprendizado).
