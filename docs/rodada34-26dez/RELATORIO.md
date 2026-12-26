# Aurion BIM, rodada 34 de 26/12/2026

Duas entregas: (a) push aprovado do pacote da rodada 33 para o
PR#1 draft, conferido, sem merge; (b) rodada 34 local, sem push —
dimensionamento completo de outro sistema do projeto-tipo
(hidráulico Netuno água fria/esgoto/reservatório + elétrico
Jupiter circuito da tomada, memória conferível à mão) + pranchas
dimensionadas HID-02/ELE-02 e corte estrutural EST-02 no mesmo
modelo federado um GUID. CI não afirmado, sem merge, deploy,
contato, gasto ou dado real. Rota: Muse local, nada em pool ou
Colab.

Selo em tudo: anteprojeto; executivo só com responsável técnico
habilitado e ART/RRT. Cleber é projetista, nunca engenheiro ou
arquiteto. Software é ferramenta, o veredito é do profissional
habilitado. Campo sem fonte/RT sai declarado ausente, nunca
presumido. Identidade do produto vigente (grafite/aço, Minerva
âmbar), fora identidade pessoal Instagram/Cartografia do Passo,
tela limpa sem bastidor.

## (a) Push da rodada 33 — conferido, sem merge

- Repo `diaseng/aurion-bim`, PR#1 draft, branch
  `fase0/ci-sem-mascara-glb-gitignore`: head
  `17dae2f4124e9b56071d77e8f921a5ba18d554e9` →
  `8dc4c0f3a647eaf166e6296fb00eb1040d5e0262`, arquivos do PR
  294 → 339, commits 14 → 15, `draft=true`, `merged=false`,
  estado aberto (conferido via `pull_request_read` após o push;
  `docs/rodada33-26dez/calculo.py` relido nesse SHA).
- 45 arquivos UTF-8 em `docs/rodada33-26dez/` (caminho novo,
  conferida a ausência remota antes do push, nada sobrescrito;
  identidade já estava em `docs/identidade/` e não foi duplicada).
- Binário que o conector não sobe, nomeado e local:
  `rodada33-26dez/screenshots/desktop.png` (idem PNGs anteriores).
- Check runs do PR#1 antes e depois do push: **0**
  (`get_check_runs`, `total_count: 0`). CI não afirmado; primeiro
  check segue pendência do dono. Staging em
  `workspace/aurion-rodada33-push/` + registro de sync ao lado.

## (b) Rodada 34: hidráulico + elétrico completos e pranchas

`sistemas.py` sobre `calculo.modelo_caso_calculo()` intacto (um
GUID por instância, parede ancorada térreo→cobertura 2,80 m,
ambiente 3,60×2,40 m, lote-base Lavras 10×20; estrutural da
rodada 33 intacto, Md viga 18,144 kN·m). **Premissas declaradas
do caso fictício** para conferir a aritmética, não tabela de
norma nem recomendação: Q pia 0,25 L/s, velocidade alvo 1,0 m/s,
Hazen-Williams C=140, ramal 5,10 m do traçado HID-01, cota do
ponto 1,10 m, retorno 0,8, Manning n=0,013/declividade 2% seção
plena, consumo 150 L/pessoa·dia × 4 moradores × 2 dias; carga
2.000 W/127 V/fp 0,95, circuito 2,25 m em planta + altura da
parede, resistividade 0,0175 Ω·mm²/m, queda alvo 3%, densidade
declarada 6 A/mm², teto declarado do circuito 25 mm², uso
2 h/dia × 30 dias. Conta à mão (`memoria-sistemas.md`/`.json`,
15 passos com fórmula e substituição):

- **Água fria:** A=Q/v=2,5×10⁻⁴ m², D requerido contínuo
  **17,84 mm**; perda Hazen-Williams **0,403 mca**; gravidade
  2,80−1,10=1,70 mca; pressão residual **1,297 mca**.
- **Esgoto/reservatório:** Qe=0,20 L/s, D requerido Manning
  **25,94 mm**; volume requerido 4×150×2=**1.200 L**.
- **Elétrico:** I=2.000/(127×0,95)=**16,577 A**; L=2,25+2,80=
  5,05 m; seção por queda 0,769 mm², por densidade declarada
  2,763 mm², requerida contínua **2,763 mm²**; queda com a
  requerida **1,06 V (0,84%)**; energia do uso declarado
  120 kWh/mês.
- **Contínuo, nunca comercial presumido:** bitola/diâmetro
  comercial, volume comercial, proteção/disjuntor e quadro são
  `ausencia_declarada` campo RT/fabricante. **Comparações só com
  limite RT** (residual mínimo, velocidade máxima, queda máxima)
  nomeando a fonte; sem limite, ausência nos três. **Editar
  premissa** (carga 2.000→1.000 W, vazão 0,25→0,5 L/s) e **mover
  cobertura** 2,80→3,00 (gravidade 1,90 mca, residual 1,497 mca,
  circuito 5,25 m) propagam com os mesmos GUIDs. **Recusa sem
  clamp** sem alterar o modelo: residual negativo (ponto a
  2,79 m), seção acima do teto declarado (carga 100 kW), fator
  de potência >1, premissa não positiva/desconhecida.
- **Normas citadas sem tabela:** ABNT NBR 5626, 8160, 5410 e
  6492 (número e assunto; edição vigente e tabelas na cópia
  licenciada do RT). **Ausências declaradas:** vazão
  real/simultaneidade/rede, bitola/material/fabricante, água
  quente/ventilação, estrutura do reservatório, carga/demanda
  reais, seção comercial/proteção/quadro, aterramento/SPDA,
  preço/tarifa/BDI. **Quantitativo Saturno:** comprimento do
  ramal/circuito e volume requerido; bitola/proteção e
  preço/total/BDI ausentes, nunca zero. Matriz par a par: 6
  pares, GUIDs todos no modelo. Lavras na régua intacta (10×20
  unifamiliar; multifamiliar 300/12, certidão RT).

**Pranchas** (`pranchas_sistemas.py` → `pranchas/*.svg`, A3
paisagem, planta 1:20 declarada, eixos/cotas/carimbo Rev. R34,
GUIDs do mesmo modelo, selo anteprojeto e assinatura do
RT/ART-RRT vazia): **HID-02** hidráulico dimensionado (ramal
sólido D requerido, perda/residual, reservatório 1.200 L, esgoto
D requerido), **ELE-02** elétrico dimensionado (circuito sólido,
I/seção requerida/queda, quadro e aterramento ausência
declarada), **EST-02** corte AA estrutural (sapata −1,00/pilar/
viga/laje, níveis 0,00/2,80, resultados da rodada 33, detalhe de
armadura ausência declarada). Folhas renderizadas e conferidas
visualmente (textos sem estouro após correção). Na viewport, aba
**Pranchas** sobre a mesma planta com ficha atualizada (folhas
EST-01/02 · HID-01/02 · ELE-01/02, D 17,8 mm · 1,30 mca,
16,58 A · 2,76 mm², limites/bitola/proteção e preço ausentes).

## Screenshot da viewport

`screenshots/desktop.png` (1440×900, SHA-256
`e7c7d27bba351a8cd254b6c4b299af983f6c226c0736d7f3d0fdc4c0ecf29d86`,
conferido visualmente): aba Pranchas ativa, planta técnica
inteira do lote 10×20 m, overlay estrutural sobre a cozinha,
propriedades "Cálculo e pranchas — projeto-tipo" com hidráulica
e elétrica dimensionadas, Minerva contida, selo
anteprojeto/ART-RRT e atribuição OpenStreetMap (ODbL). É a
viewport do projeto, não painel.

## Testes

196 testes, todos passando (`evidencia-testes.txt`): 14 novos da
rodada 34 (ramal/perda/residual, esgoto/reservatório e elétrico
conferidos à mão com recomputação independente, comercial/
proteção ausência sem veredito, limite RT comparando e nomeando
fonte, GUIDs com estrutural da rodada 33 intacto, edição de
premissa e mover nível propagando, recusa sem clamp sem alterar,
normas/ausências/orçamento/matriz, 3 folhas mesmo GUID/selo RT
com valores na folha, memória MD/JSON, viewport) + 182 de
regressão das rodadas 20–33, sem alteração em testes antigos.
E2E desktop (`evidencia-screenshot.txt`): zero erro de console,
zero rede, zero bastidor, sem rolagem, planta inteira
(SVG 768×698); abas anteriores intactas e Pranchas com
HID-01/02, 17,8 mm, 16,58 A e ausências.

## Arquivos

- `sistemas.py` — dimensionamento hidráulico + elétrico completo.
- `pranchas_sistemas.py`, `pranchas/HID-02-*.svg`,
  `pranchas/ELE-02-*.svg`, `pranchas/EST-02-*.svg`,
  `memoria-sistemas.md`, `memoria-sistemas.json`.
- `propriedades.py` (ficha Pranchas), `gerar_viewport.py`,
  `index.html`, `gerar_screenshot.mjs` — ficha/E2E novos.
- Base reaproveitada sem retrabalho: módulos das rodadas 20–33 e
  `identidade/`.
- `tests/test_rodada34.py` (+ 20–33), `evidencia-testes.txt`,
  `evidencia-screenshot.txt`, `screenshots/desktop.png`. **Sem
  push da rodada 34** (pacote pronto aguardando aprovação: 53
  arquivos de texto no mesmo padrão `docs/rodada34-26dez/`,
  incluindo as 6 pranchas SVG e as memórias MD/JSON; PNG fica
  local, conector só texto).

## Pronto comercial (estimativa honesta)

Aurion **~55% pronto, falta ~45%** (rodada 33: ~53%):
hidráulico/elétrico do projeto-tipo e corte fechados nesta
fatia; faltam cálculo de todos os projetos/sistemas (vento,
cobertura/escada/rampa no caminho de carga, outros materiais),
pranchas executivas completas (detalhes, armadura, fachadas),
IFC em viewer real, SINAPI mensal importado, merge/check do
PR#1, instalação/cobrança, campos RT e validação com cliente.

## Pendências do dono

- **Check do PR#1:** segue 0 check runs após o push da rodada 33;
  CI não afirmado até aparecer check real.
- **Branding no frontend:** confirmar mapeamento e autorizar
  sobrescrever `frontend/public/branding/` com os SVG aprovados.
- **Nomes Topos/Janus:** seguem abertos.
- **Campos RT/fonte:** vazão/carga reais, bitola/seção comercial,
  proteção/quadro/aterramento, limites de pressão/velocidade/
  queda, além dos estruturais e demais já abertos (carga real,
  vento, armadura, solo, preço/BDI com fonte e data).
- Push da rodada 34 quando aprovar; P0 restantes do roadmap
  (check PR#1, SINAPI mensal, SBOM) sem pular fila.
- Próximo lógico: vento/ações horizontais e cobertura/escada/
  rampa no caminho de carga com premissa declarada, ou pranchas
  de fachada/detalhe no mesmo GUID — decisão do dono na fila.

## Descartado

Merge, push da rodada 34 sem aprovação, clamp de
premissa/diâmetro/seção, vazão/carga/limite inventados como
tabela de norma, conformidade/veredito pelo software,
bitola/proteção/quadro afirmados sem RT, preço/tarifa sem fonte,
espelho de modelo por disciplina, identidade pessoal no
software, bastidor na tela, CI verde sem check, vídeo/pool/Colab
nesta rota, dado real/contato/gasto, edição dos documentos
compartilhados (roadmap/panorama/aprendizado).
