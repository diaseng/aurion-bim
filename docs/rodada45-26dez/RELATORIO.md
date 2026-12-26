# Aurion BIM, rodada 45 de 26/12/2026

Duas entregas: (a) push aprovado da rodada 44 para o PR#1 draft,
conferido, sem merge; (b) rodada 45 local, sem push — cálculo
completo RT consolidado por disciplinas (limites de serviço
declarados + consolidado EST/HID/ELE/ARQ), pranchas ABNT
EST-12/HID-04/ELE-04/ARQ-02/CAL-03 e índice R45 de 27 folhas, no
mesmo federado um GUID, lote-base Lavras 10x20. CI não afirmado,
sem merge, deploy, contato, gasto ou dado real. Rota: Muse local;
código do produto é sensível e não foi ao pool nem ao Colab.

Selo em tudo: anteprojeto; executivo só com responsável técnico
habilitado e ART/RRT assinando cada folha, selo RT vazio. Cleber
é projetista, nunca engenheiro ou arquiteto. Software é
ferramenta, o veredito é do profissional habilitado. Identidade
do produto vigente (grafite/aço, Minerva âmbar contida), fora
identidade pessoal Instagram/Cartografia do Passo, tela limpa
sem bastidor.

## (a) Push da rodada 44 — conferido, sem merge

- Repo `diaseng/aurion-bim`, PR#1 draft, branch
  `fase0/ci-sem-mascara-glb-gitignore`: head
  `82f9dab676e13c609e939ac15031426a8ba35585` (rodada 43) ->
  `4f079f341c6c54c6dce32b3236ca79fa0fe40032` (rodada 44, 125
  arquivos em `docs/rodada44-26dez/`, identidade não duplicada).
  Arquivos do PR 1184 -> 1309, commits 25 -> 26, `draft=true`,
  `merged=false`, aberto (conferido via `pull_request_read` após
  o push; `calculo_combinacoes.py` relido no SHA novo). Ausência
  remota do caminho conferida antes; nada sobrescrito. Sem
  rate-limit nesta rota.
- Testes locais reconferidos antes do push: rodada 44 335/335.
- Binário que o conector não sobe, nomeado e local:
  `screenshots/desktop.png` da rodada 44.
- Check runs do PR#1 após o push: **0** (total_count 0). CI não
  afirmado; primeiro check segue pendência do dono. Staging em
  `workspace/aurion-rodada44-push/` + registro de sync ao lado.

## (b) Rodada 45: cálculo completo RT consolidado

**`calculo_completo.py`** sobre o federado das rodadas 20-44
intacto. Reúne num consolidado único por disciplina, sem espelho
e com GUID por linha: quadro geral de 16 linhas (rodada 43),
comercial HID/ELE de 5 itens (rodada 43) e combinações/vãos de
7 ações (rodada 44). **Limite de serviço** dos 9 itens (7 ações
estruturais + pressão residual HID 1,297 mca + queda de tensão
ELE 1,060 V) não é inventado nem vem de tabela: declaração do RT
com fonte nomeada. Sem declaração, ausência declarada com demanda
pronta e campo vazio; com declaração, só a aritmética conferível
à mão: margem aritmética = limite declarado − demanda do modelo,
nomeada margem, nunca suficiência nem veredito. **Recusa sem
clamp** sem alterar a declaração anterior em 14 casos (sem fonte,
sem limite, campo/item fora do escopo, zero, negativo, não
numérico, booleano, infinito, limites não objeto, fonte vazia,
não objeto, vazio). Declaração parcial vale. **Completude** é
contagem aritmética de campos do RT nomeados (comercial 5 +
coeficientes 7 + limites 9 = 21; hoje **0/21 declarados**),
nomeada contagem, nunca conformidade.

**Exemplo fictício separado** (rotulado, não aplicado ao modelo
nem às folhas): limite da viga 25,000 − 18,144 = **6,856 kN·m**;
pilar 30,000 − 24,080 = **5,920 kN**; queda 6,000 − 1,060 =
**4,940 V**. Normas ABNT citadas por número e assunto, sem
tabela e sem inventar norma: 8681, 6118, 6122, 5626, 8160, 5410
e 6492. Quantitativo Saturno: campos declarados contados, preço
ausente, nunca zero. Matriz par a par: 12 pares, GUIDs todos no
modelo. Proxy 220 triângulos na viewport, 16.000 no render.
Lavras na régua intacta.

**Índice R45** (`indice-calculo-completo-rt.csv` + memória
MD/JSON): **27 folhas** (22 da R44 + EST-12/HID-04/ELE-04/ARQ-02/
CAL-03), escala 1:20 declarada, revisão R45, estado anteprojeto,
executivo `bloqueado_sem_assinatura_rt_art_rrt`, pendência do RT
por folha e SHA-256 de cada SVG conferido byte a byte em teste.

**Pranchas** (`pranchas_rodada45.py`, A3 paisagem, 1:20
declarada, carimbo Rev. R45, GUIDs do mesmo modelo, selo
anteprojeto e assinatura do RT/ART-RRT vazia): **EST-12** limites
de serviço com campo vazio de limite; **HID-04/ELE-04** cálculo
completo da disciplina (demanda + comercial + limite); **ARQ-02**
áreas do modelo com aberturas/revestimento/limite em ausência
declarada; **CAL-03** consolidado completo por disciplina com a
contagem 0/21. Na viewport, aba **Cálculo completo RT** sobre a
mesma planta com ficha (16 linhas, 0/21, 27 folhas,
EST-12/HID-04/ELE-04/ARQ-02/CAL-03, limites/comercial/
coeficientes/preço ausentes). Ressalva honesta repetida: a barra
de abas segue rolando na horizontal e pede agrupamento em rodada
de interface; a aba nova entra rolada, sem quebrar layout.

## Screenshot da viewport

`screenshots/desktop.png` (1440x900, SHA-256
`ce940388c2136debafcf3933fbfd2503cd2a5433580ec576e8e502f465520c87`,
conferido visualmente): aba Cálculo completo ativa, planta
técnica inteira do lote 10x20 m, overlay do consolidado sobre a
casa e ficha "Cálculo completo RT — consolidado", Minerva
contida, selo anteprojeto/ART-RRT e atribuição OpenStreetMap
(ODbL). É a viewport do projeto, não painel.

## Testes

351 testes, todos passando (`evidencia-testes.txt`): 16 novos da
rodada 45 (9 demandas do quadro R43, sem declaração ausência sem
veredito, exemplo fictício 6,856/5,920/4,940 conferido à mão e
não aplicado, margem e parcial valendo, consolidado por
disciplina 7/4/3/2 linhas e contagem 0/21 subindo com declaração,
recusa sem clamp sem alterar em 14 casos, índice R45 27 folhas
com hash recomputado e bloqueio executivo, CSV,
GUIDs/normas/ausências/proxy, orçamento sem preço, matriz par a
par, pranchas das 5 folhas sem e com declaração, memória MD/JSON,
viewport e régua Lavras/selo) + 335 de regressão das rodadas
20-44, sem alteração em testes antigos. E2E desktop
(`evidencia-screenshot.txt`): zero erro de console, zero rede,
zero bastidor, sem rolagem da página, planta inteira (SVG
771x701); abas anteriores intactas e Cálculo completo com 16
linhas, 0/21, 27 folhas, CAL-03/EST-12 e ausências.

## Arquivos

- `calculo_completo.py` — limites RT declarados, consolidado por
  disciplina, índice R45 com hash.
- `pranchas_rodada45.py`, `pranchas/EST-12-*.svg`,
  `pranchas/HID-04-*.svg`, `pranchas/ELE-04-*.svg`,
  `pranchas/ARQ-02-*.svg`, `pranchas/CAL-03-*.svg`,
  `indice-calculo-completo-rt.csv`,
  `memoria-calculo-completo-rt.md`,
  `memoria-calculo-completo-rt.json`.
- `propriedades.py` (ficha Cálculo completo RT),
  `gerar_viewport.py` (aba/overlay), `index.html`,
  `gerar_screenshot.mjs` — ficha/aba/overlay/E2E novos.
- Base reaproveitada sem retrabalho: módulos das rodadas 20-44
  e `identidade/`.
- `tests/test_rodada45.py` (+ 20-44), `evidencia-testes.txt`,
  `evidencia-screenshot.txt`, `screenshots/desktop.png`. **Sem
  push da rodada 45** (pacote pronto aguardando aprovação: 136
  arquivos de texto no mesmo padrão `docs/rodada45-26dez/`,
  incluindo as 27 pranchas SVG, o índice CSV e as memórias
  MD/JSON; PNG fica local, conector só texto).

## Pronto comercial (estimativa honesta)

Aurion **~68% pronto, falta ~32%** (rodada 44: ~67%): push 44 no
PR e o consolidado completo fecham a aritmética declarada do RT
(limites/comercial/coeficientes) sobre a demanda de todas as
disciplinas num índice só, mas executivo segue bloqueado sem RT
assinando (0/21 campos declarados); faltam declarações reais do
RT, cálculo de outros materiais, IFC em viewer real, SINAPI
mensal importado, merge/check do PR#1, agrupamento da barra de
disciplinas, instalação/cobrança, campos RT e validação com
cliente.

**Estimativa para segunda-feira, 28/12/2026** (estimativa, não
compromisso): com aprovação do push da rodada 45 e mais uma
fatia do roadmap (IFC em viewer real ou SINAPI mensal, decisão
do dono), o pronto comercial sobe para **~69%**; sem a fatia
nova, fica em ~68% com o PR atualizado. Check do PR#1 e campos
RT dependem do dono/RT e não entram na estimativa.

## Pendências do dono

- **Check do PR#1:** segue 0 check runs; CI não afirmado até
  aparecer check real. Merge não feito.
- **Branding no frontend** e **nomes Topos/Janus:** abertos.
- **Campos RT/fonte (21 nomeados no consolidado):** limites de
  serviço, coeficientes/vãos e comercial HID/ELE reais, além dos
  já abertos (ancoragem/emenda/estribos, aberturas/revestimento,
  dobra/raio/gancho, fundação/solo com sondagem, bitola/As
  requerido, seção/material/resistência, velocidade do local,
  aparelho real, circuito do forno, preço/BDI com fonte e data).
- Push da rodada 45 quando aprovar; P0 restantes do roadmap
  (check PR#1, SINAPI mensal, SBOM) sem pular fila.
- Próximo lógico na fila: IFC em viewer real ou SINAPI mensal
  importado — decisão do dono.

## Descartado

Merge, push da rodada 45 sem aprovação, clamp de declaração,
limite inventado como tabela de norma, margem aritmética chamada
de suficiência ou conformidade, contagem de completude chamada
de conformidade, exemplo fictício aplicado ao modelo ou às
folhas, declaração sem fonte, veredito/conformidade pelo
software, pacote chamado de executivo sem RT/ART-RRT, preço sem
fonte, espelho de modelo por disciplina, identidade pessoal no
software, bastidor na tela, CI verde sem check, pool/Colab com
código do produto, vídeo nesta rota, dado real/contato/gasto,
edição dos documentos compartilhados (roadmap/panorama/
aprendizado).
