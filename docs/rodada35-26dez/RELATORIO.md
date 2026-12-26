# Aurion BIM, rodada 35 de 26/12/2026

Duas entregas: (a) push aprovado do pacote da rodada 34 para o
PR#1 draft, conferido, sem merge; (b) rodada 35 local, sem push —
próxima fatia do roadmap (vento/ações horizontais do projeto-tipo)
+ primeiro item viável da fila da cozinha (família torre quente
paramétrica com folga de aparelho declarada, tamponamento,
acabamento em camadas, fundo recalculando e plano de corte), tudo
no mesmo modelo federado um GUID, com pranchas EST-03/MAR-01. CI
não afirmado, sem merge, deploy, contato, gasto ou dado real.
Rota: Muse local, nada em pool ou Colab.

Selo em tudo: anteprojeto; executivo só com responsável técnico
habilitado e ART/RRT. Cleber é projetista, nunca engenheiro ou
arquiteto. Software é ferramenta, o veredito é do profissional
habilitado. Campo sem fonte/RT sai declarado ausente, nunca
presumido. Identidade do produto vigente (grafite/aço, Minerva
âmbar), fora identidade pessoal Instagram/Cartografia do Passo,
tela limpa sem bastidor. Análise da cozinha usada clean-room
(`cozinha-torre-quente-analise-26dez/ANALISE.md`): ideia genérica,
implementação própria, nada de texto/imagem/modelo copiado.

## (a) Push da rodada 34 — conferido, sem merge

- Repo `diaseng/aurion-bim`, PR#1 draft, branch
  `fase0/ci-sem-mascara-glb-gitignore`: head
  `8dc4c0f3a647eaf166e6296fb00eb1040d5e0262` →
  `44672ce5b322b237ae73dac37dbfbafe1f54ff02`, arquivos do PR
  339 → 392, commits 15 → 16, `draft=true`, `merged=false`,
  estado aberto (conferido via `pull_request_read` após o push;
  `docs/rodada34-26dez/sistemas.py` relido nesse SHA).
- 53 arquivos UTF-8 em `docs/rodada34-26dez/` (caminho novo,
  conferida a ausência remota antes do push, nada sobrescrito;
  identidade já estava em `docs/identidade/` e não foi duplicada).
- Binário que o conector não sobe, nomeado e local:
  `rodada34-26dez/screenshots/desktop.png` (idem PNGs anteriores).
- Check runs do PR#1 antes e depois do push: **0**
  (`get_check_runs`, `total_count: 0`). CI não afirmado; primeiro
  check segue pendência do dono. Staging em
  `workspace/aurion-rodada34-push/` + registro de sync ao lado.

## (b) Rodada 35: vento + torre quente

**Vento (`vento.py`)** sobre o federado das rodadas 33/34 intacto
(parede ancorada 3,60×2,80 m, ambiente 3,60×2,40 m, lote-base
Lavras 10×20; Nd do pilar da rodada 33 reaproveitado). **Premissas
declaradas do caso fictício**, não tabela de norma nem dado do
local: Vk 30 m/s, q=0,613·Vk², Ca fachada 1,2, sucção cobertura
−0,8, peso cobertura 0,50 kN/m². Conta à mão
(`memoria-vento-torre.md`/`.json`): q **551,7 N/m²**, fachada
10,08 m², força/cortante **6,673 kN**, tombamento **9,343 kN·m**,
excentricidade **0,388 m** contra Nd 24,08 kN, sucção 3,813 kN,
peso 4,320 kN, levantamento líquido **−0,507 kN**. Comparações só
com limite RT nomeando a fonte; sem limite, ausência nos três.
Editar Vk e mover cobertura propagam com os mesmos GUIDs. **Recusa
sem clamp** sem alterar o modelo: premissa não positiva/
desconhecida, sucção com sinal positivo, levantamento líquido
positivo (sucção vence o peso declarado). Normas citadas sem
tabela: ABNT NBR 6123, 8681, 6118 e 6492. Ausências: velocidade
básica do local e fatores, coeficientes reais, combinações,
contraventamento/diafragma, ancoragem, estabilidade global,
preço/BDI.

**Torre quente (`torre_quente.py`)** instanciada no federado,
hospedada na parede ancorada (GUID próprio, hospedeiro = parede).
Premissas declaradas do caso: torre 800×2100×600 mm, rodapé
150 mm, gaveteiro inferior 650 mm, basculante superior 450 mm,
**máscara calculada 850 mm** (editar o inferior recalcula a
máscara sem mudar a torre); aparelho fictício 595×595×550 mm com
**folga declarada** lateral 20 / superior 30 / traseira 40 mm e
fonte "manual fictício do caso — conferir o manual real do
fabricante com o RT"; vão necessário 635×625×590 mm cabe na
largura interna 764 mm/máscara/profundidade, sobras nomeadas.
**Sem folga/fonte: ausência declarada e nenhum encaixe afirmado**
(máscara e peças seguem calculadas). **Tamponamento** editável
peça a peça: faixa lateral econômica 70 mm (não lateral inteira),
faixa superior 70 mm, painel inferior inteiro, lateral encostada
na torre desligada sem peça, ajuste ±15 mm declarado (fora da
faixa recusa sem clamp). **Fundo** travessa/6/15/sem fundo
recalcula peças e fixação (15/14/14/13 peças). **Acabamento em
camadas**: geral externo Pau Ferro Natural / interno do grupo
Branco TX como cor declarada de referência brasileira, sem
textura de fabricante sem licença; individual só com confirmação.
**Plano de corte local** por acabamento/espessura, chapa declarada
em pé 1830×2750, kerf 4 mm, veio respeitado: **14 peças, 4
chapas, fita de borda 31,4 m**, nenhuma peça fora da chapa;
ferragens por regra declarada (3 pares de corrediça, 2
dobradiças, 4 puxadores perfil gola), modelo/carga ausência.
Circuito elétrico do forno conversa com Jupiter no mesmo GUID e
segue ausência declarada campo RT. Proxy leve 420 triângulos na
viewport, 30.000 no render. Normas citadas sem tabela: ABNT NBR
14033, 15316, 14810, 5410 e 6492. Quantitativo Saturno:
peças/chapas/fita; aparelho/ferragem/circuito e preço/total/BDI
ausentes, nunca zero. Matrizes par a par vento e torre: 6 pares
cada, GUIDs todos no modelo. Lavras na régua intacta.

**Pranchas** (`pranchas_rodada35.py` → `pranchas/*.svg`, A3
paisagem, 1:20 declarada, carimbo Rev. R35, GUIDs do mesmo
modelo, selo anteprojeto e assinatura do RT/ART-RRT vazia):
**EST-03** fachada/vento (q, força/cortante, tombamento,
excentricidade, sucção líquida, ancoragem/contraventamento
ausência declarada) e **MAR-01** elevação da torre (máscara 850,
folga declarada, tamponamento, fundo, acabamento, circuito
ausência declarada) — somam-se às 6 folhas anteriores. Na
viewport, aba **Vento e torre** sobre a mesma planta (setas de
vento na fachada + torre na cozinha) com ficha atualizada
(6,67 kN · 9,34 kN·m, máscara 850 mm, 14 peças · 4 chapas,
limites/ancoragem/aparelho e preço ausentes).

## Screenshot da viewport

`screenshots/desktop.png` (1440×900, SHA-256
`b39c451085bbc2c2089303f45169010301bc4f78dd05d41908ba991c4172caf9`,
conferido visualmente): aba Vento e torre ativa, planta técnica
inteira do lote 10×20 m, setas de vento e torre quente na
cozinha, propriedades "Vento e torre quente — projeto-tipo",
Minerva contida, selo anteprojeto/ART-RRT e atribuição
OpenStreetMap (ODbL). É a viewport do projeto, não painel.

## Testes

212 testes, todos passando (`evidencia-testes.txt`): 16 novos da
rodada 35 (vento e sucção conferidos à mão com recomputação
independente, sem limite sem veredito e com limite RT nomeando
fonte, GUIDs com sistemas da rodada 34 intactos, editar premissa
e mover nível propagando, recusa sem clamp sem alterar nos dois
módulos, máscara/vão à mão, sem folga ausência sem encaixe,
editar inferior recalcula máscara mesmo GUID, tamponamento e
acabamento em camadas com confirmação, fundo recalculando
peças/ferragens, plano de corte/quantitativo sem preço, normas/
ausências/proxy-render, folhas EST-03/MAR-01 mesmo GUID/selo RT,
memória MD/JSON e viewport) + 196 de regressão das rodadas 20–34,
sem alteração em testes antigos. E2E desktop
(`evidencia-screenshot.txt`): zero erro de console, zero rede,
zero bastidor, sem rolagem, planta inteira (SVG 768×698); abas
anteriores intactas e Vento e torre com 6,67 kN, 850 mm, 14
peças, EST-03 e ausências.

## Arquivos

- `vento.py` — ações horizontais de vento do projeto-tipo.
- `torre_quente.py` — família torre quente paramétrica completa.
- `pranchas_rodada35.py`, `pranchas/EST-03-vento-fachada.svg`,
  `pranchas/MAR-01-torre-quente.svg`, `memoria-vento-torre.md`,
  `memoria-vento-torre.json`.
- `propriedades.py` (ficha Vento e torre), `gerar_viewport.py`,
  `index.html`, `gerar_screenshot.mjs` — ficha/aba/overlay/E2E novos.
- Base reaproveitada sem retrabalho: módulos das rodadas 20–34 e
  `identidade/`.
- `tests/test_rodada35.py` (+ 20–34), `evidencia-testes.txt`,
  `evidencia-screenshot.txt`, `screenshots/desktop.png`. **Sem
  push da rodada 35** (pacote pronto aguardando aprovação: 61
  arquivos de texto no mesmo padrão `docs/rodada35-26dez/`,
  incluindo as 8 pranchas SVG e as memórias MD/JSON; PNG fica
  local, conector só texto).

## Pronto comercial (estimativa honesta)

Aurion **~57% pronto, falta ~43%** (rodada 34: ~55%): vento do
projeto-tipo e torre quente da fila da cozinha fechados nesta
fatia; faltam cálculo de todos os projetos/sistemas
(contraventamento/caminho de carga horizontal, cobertura/escada/
rampa no caminho de carga, outros materiais), demais itens da
fila da cozinha (resumo da sala inteira, vão até a parede como
cota viva, rodapé de alvenaria no projeto, nicho variante),
pranchas executivas completas (detalhes, armadura, fachadas),
IFC em viewer real, SINAPI mensal importado, merge/check do
PR#1, instalação/cobrança, campos RT e validação com cliente.

## Pendências do dono

- **Check do PR#1:** segue 0 check runs após o push da rodada 34;
  CI não afirmado até aparecer check real.
- **Branding no frontend:** confirmar mapeamento e autorizar
  sobrescrever `frontend/public/branding/` com os SVG aprovados.
- **Nomes Topos/Janus:** seguem abertos.
- **Campos RT/fonte:** velocidade básica do local/coeficientes/
  combinações/ancoragem, aparelho real e manual/folga real,
  circuito do forno, medida de campo/vão até a parede, além dos
  já abertos (carga real, armadura, solo, bitola/proteção,
  preço/BDI com fonte e data).
- Push da rodada 35 quando aprovar; P0 restantes do roadmap
  (check PR#1, SINAPI mensal, SBOM) sem pular fila.
- Próximo lógico: contraventamento/caminho de carga horizontal e
  cobertura/escada/rampa no caminho de carga, ou resumo da sala
  inteira da cozinha + vão até a parede cota viva — decisão do
  dono na fila.

## Descartado

Merge, push da rodada 35 sem aprovação, clamp de
premissa/máscara/folga/ajuste, velocidade/coeficiente/folga
inventados como tabela de norma ou manual real, conformidade/
veredito pelo software, ancoragem/contraventamento/aparelho/
circuito afirmados sem RT, textura de fabricante sem licença,
cópia do tutorial analisado, preço sem fonte, espelho de modelo
por disciplina, identidade pessoal no software, bastidor na
tela, CI verde sem check, vídeo/pool/Colab nesta rota, dado
real/contato/gasto, edição dos documentos compartilhados
(roadmap/panorama/aprendizado).
