# Aurion BIM, rodada 51 de 26/12/2026

Aceleração máxima para destravar atrasados. Três entregas:
(a) **push da rodada 50** no PR#1 draft, conferido, sem merge;
(b) **onboarding do primeiro projeto** (fila declarada na R50)
+ índice R51 de 39 folhas e PDF A3 de 40 páginas; (c)
**preparação do primeiro CI verde**: auditoria dos 7 workflows
da branch, proposta corrigida sem enfraquecer em `ci-proposto/`,
ordem/checklist de merge e o clique do dono nomeado. CI não
afirmado (check runs seguem 0), sem merge, deploy, contato,
gasto ou dado real. Rota: Muse local; código do produto é
sensível e não foi ao pool nem ao Colab. Colab/GPU potente
autorizada (saldo 154,57) **não foi usada**: nenhuma fatia pede
modelo grande, treino ou render pesado — código/teste local de
CPU; unidades consumidas: nenhuma, nada comprado.

Selo em tudo: anteprojeto; executivo só com responsável
técnico habilitado e ART/RRT assinando cada folha, selo RT
vazio. Cleber é projetista, nunca engenheiro ou arquiteto.
Software é ferramenta, o veredito é do profissional
habilitado. Identidade do produto vigente (grafite/aço,
acentos por disciplina, Minerva âmbar contida), tela limpa
sem bastidor.

## (a) Push da rodada 50 — conferido, sem merge

- Repo `diaseng/aurion-bim`, PR#1 draft, branch
  `fase0/ci-sem-mascara-glb-gitignore`: head
  `ae70302d8aaa0ae08fec8c6a023f1fcdead56a9b` (R49) →
  `75ef7537cb507d79f91fb9e59e98344043d635f0` (R50, 182
  arquivos de texto em `docs/rodada50-26dez/`, identidade não
  duplicada). Arquivos do PR 2077 → 2259, commits 32 → 33,
  `draft=true`, `merged=false`, aberto (conferido via
  `pull_request_read` após o push). Ausência remota de
  `docs/rodada50-26dez/` conferida antes; nada sobrescrito.
- Binários que o conector não sobe, nomeados e locais:
  `pacote-pranchas.pdf` e `screenshots/desktop.png` da R50.
  Staging em `workspace/aurion-rodada50-push/` + registro de
  sync ao lado.
- **Check runs após o push: 0** (`total_count 0`). Causa já
  diagnosticada: GitHub Actions desligado nas configurações
  do repositório. CI não afirmado.

## (b) Rodada 51: onboarding do primeiro projeto

**`onboarding.py` + `aurion.py novo`** sobre o federado das
rodadas 20–50 intacto; entra a aba **Primeiro projeto**
(grupo Projeto): **35 abas em 6 grupos**, maior grupo segue
Estrutura com 11.

1. **Intake guiado validado**: nome, município, frente ×
   profundidade, uso, pavimentos. Régua de Lavras declarada
   (LC 156/2008 Anexo III, LC 377/2018, citada por
   lei/assunto, tabela não copiada): 200 m²/10 m só
   residencial popular/unifamiliar; multifamiliar, misto e
   econômico local 300 m²/12 m; hotelaria 1.000 m²/20 m.
   Uso que não cabe no lote declarado é **recusa nomeada sem
   clamp** (provado: multifamiliar e hotelaria em 10×20
   recusados, CLI sai com código 2; multifamiliar em 12×25
   aceito). Campo ausente/uso fora da régua também recusam
   nomeados. Nada é encolhido em silêncio.
2. **Um comando cria a pasta do projeto**:
   `python3 aurion.py novo --entrada intake.json --saida
   <pasta>` gera `projeto.json` (intake, checklist de 5
   etapas — terreno, uso, modelo, folhas, RT — com pendência
   por etapa, GUIDs do mesmo federado, RT 0/21),
   `intake-exemplo.json`, `rt-formulario.json` vazio e
   `README.md` com selo anteprojeto. Exemplo fictício não é
   levantamento; certidão de zoneamento e cliente real são
   **ausência declarada**.
3. **Índice R51** (`indice-onboarding.csv` + memória
   MD/JSON): **39 folhas** (37 da R50 + ONB-01/ONB-02),
   página do PDF e SHA-256 por folha conferidos em teste;
   PDF A3 regenerado com **40 páginas** (capa + 39),
   234.432 bytes, SHA-256
   `10f02d61caf2d6b0b7bda69a6fad693bfcf270930918e371000ca347069d4a5a`,
   validado fora do gerador com `pdfinfo` (40 páginas, A3
   1190.55×841.89 pt). Matriz par a par com GUIDs no modelo;
   proxy na viewport, render real; Lavras na régua intacta
   (frente 10 m, lote-base 10×20).

**Pranchas** (`pranchas_rodada51.py`, A3 paisagem, 1:20
declarada, carimbo Rev. R51, GUIDs do mesmo modelo, selo
anteprojeto, assinatura RT/ART-RRT vazia): **ONB-01**
primeiro projeto guiado (intake, régua, recusa sem clamp,
certidão/cliente em campo vazio); **ONB-02** CI/merge e
checklist (check 0, clique do dono, hf_deploy, merge em
campo vazio). Na viewport, aba **Primeiro projeto** sobre a
mesma planta 10×20 com ficha "Primeiro projeto — começo
guiado" (35 abas, 39 folhas ONB-01/ONB-02, 5 etapas, regra
do lote, certidão/cliente/licença/cobrança ausentes, RT
0/21; bastidor zero no E2E).

## (c) Preparação do primeiro CI verde (sem enfraquecer)

Auditoria lida na branch (7 workflows): `build.yml`,
`hf-deploy-template.yml`, `hf_deploy.yml`, `node-build.yml`,
`playwright.yml`, `python-validate.yml` (já **sem máscara**
na branch; a máscara `|| true` segue só na `main` e sai no
merge), `test.yml`. `pytest.ini` já limita `testpaths =
tests` (snapshots em `docs/rodada*/` não são coletados) e
`requirements.txt` já traz pytest — o primeiro check tem
caminho real para verde no Python, sem tocar em teste.

**`ci-proposto/.github/workflows/`** (proposta pronta para o
dono aprovar; não aplicada — permissão de workflows do app
já retornou 403 no passado e o push da R51 aguarda
aprovação): `python-validate.yml` com `permissions:
contents: read`, concurrency, timeout e cache de pip,
mantendo `python -m pytest tests -q` **sem máscara**;
`hf_deploy.yml` **só manual** (`workflow_dispatch`), porque
o atual dispara em push na `main` e **publica a demo se
`HF_TOKEN` e `AURION_HF_REPO_ID` estiverem definidos** —
merge sem revisar isso pode virar deploy. `ci_preparo.py`
audita a proposta em teste (sem `|| true`, sem
`continue-on-error`, sem deploy automático na main) e gera
`checklist-ci-merge.json`.

**Passo do dono (1 clique):** repo `diaseng/aurion-bim` →
Settings → Actions → General → "Allow all actions and
reusable workflows" → Save. Depois, push novo ou "Re-run"
gera o primeiro check run.

**Ordem de merge preparada** (merge não feito): 1) dono liga
Actions e aprova a proposta de workflow (ou mantém a atual
sabendo do disparo na main); 2) push da proposta na branch
draft (se der 403, dono cola os dois arquivos pela
interface); 3) primeiro check lido — vermelho esperado na
primeira rodada, corrigir por blocos na fonte, nunca
remascarar; 4) checks verdes ou vermelhos nomeados e aceitos
um a um; 5) conferir `HF_TOKEN`/`AURION_HF_REPO_ID` antes do
merge; 6) merge do PR#1 só com aprovação explícita nomeada,
sem auto-merge.

## Screenshot da viewport

`screenshots/desktop.png` (1440×900, SHA-256
`14e696b7b33c8bd6140574e23bf1f1bb5fb20b00b518f19dde311969f57547e8`,
conferido visualmente): linha de grupos (Projeto ativo) +
abas do grupo com Primeiro projeto ativa, planta técnica
inteira do lote 10×20 m, overlay das 5 etapas e ficha
"Primeiro projeto — começo guiado", Minerva contida, selo
anteprojeto/ART-RRT e atribuição OpenStreetMap (ODbL). É a
viewport do projeto, não painel.

## Testes

459 testes, todos passando (`evidencia-testes.txt`): 18
novos da rodada 51 (abas/grupos R51, intake válido, recusa
sem clamp ×3, multifamiliar 12×25, criar projeto, CLI novo
aceita/recusa, índice 39 folhas com hash, CSV, pranchas com
selo/campo vazio, PDF 40 páginas, proposta CI sem
máscara/sem deploy automático, checklist honesto, matriz/
GUIDs, ausências/normas, viewport sem bastidor, proxy/
render) + 441 de regressão das rodadas 20–50. Uma asserção
da R50 foi atualizada para o pacote regenerado (38 → 40
páginas, revisão R51), mantendo o hash exato conferido —
não é enfraquecimento, é o índice novo. E2E desktop
(`evidencia-screenshot.txt`): zero erro de console, zero
rede, zero bastidor, sem rolagem, planta inteira
(SVG 736×669); todas as abas anteriores intactas, Primeiro
projeto com 39 folhas/ONB-01/5 etapas e ausências.

## Arquivos

- `onboarding.py` — intake, régua Lavras, checklist, pasta
  do projeto, índice R51.
- `ci_preparo.py`, `ci-proposto/.github/workflows/
  python-validate.yml`, `ci-proposto/.github/workflows/
  hf_deploy.yml`, `checklist-ci-merge.json`.
- `aurion.py` — CLI ganha `novo`.
- `pranchas_rodada51.py`, `pranchas/ONB-01-*.svg`,
  `pranchas/ONB-02-*.svg`, `indice-onboarding.csv`,
  `memoria-onboarding.md`, `memoria-onboarding.json`,
  `intake-exemplo.json`, `pacote-pranchas.pdf` +
  `manifesto-pdf.json` regenerados R51 (PDF binário local;
  conector só texto, como o PNG).
- `propriedades.py` (ficha Primeiro projeto),
  `gerar_viewport.py` (aba/overlay), `index.html`,
  `gerar_screenshot.mjs`, `tests/test_rodada50.py` (asserção
  do pacote atualizada).
- Base reaproveitada sem retrabalho: módulos das rodadas
  20–50 e `identidade/`.
- `tests/test_rodada51.py` (+ 20–50), `evidencia-testes.txt`,
  `evidencia-screenshot.txt`, `screenshots/desktop.png`.
  **Sem push da rodada 51** (pacote pronto aguardando
  aprovação: 195 arquivos de texto no padrão
  `docs/rodada51-26dez/`; PDF e PNG ficam locais).

## Pronto comercial (estimativa honesta)

Aurion **~78% pronto, falta ~22%** (rodada 50: ~77%): +1
ponto. O que a evidência prova: o primeiro projeto agora
começa guiado com intake que recusa o que não cabe na lei,
pasta gerada por um comando e índice/PDF de 39 folhas; o
push da R50 está no PR; e o primeiro CI tem proposta pronta
sem máscara e sem deploy surpresa no merge. O que segura o
resto: check do PR#1 ainda 0 (Actions desligado, clique do
dono), sem merge, licença/cobrança sem decisão, nenhum
viewer de terceiro abriu o IFC, SINAPI real 0/5
precificados, RT real 0/21, certidão/cliente real/teste com
usuário ausentes. Sem esses itens não há venda de
prateleira, só pacote demonstrável, instalável, imprimível
e com começo guiado.

**Frente aos concorrentes** (preços de referência do dono):
Revit (R$ 10.735/ano) segue muito à frente em modelagem
madura, famílias, colaboração e ecossistema; AltoQi
(~R$ 10.704/ano), em cálculo/complementares brasileiros e
pranchas executivas com RT; Archicad (R$ 8.205–9.652/ano),
em modelagem arquitetônica e documentação. O Aurion avança
onde eles não focam: pacote aberto auditável (SBOM, IFC
pré-checado, PDF com hash por folha, um GUID federado,
instalação sem dependência, intake que recusa fora da lei
local) — mas sem check/merge, licença, viewer de terceiro e
cliente, continua prova, não prateleira.

## Pendências do dono

- **Ligar GitHub Actions** (Settings → Actions → General →
  Allow all actions → Save): único caminho para o primeiro
  check run do PR#1; depois ler o resultado.
- **Aprovar a proposta de workflow** em `ci-proposto/`
  (principalmente `hf_deploy.yml` só manual) ou manter a
  atual sabendo que o merge pode publicar a demo se os
  secrets/vars existirem; **aprovar merge** só depois do
  check lido (não feito).
- **Push da rodada 51** quando aprovar (195 arquivos de
  texto; PDF/PNG locais).
- **Licença do produto**, **canal de cobrança/instalador
  assinado** e **assinatura digital do PDF**.
- **Branding no frontend** e **nomes Topos/Janus:** abertos.
- **Viewer de terceiro**, **base SINAPI mensal real +
  vínculos + BDI**, **declaração real do RT nos 21 campos**,
  **certidão de zoneamento + cliente real**, **conferência
  impressa A3** e **teste com usuário real**.
- Próximo lógico na fila: SINAPI vínculos ou viewer de
  terceiro em ensaio, conforme decisão do dono; com Actions
  ligado, corrigir o primeiro check por blocos.

## Descartado

Merge sem aprovação, push da rodada 51 sem aprovação,
workflow enfraquecido/remascarado para "criar" check, CI
verde sem check, deploy surpresa no merge sem nomear o
hf_deploy, intake encolhido com clamp, uso fora da lei
aceito em silêncio, licença/cobrança/assinatura presumidas,
PDF chamado de executivo sem RT/ART-RRT, conformidade
afirmada pelo software, tabela de norma copiada, norma
inventada, veredito pelo software, espelho de modelo por
disciplina, identidade pessoal no software, bastidor na
tela, pool/Colab com código do produto (GPU autorizada não
usada: sem modelo grande nesta fatia, unidades consumidas
nenhuma, nada comprado), vídeo nesta rota, dado real/
contato/gasto.
