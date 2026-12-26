# Aurion BIM, rodada 50 de 26/12/2026

Três entregas: (a) push aprovado da rodada 49 para o PR#1
draft, conferido, sem merge; (b) diagnóstico do primeiro check
run — segue 0, causa nomeada e fora do alcance do conector;
(c) rodada 50 local, sem push — fatia da fila declarada na
R49: **PDF das pranchas** (conversor SVG→PDF vetorial só com
biblioteca padrão, PDF A3 único capa/índice + 37 folhas,
PDF-01/PDF-02, índice R50). CI não afirmado, sem merge,
deploy, contato, gasto ou dado real. Rota: Muse local; código
do produto é sensível e não foi ao pool nem ao Colab. Colab/
GPU potente autorizada **não foi usada**: nenhuma fatia pede
modelo grande, treino ou render pesado — código e teste local
de CPU; unidades consumidas: nenhuma, nada comprado.

Selo em tudo: anteprojeto; executivo só com responsável
técnico habilitado e ART/RRT assinando cada folha, selo RT
vazio. Cleber é projetista, nunca engenheiro ou arquiteto.
Software é ferramenta, o veredito é do profissional
habilitado. Identidade do produto vigente (grafite/aço,
acentos por disciplina, Minerva âmbar contida), tela limpa
sem bastidor.

## (a) Push da rodada 49 — conferido, sem merge

- Repo `diaseng/aurion-bim`, PR#1 draft, branch
  `fase0/ci-sem-mascara-glb-gitignore`: head
  `15d06efcffcbb87940d4a70fcef06d6ad23398d3` (diagnóstico CI
  já na branch) →
  `ae70302d8aaa0ae08fec8c6a023f1fcdead56a9b` (rodada 49, 173
  arquivos de texto em `docs/rodada49-26dez/`, identidade não
  duplicada). Arquivos do PR 1904 → 2077, commits 31 → 32,
  `draft=true`, `merged=false`, aberto (conferido via
  `pull_request_read` após o push). Ausência remota de
  `docs/rodada49-26dez/` conferida antes; nada sobrescrito.
- Testes locais reconferidos antes do push: rodada 49
  422/422 (196 métodos unittest + 226 funções).
- Binário que o conector não sobe, nomeado e local:
  `screenshots/desktop.png` da rodada 49.
- Staging em `workspace/aurion-rodada49-push/` + registro de
  sync ao lado.

## (b) Primeiro check run do PR#1 — diagnóstico fechado

- Check runs após o push da R49: **0** (`total_count 0`),
  status `pending` sem nenhum status. CI não afirmado.
- O workflow na branch já está **sem máscara**
  (`.github/workflows/python-validate.yml` lido no head:
  `python -m pytest`, sem `|| true`; a máscara segue só na
  `main`). Gatilhos `push` + `pull_request` presentes.
- Com workflow válido, gatilho presente e mesmo assim zero
  check runs em todos os pushes, a causa é **GitHub Actions
  desligado nas configurações do repositório** (diagnóstico
  já registrado na branch no commit `15d06ef`). O conector
  GitHub (MCP) não expõe ferramenta de Actions/settings:
  **não há como habilitar nem disparar workflow por esta
  rota**, e enfraquecer o workflow não criaria check nenhum.
- **Passo do dono (1 clique):** repo → Settings → Actions →
  General → "Allow all actions and reusable workflows" →
  Save. O próximo push (ou "Re-run" após habilitar) gera o
  primeiro check run; esperar vermelho na primeira rodada e
  corrigir por blocos, sem remascarar. Merge segue preparado
  e **não feito**: só com aprovação explícita, idealmente
  após o primeiro check lido.

## (c) Rodada 50: PDF das pranchas

**`pacote_pdf.py` + `aurion.py pdf`** sobre o federado das
rodadas 20–49 intacto; entra a aba **Pacote PDF** (grupo
Projeto): 34 abas em 6 grupos, maior grupo segue Estrutura
com 11.

1. **Conversor SVG→PDF vetorial stdlib**: subconjunto
   declarado (rect, line, circle, polyline, path M/L/H/V/Z,
   text, g com herança, classes do `<style>`); elemento ou
   comando fora do subconjunto é **recusado nomeado**, nunca
   descartado em silêncio (provado em teste com `<image>` e
   curva C). Fonte Helvetica/Courier padrão do PDF, sem
   embutir; largura de texto p/ ancoragem aproximada e
   declarada. Achado corrigido na fonte: `<pasta>` cru na
   ENT-01 quebrava o SVG (não bem-formado) — escapado em
   `pranchas_rodada49.py` e folha regenerada.
2. **PDF único A3 paisagem**: capa/índice + **37 folhas** =
   **38 páginas**, 223.006 bytes, SHA-256 no manifesto,
   escala declarada 1:20, carimbo/selo vindos do próprio SVG
   de cada folha, selo RT vazio. Validado fora do gerador:
   `pdfinfo` (38 páginas, A3 1190.55×841.89 pt) e render
   `pdftoppm` da capa e da PDF-01 conferidos visualmente;
   xref conferido offset a offset em teste; geração
   determinística (mesmo SHA-256 em duas rodadas).
3. **CLI**: `python3 aurion.py pdf --saida <arquivo.pdf>` e a
   demo de um comando passa a incluir `pacote-pranchas.pdf`
   + `manifesto-pdf.json`. Assinatura digital do PDF e
   conferência impressa em A3 pelo RT: **ausência declarada**.
   Matriz par a par: 4 pares, GUIDs todos no modelo. Proxy
   220 triângulos na viewport, 16.000 no render. Lavras na
   régua intacta (frente 10 m, lote-base 10×20;
   multifamiliar/misto/econômico 300 m²/12 m).

**Índice R50** (`indice-pacote-pdf.csv` + memória MD/JSON):
**37 folhas** (35 da R49 + PDF-01/PDF-02), página do PDF por
folha, escala 1:20 declarada, revisão R50, estado
anteprojeto, executivo `bloqueado_sem_assinatura_rt_art_rrt`,
pendência do RT por folha e SHA-256 de cada SVG conferido
byte a byte em teste.

**Pranchas** (`pranchas_rodada50.py`, A3 paisagem, 1:20
declarada, carimbo Rev. R50, GUIDs do mesmo modelo, selo
anteprojeto, assinatura RT/ART-RRT vazia): **PDF-01** pacote
PDF (38 páginas, um comando, assinatura digital/licença/
cobrança em campo vazio); **PDF-02** índice/conferência
(página+hash por folha, conferência impressa e terceiro
ausentes). Na viewport, aba **Pacote PDF** sobre a mesma
planta com ficha "Pacote PDF — pranchas do projeto" (34
abas, 37 folhas PDF-01/PDF-02, 38 páginas A3, impressão em
100%, assinatura/conferência/licença/cobrança ausentes,
RT 0/21; bastidor zero no E2E).

## Screenshot da viewport

`screenshots/desktop.png` (1440×900, SHA-256
`0cb2a5ddc4d8280a715b07ff5e6751589b9a886568ee5c3a49ec4f3ef74573dc`,
conferido visualmente): linha de grupos (Projeto ativo) +
abas do grupo com Pacote PDF ativa, planta técnica inteira
do lote 10×20 m, overlay das pranchas em PDF sobre a casa e
ficha "Pacote PDF — pranchas do projeto", Minerva contida,
selo anteprojeto/ART-RRT e atribuição OpenStreetMap (ODbL).
É a viewport do projeto, não painel.

## Testes

441 testes, todos passando (`evidencia-testes.txt`): 19
novos da rodada 50 (abas/grupos R50, 37 folhas, PDF 38
páginas A3, xref válido, conteúdo/selo no PDF,
determinismo, recusa nomeada fora do subconjunto ×2, todas
as pranchas bem-formadas, índice R50 com página/hash/
bloqueio, CSV, pranchas com selo/campo vazio, GUIDs/normas/
ausências/proxy e consolidados R45/R46/R49, matriz par a
par, memória/manifesto gerados, CLI pdf de um comando,
viewport Pacote PDF sem bastidor, régua Lavras/selo) + 422
de regressão das rodadas 20–49. E2E desktop
(`evidencia-screenshot.txt`): zero erro de console, zero
rede, zero bastidor, sem rolagem, planta inteira
(SVG 736×669); todas as abas anteriores intactas, Pacote
PDF com 37 folhas/PDF-01/38 páginas e ausências.

## Arquivos

- `pacote_pdf.py` — conversor SVG→PDF, capa/índice, índice
  R50, manifesto.
- `aurion.py` — CLI ganha `pdf`; demo inclui o PDF.
- `pranchas_rodada50.py`, `pranchas/PDF-01-*.svg`,
  `pranchas/PDF-02-*.svg`, `indice-pacote-pdf.csv`,
  `memoria-pacote-pdf.md`, `memoria-pacote-pdf.json`,
  `manifesto-pdf.json`, `pacote-pranchas.pdf` (binário local;
  conector só texto, como o PNG).
- `propriedades.py` (ficha Pacote PDF), `gerar_viewport.py`
  (aba/overlay), `index.html`, `gerar_screenshot.mjs`,
  `pranchas_rodada49.py` (escape do `<pasta>`).
- Base reaproveitada sem retrabalho: módulos das rodadas
  20–49 e `identidade/`.
- `tests/test_rodada50.py` (+ 20–49), `evidencia-testes.txt`,
  `evidencia-screenshot.txt`, `screenshots/desktop.png`.
  **Sem push da rodada 50** (pacote pronto aguardando
  aprovação: 182 arquivos de texto no padrão
  `docs/rodada50-26dez/`; PDF e PNG ficam locais).

## Pronto comercial (estimativa honesta)

Aurion **~77% pronto, falta ~23%** (rodada 49: ~75%): +2
pontos. O que a evidência prova: o pacote agora sai em PDF
A3 único imprimível das 37 folhas com capa/índice, hash e
um comando, validado por ferramenta externa (`pdfinfo`/
render), e o push da R49 está no PR. O que segura o resto:
check do PR#1 ainda 0 (Actions desligado, passo do dono),
sem merge, licença/cobrança sem decisão, nenhum viewer de
terceiro abriu o IFC, SINAPI real 0/5 precificados, RT real
0/21, assinatura digital/conferência impressa ausentes,
teste com usuário real e cliente ausentes. Sem esses itens
não há venda de prateleira, só pacote demonstrável,
instalável e imprimível.

**Frente aos concorrentes:** Revit segue muito à frente em
modelagem madura, famílias, colaboração e ecossistema;
AltoQi, em cálculo/complementares brasileiros e pranchas
executivas com RT. O Aurion avança onde eles não focam:
pacote aberto auditável (SBOM, IFC pré-checado, PDF com
hash por folha, um GUID federado, instalação sem
dependência) — mas sem check/merge, licença, viewer de
terceiro e cliente, continua prova, não prateleira.

**Estimativa para segunda-feira, 28/12/2026** (estimativa,
não compromisso): com Actions habilitado pelo dono +
primeiro check lido/corrigido e aprovação do push da R50,
~78–79%; sem o dono, onboarding do primeiro projeto leva a
~78% local com o PR como está. Licença, viewer de terceiro,
base mensal real, campos RT e cliente dependem de terceiros
e não entram na estimativa.

## Pendências do dono

- **Habilitar GitHub Actions** (Settings → Actions →
  General → Allow all actions): único caminho para o
  primeiro check run do PR#1; depois ler o resultado e
  aprovar merge (não feito).
- **Licença do produto** e **canal de cobrança/instalador
  assinado** (SBOM declara a ausência); **assinatura
  digital do PDF**.
- **Branding no frontend** e **nomes Topos/Janus:** abertos.
- **Viewer de terceiro**, **base mensal real + vínculos +
  BDI**, **declaração real do RT nos 21 campos**,
  **conferência impressa A3** e **teste com usuário real**.
- Push da rodada 50 quando aprovar.
- Próximo lógico na fila: onboarding do primeiro projeto;
  depois, o que o dono decidir de licença/Actions.

## Descartado

Merge sem aprovação, push da rodada 50 sem aprovação,
workflow enfraquecido para "criar" check, CI verde sem
check, licença/cobrança/assinatura presumidas, elemento SVG
descartado em silêncio, PDF chamado de executivo sem
RT/ART-RRT, conformidade afirmada pelo software, tabela de
norma copiada, norma inventada, veredito pelo software,
espelho de modelo por disciplina, identidade pessoal no
software, bastidor na tela, pool/Colab com código do
produto (GPU autorizada não usada: sem modelo grande nesta
fatia, unidades consumidas nenhuma, nada comprado), vídeo
nesta rota, dado real/contato/gasto.
