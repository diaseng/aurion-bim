# Aurion BIM, rodada 33 de 26/12/2026

Duas entregas: (a) push aprovado do pacote da rodada 32 para o
PR#1 draft, conferido, sem merge; (b) rodada 33 local, sem push —
cálculo estrutural/dimensionamento completo do projeto-tipo
(cadeia laje→viga→pilar→sapata com memória conferível à mão) +
pranchas técnicas por disciplina (EST-01 estrutural, HID-01
hidráulico, ELE-01 elétrico) no mesmo modelo federado um GUID,
fila nomeada no aprendizado da rodada 32. CI não afirmado, sem
merge, deploy, contato, gasto ou dado real. Rota: Muse local,
nada em pool ou Colab.

Selo em tudo: anteprojeto; executivo só com responsável técnico
habilitado e ART/RRT. Cleber é projetista, nunca engenheiro ou
arquiteto. Software é ferramenta, o veredito é do profissional
habilitado. Campo sem fonte/RT sai declarado ausente, nunca
presumido. Identidade do produto vigente (grafite/aço, Minerva
âmbar), fora identidade pessoal Instagram/Cartografia do Passo,
tela limpa sem bastidor.

## (a) Push da rodada 32 — conferido, sem merge

- Repo `diaseng/aurion-bim`, PR#1 draft, branch
  `fase0/ci-sem-mascara-glb-gitignore`: head
  `e3717afd952aee2d061c4576530c755a8c19c12d` →
  `17dae2f4124e9b56071d77e8f921a5ba18d554e9`, arquivos do PR
  257 → 294, commits 13 → 14, `draft=true`, `merged=false`,
  estado aberto (conferido via `pull_request_read` após o push;
  `docs/rodada32-26dez/rampa.py` relido nesse SHA).
- 37 arquivos UTF-8 em `docs/rodada32-26dez/` (caminho novo,
  conferida a ausência remota antes do push, nada sobrescrito;
  identidade já estava em `docs/identidade/` e não foi duplicada).
- Binário que o conector não sobe, nomeado e local:
  `rodada32-26dez/screenshots/desktop.png` (idem PNGs anteriores).
- Check runs do PR#1 antes e depois do push: **0**
  (`get_check_runs`, `total_count: 0`). CI não afirmado; primeiro
  check segue pendência do dono. Staging em
  `workspace/aurion-rodada32-push/`.

## (b) Rodada 33: cálculo completo do projeto-tipo + pranchas

`calculo.py` sobre `rampa.modelo_caso_rampa()` intacto (um GUID
por instância, parede ancorada térreo→cobertura 2,80 m, ambiente
3,60×2,40 m, lote-base Lavras 10×20). Cadeia completa do
subsistema declarado: laje → 2 vigas vão 3,60 m → 4 pilares →
4 sapatas 0,80×0,80 m. **Premissas declaradas do caso fictício**
para conferir a aritmética, não tabela de norma nem recomendação:
g=3,0 e q=2,0 kN/m², ponderação 1,4/1,4, peso do concreto
25 kN/m³, fck=25 MPa, fyk=500 MPa, γc=1,4, γs=1,15, bloco
retangular simplificado α=0,85/λ=0,8, braço da laje e treliça de
cisalhamento 0,9d, E=25.000 MPa, d viga 0,36 m / laje 0,09 m,
viga biapoiada, faixa de laje de 1 m no menor vão, comprimento de
flambagem do pilar = altura entre níveis. Conta à mão
(`memoria-calculo.md`/`.json`, 20 passos com fórmula e
substituição):

- **Ações/laje:** pk=5,0, pd=7,0 kN/m²; total 43,2 kN (k) /
  60,48 kN (d) em 8,64 m²; faixa de 1 m vão 2,40 m:
  Md=7,0×2,40²/8=**5,04 kN·m/m**, As=**1,431 cm²/m**.
- **Viga 20×40:** tributária 1,20 m + peso próprio 2,0 kN/m →
  wk=8,0, wd=11,2 kN/m; R=**20,16 kN**, Md=11,2×3,60²/8=
  **18,144 kN·m**; bloco declarado → x=0,0213 m, x/d=0,059,
  As=**1,187 cm²**, estribo Asw/s=**1,431 cm²/m**, flecha elástica
  seção bruta **0,656 mm**.
- **Pilar 20×20 h=2,80:** Nd=20,16+1,4×2,80=**24,08 kN**
  (Nk=17,20 kN), σ média 0,602 MPa, esbeltez λ=48,5; parcela de
  concreto α·fcd·Ac=607,1 kN nomeada como não-veredito
  (excentricidade/2ª ordem/armadura ausência RT).
- **Sapata 80×80:** qk=(17,20+6,40)/0,64=**36,87 kPa**. Área
  requerida só com tensão admissível do RT/geotecnia: com
  σadm fictícia de 100 kPa, A=0,236 m², lado 0,486 m; sem o campo,
  ausência declarada e nenhum veredito.
- **Comparações só com limite RT fornecido** (flecha, x/d, solo),
  nomeando a fonte; sem limite, `ausencia_declarada` nos três.
  **Editar premissa** (q 2,0→3,0: pd 8,4, Md viga 20,866) e
  **mover cobertura** 2,80→3,00 (Nd pilar 24,36, λ 51,96)
  propagam com os mesmos GUIDs. **Recusa sem clamp** sem alterar
  o modelo: premissa não positiva/desconhecida, momento que não
  fecha na seção (g=200), sapata requerida sobreposta
  (σadm=5 kPa), altura útil maior que a seção.
- **Normas citadas sem tabela:** ABNT NBR 6118, 6120, 8681, 6122,
  6123, 15575 e 6492 (número e assunto; edição vigente e tabelas
  na cópia licenciada do RT). **Ausências declaradas:** carga de
  uso real/combinações, vento/sismo, parede/cobertura/escada/
  rampa neste caminho de carga, armadura mínima/bitola/
  espaçamento/ancoragem, cobrimento/fissuração/limite de flecha,
  excentricidade/2ª ordem, sondagem/solo/recalque, preço/BDI.
- **Quantitativo Saturno:** área de aço requerida (viga/laje/
  estribo); massa em kg ausência declarada sem bitola do RT;
  preço/total/BDI ausentes, nunca zero. Matriz par a par: 6 pares
  (cálculo×arquitetura/laje/fundação/orçamento, pranchas×
  hidráulica/elétrica), GUIDs todos no modelo. Lavras na régua
  intacta (10×20 unifamiliar; multifamiliar 300/12, certidão RT).

**Pranchas** (`pranchas.py` → `pranchas/*.svg`, A3 paisagem
420×297 mm, planta 1:20 declarada, eixos 1/2/A/B, cotas
3,60/2,40, carimbo com folha/revisão/escala, GUIDs do mesmo
modelo, selo anteprojeto e campo de assinatura do RT/ART-RRT
vazio): **EST-01** estrutural (sapatas tracejadas, pilares, vigas,
vigotas, resultados do cálculo na folha; NBR 6492/6118/6120/
8681/6122), **HID-01** hidráulico (ponto de água da pia, ramal
tracejado sem diâmetro/vazão, reservatório e esgoto ausência
declarada; NBR 5626/8160), **ELE-01** elétrico (tomada, circuito
tracejado sem carga/condutor/proteção, quadro e aterramento/SPDA
ausência declarada; NBR 5410). Prancha EST-01 renderizada e
conferida visualmente (carimbo, cotas e notas legíveis, sem
sobreposição). Na viewport, aba **Pranchas** clicável sobre a
mesma planta (overlay folha/vigas/pilares) com ficha própria
(`propriedades.fichas_pranchas`); abas apertadas (padding 4→2 px,
fonte 12 px, ícone 14 px) para a 18ª aba caber sem rolagem.

## Screenshot da viewport

`screenshots/desktop.png` (1440×900, SHA-256
`0db74253cf1334f4979f35ac3ef30f4115f3ee6577a51bff14305d5a71c69841`,
conferido visualmente): aba Pranchas ativa, planta técnica
inteira do lote 10×20 m, overlay da folha estrutural sobre a
cozinha, propriedades "Cálculo e pranchas — projeto-tipo"
(Md 18,14 kN·m · As 1,19 cm², Nd 24,08 kN · 36,9 kPa, folhas
EST-01/HID-01/ELE-01 1:20, limites/solo/veredito, carga real e
preço ausentes declarados), Minerva contida, selo
anteprojeto/ART-RRT e atribuição OpenStreetMap (ODbL). É a
viewport do projeto, não painel.

## Testes

182 testes, todos passando (`evidencia-testes.txt`): 21 novos da
rodada 33 (ações/laje/viga/bloco/flecha/pilar/sapata conferidos à
mão com recomputação independente, sem limite RT sem veredito,
com limite RT comparando e nomeando fonte, limite abaixo acusando,
GUIDs com rodada 32 intacta, edição de premissa e mover nível
propagando, recusa sem clamp sem alterar, normas/ausências,
orçamento sem preço/kg, matriz, 3 pranchas mesmo GUID/selo RT,
memória MD/JSON, viewport) + 161 de regressão das rodadas 20–32,
sem alteração em testes antigos. E2E desktop
(`evidencia-screenshot.txt`): zero erro de console, zero rede,
zero bastidor, sem rolagem, planta inteira (SVG 768×698); abas
anteriores intactas e Pranchas com 18,14 kN·m, 1,19 cm², EST-01
e ausências.

## Arquivos

- `calculo.py` — cadeia estrutural completa do projeto-tipo.
- `pranchas.py`, `pranchas/EST-01-estrutural.svg`,
  `pranchas/HID-01-hidraulico.svg`, `pranchas/ELE-01-eletrico.svg`,
  `memoria-calculo.md`, `memoria-calculo.json`.
- `propriedades.py` (+`fichas_pranchas`), `gerar_viewport.py`,
  `index.html` — aba e overlay novos.
- Base reaproveitada sem retrabalho: módulos das rodadas 20–32 e
  `identidade/`.
- `tests/test_rodada33.py` (+ 20–32), `gerar_screenshot.mjs`,
  `evidencia-testes.txt`, `evidencia-screenshot.txt`,
  `screenshots/desktop.png`. **Sem push da rodada 33** (pacote
  pronto aguardando aprovação: 45 arquivos de texto no mesmo
  padrão `docs/rodada33-26dez/`, incluindo as 3 pranchas SVG e a
  memória MD/JSON; PNG fica local, conector só texto).

## Pronto comercial (estimativa honesta)

Aurion **~53% pronto, falta ~47%** (rodada 32: ~50%): cálculo/
dimensionamento do projeto-tipo e pranchas por disciplina
fechados nesta fatia; faltam cálculo de todos os projetos/
sistemas (vento, outros materiais, lajes/vigas contínuas),
pranchas executivas completas (cortes, detalhes, armadura),
IFC em viewer real, SINAPI mensal importado, merge/check do
PR#1, instalação/cobrança, campos RT e validação com cliente.

## Pendências do dono

- **Check do PR#1:** segue 0 check runs após o push da rodada 32;
  CI não afirmado até aparecer check real.
- **Branding no frontend:** confirmar mapeamento e autorizar
  sobrescrever `frontend/public/branding/` com os SVG aprovados.
- **Nomes Topos/Janus:** seguem abertos.
- **Campos RT/fonte:** carga de uso real/combinações, vento,
  armadura mínima/bitola/cobrimento, limite de flecha, 2ª ordem
  do pilar, sondagem/tensão admissível do solo, diâmetro/vazão
  hidráulicos, carga/circuito/quadro elétricos, preço/BDI com
  fonte e data, além dos já abertos das rodadas anteriores.
- Push da rodada 33 quando aprovar; P0 restantes do roadmap
  (check PR#1, SINAPI mensal, SBOM) sem pular fila.
- Próximo lógico: estender o cálculo aos demais sistemas do
  projeto-tipo (vento/ações horizontais com premissa declarada,
  cobertura/escada/rampa no caminho de carga) ou pranchas de
  corte/detalhe no mesmo GUID — decisão do dono na fila.

## Descartado

Merge, push da rodada 33 sem aprovação, clamp de premissa/seção/
sapata, carga/fck/limite/solo inventados como tabela de norma,
conformidade/veredito pelo software, armadura/bitola/diâmetro/
circuito afirmados sem RT, massa de aço em kg sem bitola, preço
sem fonte, espelho de modelo por disciplina, identidade pessoal
no software, bastidor na tela, CI verde sem check,
vídeo/pool/Colab nesta rota, dado real/contato/gasto, edição dos
documentos compartilhados (roadmap/panorama/aprendizado).
