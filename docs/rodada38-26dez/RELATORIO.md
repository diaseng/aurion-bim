# Aurion BIM, rodada 38 de 26/12/2026

Duas entregas: (a) push aprovado do pacote da rodada 37 para o
PR#1 draft, conferido, sem merge; (b) rodada 38 local, sem push —
resistência e seções com RT declarado, sobre a demanda já calculada
no mesmo modelo federado um GUID (lote-base Lavras 10x20), com
prancha EST-06. CI não afirmado, sem merge, deploy, contato, gasto
ou dado real. Rota: Muse local, nada em pool ou Colab.

Selo em tudo: anteprojeto; executivo só com responsável técnico
habilitado e ART/RRT. Cleber é projetista, nunca engenheiro ou
arquiteto. Software é ferramenta, o veredito é do profissional
habilitado; seção, material, resistência, solo e limite são
declaração do RT com fonte nomeada — sem declaração, ausência
declarada, nunca tabela inventada. Identidade do produto vigente
(grafite/aço, Minerva âmbar contida), fora identidade pessoal
Instagram/Cartografia do Passo, tela limpa sem bastidor.

## (a) Push da rodada 37 — conferido, sem merge

- Repo `diaseng/aurion-bim`, PR#1 draft, branch
  `fase0/ci-sem-mascara-glb-gitignore`: head
  `e234793d2231e34471d7d33fa22a8c0c13c19c9c` ->
  `b79c23392234b7c707b697d5b729e9b85782a251`, arquivos do PR
  522 -> 597, commits 18 -> 19, `draft=true`, `merged=false`,
  estado aberto (conferido via `pull_request_read` após o push;
  `docs/rodada37-26dez/carga_vertical.py` relido nesse SHA).
- 75 arquivos UTF-8 em `docs/rodada37-26dez/` (caminho novo,
  conferida a ausência remota antes do push, nada sobrescrito;
  identidade já estava em `docs/identidade/` e não foi duplicada).
- Binário que o conector não sobe, nomeado e local:
  `rodada37-26dez/screenshots/desktop.png` (idem PNGs anteriores).
- Check runs do PR#1 após o push: **0** (`get_check_runs`,
  `total_count: 0`). CI não afirmado; primeiro check segue
  pendência do dono. Staging em `workspace/aurion-rodada37-push/`
  + registro de sync ao lado.

## (b) Rodada 38: resistência/seções com RT declarado

**`resistencia_secoes.py`** sobre o federado das rodadas 20-37
intacto. A demanda vem do modelo, sem espelho: momento do caibro
**0,196 kN·m**, lance da escada **10,915 kN·m**, lance da rampa
**10,547 kN·m** (rodada 37), axial da diagonal **4,227 kN**
(rodada 36) e reação total nomeada na fundação **93,322 kN**.
Seção (b×h), material, resistência admissível, E, área de apoio
total e tensão admissível do solo **não são inventados nem vêm de
tabela**: são declaração do RT, elemento a elemento, **com fonte
nomeada obrigatória**. Modelo do caso nasce **sem declaração**:
os 5 elementos saem `ausencia_declarada`, demanda pronta e campo
vazio para o RT, nenhum passo de verificação, nenhum veredito.
Declaração parcial vale (declarado verifica, resto ausência).
Com declaração, o software faz só a aritmética conferível à mão
de seção retangular declarada (A=b·h, I=b·h³/12, W=b·h²/6,
σ=M/W ou N/A, utilização=σ/σ_adm declarado, W/A requerido,
flecha elástica 5·w·L⁴/(384·E·I) quando o RT declara E, pressão
média p=N/A_apoio) e compara com o limite que o próprio RT
declarou, nomeando a fonte — utilização > 1 é "fora do limite
declarado pelo RT", nunca reprovação pelo software. **Recusa sem
clamp** sem alterar a declaração anterior: sem fonte, incompleta,
campo/elemento fora do escopo, não positivo, não numérico.

**Exemplo fictício separado** (`memoria_exemplo_ficticio`, rotulado
na memória MD/JSON, **não aplicado ao modelo**, não é tabela de
norma nem recomendação) confere a aritmética: caibro 5×10 cm
σ **2,352 MPa**, utilização **0,235**, flecha **1,419 mm**; escada
90×12 cm σ **5,053 MPa**, utilização **0,421**, flecha **6,190 mm**;
rampa 120×12 cm σ **3,662 MPa**, utilização **0,305**, flecha
**3,576 mm**; diagonal 5×10 cm σ axial média **0,845 MPa**,
utilização **0,085** (flambagem ausência); fundação área declarada
2,56 m², p média **36,454 kPa**, utilização **0,365**, área
requerida **0,9332 m²** (distribuição entre sapatas ausência).
**Propagação:** com declaração registrada, mover o nível cobertura
2,80 -> 3,00 m recalcula o momento da escada (14,022 kN·m) e a
tensão, mesmos GUIDs. Normas citadas sem tabela: ABNT NBR 6118,
7190/8800 conforme aplicável, 6122, 6120, 8681, 9050 e 6492.
Ausências: seção/material/resistência reais, armadura/bitola/
cobrimento, cisalhamento/punção/torção, flambagem/ligações,
combinações/ponderação, fissuração/vibração, distribuição real
entre sapatas, sondagem/recalque, preço/BDI. Quantitativo Saturno:
seção só com declaração do RT, preço ausente, nunca zero. Matriz
par a par: 6 pares, GUIDs todos no modelo. Proxy 240 triângulos
na viewport, 15.000 no render. Lavras na régua intacta.

**Prancha** (`pranchas_rodada38.py`, A3 paisagem, 1:20 declarada,
carimbo Rev. R38, GUIDs do mesmo modelo, selo anteprojeto e
assinatura do RT/ART-RRT vazia): **EST-06** verificação por
elemento — demanda do modelo, campo de seção/σ_adm vazio nomeado
ausência declarada sem declaração do RT; com declaração, mostra
seção, σ, utilização e estado frente ao limite do RT. Exemplo
fictício não entra na folha. Soma-se às 11 folhas anteriores (12
no total). Na viewport, aba **Seções RT** sobre a mesma planta
com ficha (momentos 0,20/10,91/10,55 kN·m, axial 4,23 kN, total
93,32 kN, EST-06, seção/resistência/solo e preço ausentes); faixa
de abas compactada (fonte/ícone) para caber sem rolagem.

## Screenshot da viewport

`screenshots/desktop.png` (1440x900, SHA-256
`1472d9a0360ec26671c4ca3242d23a6fb47a8dfac94c96e27fed3a31676263ec`,
conferido visualmente): aba Seções RT ativa, planta técnica
inteira do lote 10x20 m, overlay de verificação sobre a casa e
ficha "Resistência e seções — RT declarado", Minerva contida,
selo anteprojeto/ART-RRT e atribuição OpenStreetMap (ODbL). É a
viewport do projeto, não painel.

## Testes

254 testes, todos passando (`evidencia-testes.txt`): 12 novos da
rodada 38 (demandas do federado, sem declaração tudo ausência sem
veredito, exemplo fictício flexão/flecha/diagonal/solo conferidos
à mão com recomputação independente, exemplo não aplicado ao
modelo, declaração parcial e fora do limite do RT, recusa sem
clamp sem alterar em 9 casos, propagação de demanda com
declaração, GUIDs/normas/ausências/proxy, orçamento sem preço,
folha EST-06 sem e com declaração, memória MD/JSON e viewport)
+ 242 de regressão das rodadas 20-37, sem alteração em testes
antigos. E2E desktop (`evidencia-screenshot.txt`): zero erro de
console, zero rede, zero bastidor, sem rolagem, planta inteira
(SVG 771x701); abas anteriores intactas e Seções RT com 0,20,
10,91 e 10,55 kN·m, 4,23 kN, 93,32 kN, EST-06 e ausências.

## Arquivos

- `resistencia_secoes.py` — verificação de seções com RT
  declarado (demanda do federado, fonte obrigatória, exemplo
  fictício separado).
- `pranchas_rodada38.py`,
  `pranchas/EST-06-secoes-rt-declarado.svg`,
  `memoria-resistencia-secoes.md`,
  `memoria-resistencia-secoes.json`.
- `propriedades.py` (ficha Resistência e seções),
  `gerar_viewport.py`, `index.html`, `gerar_screenshot.mjs` —
  ficha/aba/overlay/E2E novos.
- Base reaproveitada sem retrabalho: módulos das rodadas 20-37 e
  `identidade/`.
- `tests/test_rodada38.py` (+ 20-37), `evidencia-testes.txt`,
  `evidencia-screenshot.txt`, `screenshots/desktop.png`. **Sem
  push da rodada 38** (pacote pronto aguardando aprovação: 81
  arquivos de texto no mesmo padrão `docs/rodada38-26dez/`,
  incluindo as 12 pranchas SVG e as memórias MD/JSON; PNG fica
  local, conector só texto).

## Pronto comercial (estimativa honesta)

Aurion **~61% pronto, falta ~39%** (rodada 37: ~60%): a
verificação de seção agora existe como fluxo completo — demanda
do modelo, declaração do RT com fonte, aritmética e prancha —
mas seção/resistência reais seguem dependendo do RT; faltam
cálculo de todos os projetos/sistemas (outros materiais/vãos,
armadura/detalhamento, fundação com solo real), pranchas
executivas completas (detalhes, armadura, fachadas), IFC em viewer
real, SINAPI mensal importado, merge/check do PR#1,
instalação/cobrança, campos RT e validação com cliente.

## Pendências do dono

- **Check do PR#1:** segue 0 check runs após o push da rodada 37;
  CI não afirmado até aparecer check real.
- **Branding no frontend:** confirmar mapeamento e autorizar
  sobrescrever `frontend/public/branding/` com os SVG aprovados.
- **Nomes Topos/Janus:** seguem abertos.
- **Campos RT/fonte:** seção/material/resistência/E reais de
  caibro/escada/rampa/diagonal, área de apoio e solo, armadura,
  flambagem/ligações, combinações, além dos já abertos
  (deslocamento admissível, medida de campo e resolução do vão de
  700 mm, impermeabilização do rodapé, velocidade do local,
  aparelho/manual real, circuito do forno, carga real,
  bitola/proteção, preço/BDI com fonte e data).
- Push da rodada 38 quando aprovar; P0 restantes do roadmap
  (check PR#1, SINAPI mensal, SBOM) sem pular fila.
- Próximo lógico: pranchas executivas (detalhes/armadura/
  fachadas) ou armadura/detalhamento com RT declarado — decisão
  do dono na fila.

## Descartado

Merge, push da rodada 38 sem aprovação, clamp de declaração,
resistência/seção/solo inventados como tabela de norma, exemplo
fictício aplicado ao modelo ou à prancha, declaração sem fonte,
veredito/conformidade pelo software, armadura/flambagem afirmadas
sem RT, preço sem fonte, espelho de modelo por disciplina,
identidade pessoal no software, bastidor na tela, CI verde sem
check, vídeo/pool/Colab nesta rota, dado real/contato/gasto,
edição dos documentos compartilhados (roadmap/panorama/
aprendizado).
