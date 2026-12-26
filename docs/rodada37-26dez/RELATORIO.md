# Aurion BIM, rodada 37 de 26/12/2026

Duas entregas: (a) push aprovado do pacote da rodada 36 para o
PR#1 draft, conferido, sem merge; (b) rodada 37 local, sem push —
cobertura, escada e rampa no caminho de carga vertical, tudo no
mesmo modelo federado um GUID (lote-base Lavras 10x20), com prancha
EST-05. CI não afirmado, sem merge, deploy, contato, gasto ou dado
real. Rota: Muse local, nada em pool ou Colab.

Selo em tudo: anteprojeto; executivo só com responsável técnico
habilitado e ART/RRT. Cleber é projetista, nunca engenheiro ou
arquiteto. Software é ferramenta, o veredito é do profissional
habilitado; dimensionamento da solicitação calculado aqui,
resistência/seção/armadura são responsabilidade do RT. Campo sem
fonte/RT sai declarado ausente, nunca presumido. Identidade do
produto vigente (grafite/aço, Minerva âmbar contida), fora
identidade pessoal Instagram/Cartografia do Passo, tela limpa sem
bastidor.

## (a) Push da rodada 36 — conferido, sem merge

- Repo `diaseng/aurion-bim`, PR#1 draft, branch
  `fase0/ci-sem-mascara-glb-gitignore`: head
  `259fa3a6c357bd886e0f028cf0fd927abc1991d1` ->
  `e234793d2231e34471d7d33fa22a8c0c13c19c9c`, arquivos do PR
  453 -> 522, commits 17 -> 18, `draft=true`, `merged=false`,
  estado aberto (conferido via `pull_request_read` após o push;
  `docs/rodada36-26dez/contraventamento.py` relido nesse SHA).
- 69 arquivos UTF-8 em `docs/rodada36-26dez/` (caminho novo,
  conferida a ausência remota antes do push, nada sobrescrito;
  identidade já estava em `docs/identidade/` e não foi duplicada).
- Binário que o conector não sobe, nomeado e local:
  `rodada36-26dez/screenshots/desktop.png` (idem PNGs anteriores).
- Check runs do PR#1 após o push: **0** (`get_check_runs`,
  `total_count: 0`). CI não afirmado; primeiro check segue
  pendência do dono. Staging em `workspace/aurion-rodada36-push/`
  + registro de sync ao lado.

## (b) Rodada 37: caminho de carga vertical

**`carga_vertical.py`** sobre o federado das rodadas 20-36 intacto
(cobertura duas águas projeção 4,60x3,40 m, escada 15 degraus
projeção 4,20x0,90 m, rampa 2 lances + patamar desenvolvimento
8,70x1,20 m, parede ancorada 3,60x2,80 m). **Premissas declaradas
do caso fictício**, não tabela de norma: cobertura g 0,80 + q 0,50
kN/m2 sobre a projeção, 2 linhas de apoio repartindo igualmente,
caibros a cada 0,50 m declarados (contagem declarada
teto(comprimento/espaçamento)+1 por água); escada g 3,00 + q 2,50
kN/m2, lance biapoiado no vão horizontal; rampa g 2,00 + q 3,00
kN/m2, lances e patamar biapoiados declarados; sem combinações nem
ponderação (RT). Conta à mão (`memoria-carga-vertical.md`/`.json`,
17 passos com fórmula e substituição):

- **Cobertura:** carga total **20,332 kN**, reação por linha de
  apoio **10,166 kN**, carga linear no apoio **2,210 kN/m**,
  **11 caibros/água**, **0,924 kN/caibro**, momento do caibro
  **0,196 kN·m**.
- **Escada:** carga total **20,790 kN**, w **4,950 kN/m**, reação
  **10,395 kN/apoio**, momento máximo **10,915 kN·m**,
  **1,386 kN/degrau**.
- **Rampa:** carga total **52,200 kN** (lances 9,00 m2 + patamar
  1,44 m2), w do lance **6,000 kN/m**, reação **11,250 kN/apoio**,
  momento do lance **10,547 kN·m**, patamar 7,200 kN e momento
  **1,080 kN·m**.
- **Fundação:** reação total nomeada **93,322 kN**, com
  conferência da soma das reações fechando nos mesmos 93,322 kN;
  solo/sapata ausência declarada.

Comparações só com limite RT nomeando a fonte (carga linear da
cobertura, momentos de escada/rampa, total na fundação); sem
limite, ausência nos quatro. **Propagação:** mover o nível
cobertura 2,80 -> 3,00 m recalcula escada (17 degraus, 23,562 kN)
e total (96,094 kN) com os mesmos GUIDs; editar pisada, inclinação
da rampa ou inclinação do telhado reflete na solicitação (carga da
cobertura sobre a projeção, área inclinada separada). **Recusa sem
clamp** sem alterar o modelo: premissa não positiva, não numérica
ou desconhecida. Normas citadas sem tabela: ABNT NBR 6120, 8681,
6118, 7190/8800 conforme aplicável, 9050, 9077 conforme aplicável
e 6492. Ausências: resistência/seção/armadura, material/classe,
ligações/apoios reais, combinações/ponderação, flecha/vibração,
punção/cisalhamento/torção, carga horizontal de guarda-corpo,
sucção de vento na cobertura, peso de parede/laje/fundação fora
desta soma, solo/sapata, preço/BDI. Quantitativo Saturno: área
inclinada, 22 caibros declarados, 15 degraus, área da rampa;
seção/armadura/sapata e preço/total/BDI ausentes, nunca zero.
Matriz par a par: 6 pares, GUIDs todos no modelo. Proxy 240
triângulos na viewport, 15.000 no render. Lavras na régua intacta.

**Prancha** (`pranchas_rodada37.py`, A3 paisagem, 1:20 declarada,
carimbo Rev. R37, GUIDs do mesmo modelo, selo anteprojeto e
assinatura do RT/ART-RRT vazia): **EST-05** corte esquemático
cobertura/escada/rampa com cargas, reações e momentos,
seção/solo/sapata ausência declarada — soma-se às 10 folhas
anteriores (11 no total). Na viewport, aba **Carga vert.** sobre a
mesma planta (setas de carga + lance/patamar) com ficha atualizada
(20,33 kN, 2,21 kN/m, escada 10,91 kN·m, rampa 52,20 kN, total
93,32 kN, resistência/sapata e preço ausentes); faixa de abas
compactada (fonte/ícone) para caber sem rolagem.

## Screenshot da viewport

`screenshots/desktop.png` (1440x900, SHA-256
`83f956714efb953c72a5ec557398ef31b131a674bd7833f6815cd32e269d7173`,
conferido visualmente): aba Carga vert. ativa, planta técnica
inteira do lote 10x20 m, setas de carga sobre a casa e ficha
"Carga vertical — cobertura, escada e rampa", Minerva contida,
selo anteprojeto/ART-RRT e atribuição OpenStreetMap (ODbL). É a
viewport do projeto, não painel.

## Testes

242 testes, todos passando (`evidencia-testes.txt`): 14 novos da
rodada 37 (cobertura/escada/rampa conferidas à mão com
recomputação independente, total e conferência das reações, sem
limite sem veredito e com limite RT nomeando fonte, GUIDs com
contraventamento intacto, editar premissa recalculando, recusa sem
clamp sem alterar, mover nível propagando, editar geometria
propagando nos três sistemas, normas/ausências/proxy-render,
orçamento sem preço, matriz, folha EST-05 mesmo GUID/selo RT,
memória MD/JSON e viewport) + 228 de regressão das rodadas 20-36,
sem alteração em testes antigos. E2E desktop
(`evidencia-screenshot.txt`): zero erro de console, zero rede,
zero bastidor, sem rolagem, planta inteira (SVG 770x700); abas
anteriores intactas e Carga vert. com 20,33 kN, 10,91 kN·m,
52,20 kN, 93,32 kN, EST-05 e ausências.

## Arquivos

- `carga_vertical.py` — caminho de carga vertical completo.
- `pranchas_rodada37.py`,
  `pranchas/EST-05-carga-cobertura-escada-rampa.svg`,
  `memoria-carga-vertical.md`, `memoria-carga-vertical.json`.
- `propriedades.py` (ficha Carga vertical), `gerar_viewport.py`,
  `index.html`, `gerar_screenshot.mjs` — ficha/aba/overlay/E2E
  novos.
- Base reaproveitada sem retrabalho: módulos das rodadas 20-36 e
  `identidade/`.
- `tests/test_rodada37.py` (+ 20-36), `evidencia-testes.txt`,
  `evidencia-screenshot.txt`, `screenshots/desktop.png`. **Sem
  push da rodada 37** (pacote pronto aguardando aprovação: 75
  arquivos de texto no mesmo padrão `docs/rodada37-26dez/`,
  incluindo as 11 pranchas SVG e as memórias MD/JSON; PNG fica
  local, conector só texto).

## Pronto comercial (estimativa honesta)

Aurion **~60% pronto, falta ~40%** (rodada 36: ~59%): caminho de
carga vertical do projeto-tipo fechado nesta fatia (horizontal já
estava); faltam cálculo de todos os projetos/sistemas (outros
materiais/vãos, resistência/seções/armadura com RT, fundação com
solo), pranchas executivas completas (detalhes, armadura,
fachadas), IFC em viewer real, SINAPI mensal importado,
merge/check do PR#1, instalação/cobrança, campos RT e validação
com cliente.

## Pendências do dono

- **Check do PR#1:** segue 0 check runs após o push da rodada 36;
  CI não afirmado até aparecer check real.
- **Branding no frontend:** confirmar mapeamento e autorizar
  sobrescrever `frontend/public/branding/` com os SVG aprovados.
- **Nomes Topos/Janus:** seguem abertos.
- **Campos RT/fonte:** resistência/seção/armadura de
  caibro/escada/rampa, combinações, flecha, solo/sapata, sucção da
  cobertura, além dos já abertos (seção/ligações do
  contraventamento, deslocamento admissível, medida de campo e
  resolução do vão de 700 mm, impermeabilização do rodapé,
  velocidade do local, aparelho/manual real, circuito do forno,
  carga real, bitola/proteção, preço/BDI com fonte e data).
- Push da rodada 37 quando aprovar; P0 restantes do roadmap
  (check PR#1, SINAPI mensal, SBOM) sem pular fila.
- Próximo lógico: pranchas executivas (detalhes/armadura/
  fachadas) ou fundação com solo declarado — decisão do dono na
  fila.

## Descartado

Merge, push da rodada 37 sem aprovação, clamp de premissa,
resistência/seção/armadura/sapata inventadas como tabela de norma,
combinação/ponderação presumidas, conformidade/veredito pelo
software, carga de guarda-corpo/sucção afirmadas sem RT, preço sem
fonte, espelho de modelo por disciplina, identidade pessoal no
software, bastidor na tela, CI verde sem check, vídeo/pool/Colab
nesta rota, dado real/contato/gasto, edição dos documentos
compartilhados (roadmap/panorama/aprendizado).
