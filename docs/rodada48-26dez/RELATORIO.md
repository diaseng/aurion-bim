# Aurion BIM, rodada 48 de 26/12/2026

Duas entregas: (a) push aprovado da rodada 47 para o PR#1 draft,
conferido, sem merge; (b) rodada 48 local, sem push —
agrupamento da barra de disciplinas (ressalva repetida desde a
rodada 46, próxima fatia da fila declarada no relatório R47):
32 abas em 6 grupos, busca, teclado, contraste calculado,
pranchas INT-01/INT-02 e índice R48 de 33 folhas, lote-base
Lavras 10x20. CI não afirmado, sem merge, deploy, contato,
gasto ou dado real. Rota: Muse local; código do produto é
sensível e não foi ao pool nem ao Colab.

Selo em tudo: anteprojeto; executivo só com responsável técnico
habilitado e ART/RRT assinando cada folha, selo RT vazio. Cleber
é projetista, nunca engenheiro ou arquiteto. Software é
ferramenta, o veredito é do profissional habilitado. Identidade
do produto vigente (grafite/aço, acentos por disciplina, Minerva
âmbar contida), fora identidade pessoal Instagram/Cartografia
do Passo, tela limpa sem bastidor.

## (a) Push da rodada 47 — conferido, sem merge

- Repo `diaseng/aurion-bim`, PR#1 draft, branch
  `fase0/ci-sem-mascara-glb-gitignore`: head
  `564681eff64766f855c43c81ebb0338a6c3ca9b0` (rodada 46) ->
  `16e02fdce3a0b75eeb6937e046740d348ed88884` (rodada 47, 153
  arquivos de texto em `docs/rodada47-26dez/`, identidade não
  duplicada). Arquivos do PR 1589 -> 1742, commits 28 -> 29,
  `draft=true`, `merged=false`, aberto (conferido via
  `pull_request_read` após o push; `ifc_viewer.py` relido no
  SHA novo). Ausência remota de `docs/rodada47-26dez/`
  conferida antes; nada sobrescrito. Sem rate-limit nesta rota.
- Testes locais reconferidos antes do push: rodada 47 385/385.
- Binário que o conector não sobe, nomeado e local:
  `screenshots/desktop.png` da rodada 47.
- Check runs do PR#1 após o push: **0** (total_count 0). CI não
  afirmado; primeiro check segue pendência do dono. Staging em
  `workspace/aurion-rodada47-push/` + registro de sync ao lado.

## (b) Rodada 48: barra de disciplinas agrupada

**`navegacao.py`** sobre o federado das rodadas 20-47 intacto.
A barra rolava na horizontal com 31 abas de 9,5 px; agora são
**32 abas em 6 grupos** (entra a aba Navegação): Projeto 6,
Estrutura 11, Instalações 4, Acabamentos 5, Cálculo RT 4,
Orçamento 2 — um grupo visível por vez, no máximo 11 abas,
rótulo de 12 px, **sem rolagem horizontal da barra** (conferido
no E2E: `scrollWidth <= clientWidth` e contagem de visíveis
6 no Projeto / 11 na Estrutura). Mapa grupo→abas validado:
aba duplicada, desconhecida, faltante ou grupo vazio recusam
**sem clamp** e sem alterar o estado anterior. Selecionar aba
ativa o grupo dela; selecionar grupo mantém a aba se ela
pertence ao grupo, senão ativa a primeira do grupo (propagação
nomeada, nunca aba órfã). **Busca por nome sem acento** e
**teclado** (setas/Home/End, `aria-selected`) na viewport;
busca vazia ou sem correspondência recusa, nunca cai na
primeira aba por presunção.

**Contraste calculado, sem veredito**: razão por luminância
relativa com premissas declaradas — texto principal 14,85,
secundário 7,50, acento estrutura 6,47, Minerva âmbar 5,02
(preto/branco 21,00 e branco/branco 1,00 conferidos à mão em
teste). Limite aplicável é **ausência declarada** (campo do
RT/acessibilidade); normas citadas por número e assunto (ABNT
NBR 6492, ABNT NBR ISO 9241-11, W3C WCAG), nenhuma tabela
copiada, nenhum limiar normativo presumido, conformidade não
afirmada pelo software. Teste de usabilidade com usuário real:
ausência declarada. Consolidado R45 intacto (0/21 campos do
RT), orçamento R46 intacto (0/5 precificados, TOTAL PARCIAL e
BDI ausentes). Matriz par a par: 4 pares, GUIDs todos no
modelo. Proxy 220 triângulos na viewport, 16.000 no render.
Lavras na régua intacta (frente 10 m, lote-base 10x20;
multifamiliar/misto/econômico 300 m²/12 m).

**Índice R48** (`indice-navegacao.csv` + memória MD/JSON):
**33 folhas** (31 da R47 + INT-01/INT-02), escala 1:20
declarada, revisão R48, estado anteprojeto, executivo
`bloqueado_sem_assinatura_rt_art_rrt`, pendência do RT por folha
e SHA-256 de cada SVG conferido byte a byte em teste.

**Pranchas** (`pranchas_rodada48.py`, A3 paisagem, 1:20
declarada, carimbo Rev. R48, GUIDs do mesmo modelo, selo
anteprojeto, assinatura RT/ART-RRT vazia): **INT-01**
agrupamento (6 grupos, contagens, visíveis 31→máx. 11, limiar
em campo vazio); **INT-02** mapa de navegação/contraste
(busca/teclado, 4 razões calculadas, limite e teste com usuário
ausentes). Na viewport, aba **Navegação** (grupo Projeto) sobre
a mesma planta com ficha "Navegação — disciplinas agrupadas"
(6 grupos · 32 abas, maior grupo Estrutura 11, barra 31→máx.
11, 33 folhas INT-01/INT-02, contraste 14,85 com limite ausente,
teste com usuário ausente, RT 0/21; bastidor zero no E2E). A
ressalva da barra rolando está fechada; próxima da fila: SBOM.

## Screenshot da viewport

`screenshots/desktop.png` (1440x900, SHA-256
`7259a4c69912ff7a7aca103e77df8fefbc0322348e4a816705b387f467629d00`,
conferido visualmente): linha de grupos (Projeto ativo) +
abas do grupo com Navegação ativa, busca de disciplina, planta
técnica inteira do lote 10x20 m, overlay do mapa agrupado sobre
a casa e ficha "Navegação — disciplinas agrupadas", Minerva
contida, selo anteprojeto/ART-RRT e atribuição OpenStreetMap
(ODbL). É a viewport do projeto, não painel.

## Testes

403 testes, todos passando (`evidencia-testes.txt`): 18 novos
da rodada 48 (mapa 6 grupos/32 abas cobertura total, ordem por
disciplina, recusa de mapa inválido sem clamp em 4 casos,
propagação aba→grupo, grupo mantém/primeira, recusa sem
alterar estado, busca sem acento e recusa, contraste à mão
21,00/1,00/14,85 sem veredito, resumo visíveis/ausências,
índice R48 33 folhas com hash e bloqueio executivo, CSV,
pranchas com selo/campo vazio, GUIDs/normas/ausências/proxy e
consolidados R45/R46, matriz par a par, memória MD/JSON,
viewport agrupada sem rolagem e sem bastidor, régua
Lavras/selo) + 385 de regressão das rodadas 20-47, sem
alteração em testes antigos. E2E desktop
(`evidencia-screenshot.txt`): zero erro de console, zero rede,
zero bastidor, sem rolagem da página nem da barra de abas,
planta inteira (SVG 736x669); todas as abas anteriores intactas
via grupo, busca "armadura" e seta do teclado trocam a ficha,
Navegação com 6 grupos/32 abas/33 folhas/INT-01 e ausências.

## Arquivos

- `navegacao.py` — mapa de grupos validado, estado/propagação,
  busca, contraste calculado, índice R48.
- `pranchas_rodada48.py`, `pranchas/INT-01-*.svg`,
  `pranchas/INT-02-*.svg`, `indice-navegacao.csv`,
  `memoria-navegacao.md`, `memoria-navegacao.json`.
- `propriedades.py` (ficha Navegação), `gerar_viewport.py`
  (grupos/busca/teclado/overlay), `index.html`,
  `gerar_screenshot.mjs`.
- Base reaproveitada sem retrabalho: módulos das rodadas 20-47
  e `identidade/`.
- `tests/test_rodada48.py` (+ 20-47), `evidencia-testes.txt`,
  `evidencia-screenshot.txt`, `screenshots/desktop.png`. **Sem
  push da rodada 48** (pacote pronto aguardando aprovação: 161
  arquivos de texto no mesmo padrão `docs/rodada48-26dez/`,
  incluindo as 33 pranchas SVG, o índice CSV e as memórias
  MD/JSON; PNG fica local, conector só texto).

## Pronto comercial (estimativa honesta)

Aurion **~71% pronto, falta ~29%** (rodada 47: ~70%): push 47
no PR e a barra agrupada fecham a ressalva de interface
repetida desde a rodada 46, mas nenhum viewer de terceiro abriu
o IFC, nenhuma base SINAPI real foi importada (0/5
precificados) e executivo segue bloqueado sem RT assinando
(0/21 campos declarados); faltam abertura em viewer externo com
registro, arquivo mensal real e vínculos do orçamentista,
declarações reais do RT (incl. espessura, colocação e limiar de
legibilidade), teste com usuário real, cálculo de outros
materiais, SBOM, merge/check do PR#1, instalação/cobrança,
campos RT e validação com cliente.

**Estimativa para segunda-feira, 28/12/2026** (estimativa, não
compromisso): com aprovação do push da rodada 48 e mais uma
fatia do roadmap (SBOM), o pronto comercial sobe para **~72%**;
sem a fatia nova, fica em ~71% com o PR atualizado. Check do
PR#1, viewer de terceiro, base mensal real e campos RT
dependem do dono/RT/orçamentista e não entram na estimativa.

## Pendências do dono

- **Check do PR#1:** segue 0 check runs; CI não afirmado até
  aparecer check real. Merge não feito.
- **Branding no frontend** e **nomes Topos/Janus:** abertos.
- **Viewer de terceiro** (instalar/autorizar IfcOpenShell ou
  equivalente e registrar a abertura), **base mensal real +
  vínculos + BDI** (orçamentista/RT), **campos RT/fonte (21
  nomeados no consolidado R45)** incl. espessura da parede,
  colocação das instâncias e limiar de legibilidade, e **teste
  de usabilidade com usuário real**.
- Push da rodada 48 quando aprovar; P0 restantes do roadmap
  (check PR#1, SBOM) sem pular fila.
- Próximo lógico na fila: SBOM.

## Descartado

Merge, push da rodada 48 sem aprovação, limiar normativo
presumido, conformidade de acessibilidade afirmada pelo
software, teste com usuário afirmado sem registro, clamp de
mapa/busca/seleção, aba órfã, tabela de norma copiada, norma
inventada, veredito pelo software, pacote chamado de executivo
sem RT/ART-RRT, espelho de modelo por disciplina, identidade
pessoal no software, bastidor na tela, CI verde sem check,
pool/Colab com código do produto, vídeo nesta rota, dado
real/contato/gasto.
