# Aurion BIM, rodada 49 de 26/12/2026

Duas entregas: (a) push aprovado da rodada 48 para o PR#1
draft, conferido, sem merge; (b) rodada 49 local, sem push —
aceleração com quatro fatias de entrega comercial sobre o
mesmo federado: SBOM CycloneDX + scanner de segredos (fila
declarada na R48), instalação limpa de um comando provada em
cópia isolada, intake do RT com os 21 campos nomeados e
validador, e pré-checagem do arquivo aberto antes do
visualizador de terceiro. Pranchas ENT-01/ENT-02 e índice R49
de 35 folhas, lote-base Lavras 10x20. CI não afirmado, sem
merge, deploy, contato, gasto ou dado real. Rota: Muse local;
código do produto é sensível e não foi ao pool nem ao Colab.
Colab/GPU potente autorizada pelo dono nesta rodada **não foi
usada**: nenhuma fatia pede modelo grande, treino ou render
pesado — é código e teste local de CPU; unidades de
computação consumidas: nenhuma (sem sessão aberta), sem falta
a reportar e nada comprado.

Selo em tudo: anteprojeto; executivo só com responsável técnico
habilitado e ART/RRT assinando cada folha, selo RT vazio. Cleber
é projetista, nunca engenheiro ou arquiteto. Software é
ferramenta, o veredito é do profissional habilitado. Identidade
do produto vigente (grafite/aço, acentos por disciplina, Minerva
âmbar contida), fora identidade pessoal Instagram/Cartografia
do Passo, tela limpa sem bastidor.

## (a) Push da rodada 48 — conferido, sem merge

- Repo `diaseng/aurion-bim`, PR#1 draft, branch
  `fase0/ci-sem-mascara-glb-gitignore`: head
  `16e02fdce3a0b75eeb6937e046740d348ed88884` (rodada 47) ->
  `cb05a5202957bc10d424399239986ff7df849305` (rodada 48, 161
  arquivos de texto em `docs/rodada48-26dez/`, identidade não
  duplicada). Arquivos do PR 1742 -> 1903, commits 29 -> 30,
  `draft=true`, `merged=false`, aberto (conferido via
  `pull_request_read` após o push; `navegacao.py` relido no
  SHA novo). Ausência remota de `docs/rodada48-26dez/`
  conferida antes; nada sobrescrito. Sem rate-limit nesta rota.
- Testes locais reconferidos antes do push: rodada 48 403/403.
- Binário que o conector não sobe, nomeado e local:
  `screenshots/desktop.png` da rodada 48.
- Check runs do PR#1 após o push: **0** (total_count 0). CI não
  afirmado; primeiro check segue pendência do dono. Staging em
  `workspace/aurion-rodada48-push/` + registro de sync ao lado.

## (b) Rodada 49: entrega comercial em quatro fatias

**`entrega.py` + `aurion.py`** sobre o federado das rodadas
20-48 intacto; entra a aba **Entrega** (grupo Projeto): 33
abas em 6 grupos, maior grupo segue Estrutura com 11.

1. **SBOM + scanner** (fila da R48): CycloneDX 1.5 gerado da
   varredura real de imports (AST) — 56 componentes de código
   com SHA-256, **dependências externas: 0** (só biblioteca
   padrão e módulos locais; externo seria achado nomeado),
   licenças declaradas (runtime Python/PSF não embutido, mapa
   OSM ODbL com atribuição, base de orçamento não embutida) e
   **licença do produto como ausência declarada** (decisão do
   dono, nada presumido). Scanner de segredos sobre os textos
   do pacote: **0 achados** (detecção provada em fixture
   fictícia, sem reproduzir valor).
2. **Instalação limpa de um comando**: CLI `aurion.py`
   (`demo --saida`, `diagnostico`, `sbom`, `rt-validar`), sem
   rede e sem dependência externa. Provada em teste com cópia
   isolada do pacote, Python isolado (`-I`, sem PYTHONPATH) e
   sem o fundador: a demo gera viewport do projeto 10x20,
   arquivo aberto, índice, SBOM e formulário do RT, tudo
   anteprojeto. Manifesto de instalação com hash de cada
   arquivo. Instalador assinado e canal de cobrança seguem
   ausência declarada do dono.
3. **Intake do RT**: os **21 campos** do consolidado R45
   nomeados um a um (comercial 5, combinações 7, limites 9)
   viram formulário validável (`rt-formulario.json` +
   `rt-validar`): nome, registro, ART/RRT e fonte
   obrigatórios; campo desconhecido, sem fonte ou valor não
   positivo **recusa sem clamp**. Declarar não é aprovar:
   contagem aritmética, veredito ausência declarada, executivo
   bloqueado até o RT assinar cada folha. **0/21 declarados de
   verdade**; exemplo fictício só confere o validador, não
   aplicado ao modelo. Orçamento R46 intacto (0/5
   precificados, TOTAL PARCIAL e BDI ausentes).
4. **Pré-checagem do arquivo aberto**: esquema IFC4 declarado,
   referências pendentes, GlobalId duplicado ou fora do
   formato detectados localmente (106 entidades, sem defeito
   no arquivo do modelo; defeito injetado em teste é
   detectado e nomeado). Não substitui o terceiro: abertura
   em visualizador externo segue **ausência declarada**,
   `certificado: false`. Matriz par a par: 4 pares, GUIDs
   todos no modelo. Proxy 220 triângulos na viewport, 16.000
   no render. Lavras na régua intacta (frente 10 m, lote-base
   10x20; multifamiliar/misto/econômico 300 m²/12 m).

**Índice R49** (`indice-entrega.csv` + memória MD/JSON):
**35 folhas** (33 da R48 + ENT-01/ENT-02), escala 1:20
declarada, revisão R49, estado anteprojeto, executivo
`bloqueado_sem_assinatura_rt_art_rrt`, pendência do RT por
folha e SHA-256 de cada SVG conferido byte a byte em teste.

**Pranchas** (`pranchas_rodada49.py`, A3 paisagem, 1:20
declarada, carimbo Rev. R49, GUIDs do mesmo modelo, selo
anteprojeto, assinatura RT/ART-RRT vazia): **ENT-01**
SBOM/instalação (56 componentes, 0 externas, 0 segredos, um
comando; licença e cobrança em campo vazio); **ENT-02**
intake/arquivo aberto (21 campos 0/21, pré-checagem sem
defeito, abertura em terceiro ausente). Na viewport, aba
**Entrega** sobre a mesma planta com ficha "Entrega — pacote
do projeto" (versão, 33 abas, 56 arquivos inventariados, 0
externas, 0 segredos, instalação um comando, 35 folhas
ENT-01/ENT-02, RT 0/21, licença/cobrança/terceiro ausentes;
bastidor zero no E2E).

## Screenshot da viewport

`screenshots/desktop.png` (1440x900, SHA-256
`27c22dece9b40049b59684c770a599fd2ce4d1da5a76e46cfc450396b1605a5e`,
conferido visualmente): linha de grupos (Projeto ativo) +
abas do grupo com Entrega ativa, planta técnica inteira do
lote 10x20 m, overlay do pacote sobre a casa e ficha "Entrega
— pacote do projeto", Minerva contida, selo anteprojeto/
ART-RRT e atribuição OpenStreetMap (ODbL). É a viewport do
projeto, não painel.

## Testes

422 testes, todos passando (`evidencia-testes.txt`): 19 novos
da rodada 49 (abas/grupos R49, SBOM CycloneDX com hash e
licença ausente, imports só stdlib/local, scanner zero e
detecção sem reproduzir valor, manifesto um comando,
**instalação limpa em cópia isolada** com demo e diagnóstico,
21 campos nomeados ausentes, validador RT fictício sem
veredito, recusa sem clamp em 5 casos, pré-checagem limpa e
defeito detectado, índice R49 35 folhas com hash e bloqueio
executivo, CSV, pranchas com selo/campo vazio, GUIDs/normas/
ausências/proxy e consolidados R45/R46, matriz par a par,
memória/SBOM/formulário gerados, viewport Entrega sem
bastidor, régua Lavras/selo) + 403 de regressão das rodadas
20-48, sem alteração em testes antigos. E2E desktop
(`evidencia-screenshot.txt`): zero erro de console, zero rede,
zero bastidor, sem rolagem da página nem da barra de abas,
planta inteira (SVG 736x669); todas as abas anteriores
intactas via grupo, busca e teclado conferidos, Entrega com
35 folhas/ENT-01/0-21 e ausências.

## Arquivos

- `entrega.py` — SBOM/scanner, manifesto/diagnóstico, intake
  RT, pré-checagem IFC, índice R49.
- `aurion.py` — CLI de instalação limpa (demo/diagnostico/
  sbom/rt-validar).
- `pranchas_rodada49.py`, `pranchas/ENT-01-*.svg`,
  `pranchas/ENT-02-*.svg`, `indice-entrega.csv`,
  `memoria-entrega.md`, `memoria-entrega.json`,
  `sbom.cdx.json`, `rt-formulario.json`,
  `manifesto-instalacao.json`.
- `propriedades.py` (ficha Entrega), `gerar_viewport.py`
  (aba/overlay Entrega), `index.html`, `gerar_screenshot.mjs`.
- Base reaproveitada sem retrabalho: módulos das rodadas 20-48
  e `identidade/`.
- `tests/test_rodada49.py` (+ 20-48), `evidencia-testes.txt`,
  `evidencia-screenshot.txt`, `screenshots/desktop.png`. **Sem
  push da rodada 49** (pacote pronto aguardando aprovação: 173
  arquivos de texto no mesmo padrão `docs/rodada49-26dez/`,
  incluindo as 35 pranchas SVG, índice CSV, memórias MD/JSON,
  SBOM, formulário RT e manifesto; PNG fica local, conector só
  texto).

## Pronto comercial (estimativa honesta)

Aurion **~75% pronto, falta ~25%** (rodada 48: ~71%): a meta
de +5 pontos (76%) **não se sustenta inteira** — sustenta +4.
O que a evidência prova: SBOM da fila fechado com 0
dependências externas e 0 segredos, instalação limpa de um
comando provada sem o fundador, intake que transforma os 21
campos do RT em formulário validável e pré-checagem que pega
defeito do arquivo aberto antes do terceiro. O que não andou
e segura o quinto ponto: licença do produto e cobrança sem
decisão/canal do dono, check do PR#1 ainda 0 e sem merge,
nenhum viewer de terceiro abriu o IFC, nenhuma base SINAPI
real importada (0/5 precificados), RT real 0/21, teste com
usuário real e validação com cliente ausentes. Sem esses
itens não há venda de prateleira, só pacote demonstrável e
instalável.

**Estimativa para segunda-feira, 28/12/2026** (estimativa, não
compromisso): com aprovação do push da rodada 49, decisão de
licença e leitura do primeiro check do PR#1, o pronto
comercial sobe para **~77%**; sem o dono, uma fatia nova
(onboarding do primeiro projeto ou PDF das pranchas) leva a
~76% com o PR atualizado. Viewer de terceiro, base mensal
real, campos RT e cliente dependem de terceiros e não entram
na estimativa.

## Pendências do dono

- **Licença do produto** (proprietária x aberta) e **canal de
  cobrança/instalador assinado**: o SBOM declara a ausência.
- **Check do PR#1:** segue 0 check runs; CI não afirmado até
  aparecer check real. Merge não feito.
- **Branding no frontend** e **nomes Topos/Janus:** abertos.
- **Viewer de terceiro** (instalar/autorizar IfcOpenShell ou
  equivalente e registrar a abertura), **base mensal real +
  vínculos + BDI** (orçamentista/RT), **declaração real do RT
  nos 21 campos** (formulário pronto: `rt-formulario.json` +
  `aurion.py rt-validar`), e **teste de usabilidade com
  usuário real**.
- Push da rodada 49 quando aprovar.
- Próximo lógico na fila: onboarding do primeiro projeto /
  PDF das pranchas; depois, o que o dono decidir de licença.

## Descartado

Merge, push da rodada 49 sem aprovação, licença presumida,
cobrança ligada sem canal/decisão, dependência externa
escondida, segredo reproduzido em relatório, declaração do RT
fictícia aplicada ao modelo, campo desconhecido aceito com
clamp, pré-checagem vendida como certificação ou abertura em
terceiro, conformidade afirmada pelo software, tabela de
norma copiada, norma inventada, veredito pelo software,
pacote chamado de executivo sem RT/ART-RRT, espelho de modelo
por disciplina, identidade pessoal no software, bastidor na
tela, CI verde sem check, pool/Colab com código do produto
(GPU autorizada não usada: sem modelo grande nesta fatia,
unidades consumidas nenhuma, nada comprado), vídeo nesta
rota, dado real/contato/gasto.
