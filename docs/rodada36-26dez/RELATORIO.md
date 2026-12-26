# Aurion BIM, rodada 36 de 26/12/2026

Duas entregas: (a) push aprovado do pacote da rodada 35 para o
PR#1 draft, conferido, sem merge; (b) rodada 36 local, sem push —
contraventamento/caminho de carga horizontal + resto da fila da
cozinha (resumo da sala inteira por grupo, vão até a parede como
cota viva, rodapé de alvenaria no projeto, nicho variante), tudo no
mesmo modelo federado um GUID, com pranchas EST-04/MAR-02. CI não
afirmado, sem merge, deploy, contato, gasto ou dado real.
Rota: Muse local, nada em pool ou Colab.

Selo em tudo: anteprojeto; executivo só com responsável técnico
habilitado e ART/RRT. Cleber é projetista, nunca engenheiro ou
arquiteto. Software é ferramenta, o veredito é do profissional
habilitado; dimensionamento da solicitação calculado aqui,
resistência/seção/ligações são responsabilidade do RT. Campo sem
fonte/RT sai declarado ausente, nunca presumido. Identidade do
produto vigente (grafite/aço, Minerva âmbar), fora identidade
pessoal Instagram/Cartografia do Passo, tela limpa sem bastidor.
Análise da cozinha usada clean-room
(`cozinha-torre-quente-analise-26dez/ANALISE.md`): ideia genérica,
implementação própria, nada copiado.

## (a) Push da rodada 35 — conferido, sem merge

- Repo `diaseng/aurion-bim`, PR#1 draft, branch
  `fase0/ci-sem-mascara-glb-gitignore`: head
  `44672ce5b322b237ae73dac37dbfbafe1f54ff02` →
  `259fa3a6c357bd886e0f028cf0fd927abc1991d1`, arquivos do PR
  392 → 453, commits 16 → 17, `draft=true`, `merged=false`,
  estado aberto (conferido via `pull_request_read` após o push;
  `docs/rodada35-26dez/vento.py` relido nesse SHA).
- 61 arquivos UTF-8 em `docs/rodada35-26dez/` (caminho novo,
  conferida a ausência remota antes do push, nada sobrescrito;
  identidade já estava em `docs/identidade/` e não foi duplicada).
- Binário que o conector não sobe, nomeado e local:
  `rodada35-26dez/screenshots/desktop.png` (idem PNGs anteriores).
- Check runs do PR#1 antes e depois do push: **0**
  (`get_check_runs`, `total_count: 0`). CI não afirmado; primeiro
  check segue pendência do dono. Staging em
  `workspace/aurion-rodada35-push/` + registro de sync ao lado.

## (b) Rodada 36: contraventamento + cozinha inteira

**Contraventamento (`contraventamento.py`)** sobre o federado das
rodadas 33–35 intacto (vento 6,673 kN / 9,343 kN·m, parede ancorada
3,60×2,80 m, ambiente 3,60×2,40 m, lote-base Lavras 10×20).
**Premissas declaradas do caso fictício**, não tabela de norma:
2 linhas repartindo o cortante (rigidez igual declarada), painel
3,60×2,80 m, 1 diagonal ativa por linha (a outra do X nomeada, sem
contar duas vezes), diafragma 2,40 m, rigidez declarada
5.000 kN/m/linha só para estimar deslocamento. Conta à mão
(`memoria-contraventamento-sala.md`/`.json`): fluxo no diafragma
**2,780 kN/m**, cortante/linha **3,337 kN**, diagonal **4,561 m** a
**37,87°**, axial de tração **4,227 kN**, componente vertical
**2,595 kN**, binário de tombamento na fundação **2,595 kN**,
deslocamento estimado **0,667 mm**, soma das linhas conferindo os
6,673 kN. Comparações só com limite RT nomeando a fonte; sem
limite, ausência nos três. Editar nº de linhas recalcula com o
mesmo GUID. **Recusa sem clamp** sem alterar o modelo: premissa não
positiva/desconhecida, nº de linhas não inteiro. Normas citadas
sem tabela: ABNT NBR 6123, 8681, 6118, 8800 (conforme aplicável) e
6492. Ausências: material/seção/resistência, ligações/ancoragem,
combinações, rigidez real do diafragma/coletores, estabilidade
global/2ª ordem/torção, deslocamento admissível, preço/BDI.
Proxy 180 triângulos na viewport, 12.000 no render.

**Cozinha sala inteira (`cozinha_sala.py`)** no mesmo federado,
parede de 3.600 mm, premissas declaradas do caso: inferiores
balcão 800 + gaveteiro 500 + balcão 800 ao lado da torre 800
(soma **2.900 mm**), superiores 2 basculantes 800×700×350 base a
1.500 mm com nicho 500 entre eles (soma 2.100 mm). **Vão até a
parede como cota viva**: inferiores **700 mm** (alerta declarado
300 mm — estado de alerta nomeado, resolver aumentando módulo ou
distância é decisão do dono/marceneiro, nunca autocorreção) e
superiores 1.500 mm; editar módulo recalcula o vão com os mesmos
GUIDs; soma maior que a parede **recusa sem clamp** sem alterar o
modelo. **Resumo por grupo** (inferiores / superiores+nicho /
torre, peças da torre vindas da memória da rodada 35): **7
módulos, 59 peças, 9 chapas, fita de borda 93,2 m**, plano de corte
local por grupo com veio/kerf, ferragens contadas por regra
declarada (27 itens; modelo/carga ausência). **Nicho variante**
500×**730**×**368** mm (30 mm mais alto e 18 mm à frente dos
vizinhos), sem portas, 2 prateleiras, acabamento individual Pau
Ferro interno só com confirmação declarada (sem confirmação:
ausência). **Rodapé de alvenaria como elemento do projeto**
(GUID próprio, hospedado na parede): 2,90 m × 150 mm × 100 mm
declarados, recuo 50 mm, volume **0,0435 m³**, revestimento
0,435 m², impermeabilização ausência declarada. Normas citadas
sem tabela: ABNT NBR 14033, 15316, 14810, 5410 e 6492.
Quantitativo Saturno: peças/chapas/fita/rodapé; aparelho/
ferragem/circuito/coifa e preço/total/BDI ausentes, nunca zero.
Matrizes par a par contraventamento e sala: 6 pares cada, GUIDs
todos no modelo. Lavras na régua intacta. Fila da cozinha da
análise fechada nos 5 itens (torre, tamponamento/fundo,
acabamento em camadas, resumo/plano por grupo, vão vivo + rodapé).

**Pranchas** (`pranchas_rodada36.py` → `pranchas/*.svg`, A3
paisagem, 1:20 declarada, carimbo Rev. R36, GUIDs do mesmo
modelo, selo anteprojeto e assinatura do RT/ART-RRT vazia):
**EST-04** elevação do painel em X (diagonal/axial/fluxo/binário,
seção/ligações ausência declarada) e **MAR-02** elevação da
cozinha inteira (vão vivo 700 mm com alerta, nicho, rodapé de
alvenaria, medida de campo ausência declarada) — somam-se às 8
folhas anteriores (10 no total). Na viewport, aba **Contravent.**
sobre a mesma planta (X na cozinha + módulos + vão vivo) com ficha
atualizada (6,67 kN · 3,34 kN/linha, axial 4,23 kN, 59 peças ·
9 chapas, vão 700 mm, seção/medida de campo e preço ausentes).

## Screenshot da viewport

`screenshots/desktop.png` (1440×900, SHA-256
`7a7a7c766782266b9b244fab2ef6617a79eb59ebea1669a02902c0350d5df8b6`,
conferido visualmente): aba Contravent. ativa, planta técnica
inteira do lote 10×20 m, X de contraventamento e cozinha inteira
com vão vivo de 700 mm, propriedades "Contraventamento e cozinha
inteira — projeto-tipo", Minerva contida, selo anteprojeto/ART-RRT
e atribuição OpenStreetMap (ODbL). É a viewport do projeto, não
painel.

## Testes

228 testes, todos passando (`evidencia-testes.txt`): 16 novos da
rodada 36 (contraventamento conferido à mão com recomputação
independente, sem limite sem veredito e com limite RT nomeando
fonte, GUIDs com vento/torre intactos, editar linhas recalculando,
recusa sem clamp sem alterar nos dois módulos, resumo/vão à mão,
alerta e editar módulo recalculando o vão, vão negativo recusado,
nicho destaque/confirmação, rodapé de alvenaria, plano de corte
por grupo sem preço, normas/ausências/proxy-render, matrizes,
folhas EST-04/MAR-02 mesmo GUID/selo RT, memória MD/JSON e
viewport) + 212 de regressão das rodadas 20–35, sem alteração em
testes antigos. E2E desktop (`evidencia-screenshot.txt`): zero
erro de console, zero rede, zero bastidor, sem rolagem, planta
inteira (SVG 768×698); abas anteriores intactas e Contravent. com
6,67 kN, 4,23 kN, 59 peças, 700 mm, EST-04 e ausências.

## Arquivos

- `contraventamento.py` — caminho de carga horizontal completo.
- `cozinha_sala.py` — sala inteira, vão vivo, nicho, rodapé.
- `pranchas_rodada36.py`, `pranchas/EST-04-contraventamento.svg`,
  `pranchas/MAR-02-cozinha-sala-inteira.svg`,
  `memoria-contraventamento-sala.md`,
  `memoria-contraventamento-sala.json`.
- `propriedades.py` (ficha Contraventamento e sala),
  `gerar_viewport.py`, `index.html`, `gerar_screenshot.mjs` —
  ficha/aba/overlay/E2E novos.
- Base reaproveitada sem retrabalho: módulos das rodadas 20–35 e
  `identidade/`.
- `tests/test_rodada36.py` (+ 20–35), `evidencia-testes.txt`,
  `evidencia-screenshot.txt`, `screenshots/desktop.png`. **Sem
  push da rodada 36** (pacote pronto aguardando aprovação: 69
  arquivos de texto no mesmo padrão `docs/rodada36-26dez/`,
  incluindo as 10 pranchas SVG e as memórias MD/JSON; PNG fica
  local, conector só texto).

## Pronto comercial (estimativa honesta)

Aurion **~59% pronto, falta ~41%** (rodada 35: ~57%):
contraventamento do projeto-tipo e fila da cozinha fechados nesta
fatia; faltam cálculo de todos os projetos/sistemas
(cobertura/escada/rampa no caminho de carga, outros materiais,
resistência/seções com RT), pranchas executivas completas
(detalhes, armadura, fachadas), IFC em viewer real, SINAPI mensal
importado, merge/check do PR#1, instalação/cobrança, campos RT e
validação com cliente.

## Pendências do dono

- **Check do PR#1:** segue 0 check runs após o push da rodada 35;
  CI não afirmado até aparecer check real.
- **Branding no frontend:** confirmar mapeamento e autorizar
  sobrescrever `frontend/public/branding/` com os SVG aprovados.
- **Nomes Topos/Janus:** seguem abertos.
- **Campos RT/fonte:** seção/material/ligações do
  contraventamento, deslocamento admissível, medida de campo e
  resolução do vão de 700 mm, impermeabilização do rodapé, além
  dos já abertos (velocidade do local, aparelho/manual real,
  circuito do forno, carga real, armadura, solo, bitola/proteção,
  preço/BDI com fonte e data).
- Push da rodada 36 quando aprovar; P0 restantes do roadmap
  (check PR#1, SINAPI mensal, SBOM) sem pular fila.
- Próximo lógico: cobertura/escada/rampa no caminho de carga, ou
  pranchas executivas (detalhes/armadura/fachadas) — decisão do
  dono na fila.

## Descartado

Merge, push da rodada 36 sem aprovação, clamp de
premissa/linhas/vão, autocorreção do vão vivo, seção/resistência/
ligação inventadas como tabela de norma, conformidade/veredito
pelo software, medida de campo/aparelho/circuito afirmados sem RT,
textura de fabricante sem licença, cópia do tutorial analisado,
preço sem fonte, espelho de modelo por disciplina, identidade
pessoal no software, bastidor na tela, CI verde sem check,
vídeo/pool/Colab nesta rota, dado real/contato/gasto, edição dos
documentos compartilhados (roadmap/panorama/aprendizado).
