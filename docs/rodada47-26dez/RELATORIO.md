# Aurion BIM, rodada 47 de 26/12/2026

Duas entregas: (a) push aprovado da rodada 46 para o PR#1 draft,
conferido, sem merge; (b) rodada 47 local, sem push — IFC4
exportado do federado um GUID + viewer próprio que lê o arquivo
de volta + validação estrutural independente, pranchas ABNT
IFC-01/IFC-02 e índice R47 de 31 folhas, lote-base Lavras 10x20.
CI não afirmado, sem merge, deploy, contato, gasto ou dado real.
Rota: Muse local; código do produto é sensível e não foi ao
pool nem ao Colab.

Selo em tudo: anteprojeto; executivo só com responsável técnico
habilitado e ART/RRT assinando cada folha, selo RT vazio. Cleber
é projetista, nunca engenheiro ou arquiteto. Software é
ferramenta, o veredito é do profissional habilitado. Identidade
do produto vigente (grafite/aço, Minerva âmbar contida), fora
identidade pessoal Instagram/Cartografia do Passo, tela limpa
sem bastidor (nome do formato fora da viewport).

## (a) Push da rodada 46 — conferido, sem merge

- Repo `diaseng/aurion-bim`, PR#1 draft, branch
  `fase0/ci-sem-mascara-glb-gitignore`: head
  `f7907d835329854e18708c3fe869a7b3f8553a44` (rodada 45) ->
  `564681eff64766f855c43c81ebb0338a6c3ca9b0` (rodada 46, 144
  arquivos de texto em `docs/rodada46-26dez/`, identidade não
  duplicada). Arquivos do PR 1445 -> 1589, commits 27 -> 28,
  `draft=true`, `merged=false`, aberto (conferido via
  `pull_request_read` após o push; `sinapi_mensal.py` relido no
  SHA novo). Ausência remota conferida antes; nada sobrescrito.
  Sem rate-limit nesta rota.
- Testes locais reconferidos antes do push: rodada 46 368/368.
- Binário que o conector não sobe, nomeado e local:
  `screenshots/desktop.png` da rodada 46.
- Check runs do PR#1 após o push: **0** (total_count 0). CI não
  afirmado; primeiro check segue pendência do dono. Staging em
  `workspace/aurion-rodada46-push/` + registro de sync ao lado.

## (b) Rodada 47: IFC4 exportado + viewer próprio

**`ifc_viewer.py`** sobre o federado das rodadas 20-46 intacto.
Exportação IFC4 em STEP texto (ISO 10303-21; esquema IFC4 da
ISO 16739-1 citado por número e assunto, nenhuma tabela
copiada), determinística (carimbo fixo declarado
2026-12-26T00:00:00, hash estável): projeto, terreno lote-base
10x20, edifício, 2 pavimentos (térreo 0,00 · cobertura 2,80 m),
parede ancorada nos níveis (3,60 m × 2,80 m = 10,08 m²) e as 65
instâncias do federado como elementos, **104 entidades, 66
elementos**. O GUID do modelo vira GlobalId IFC de 22 caracteres
(bijeção conferida: **67/67 GUIDs voltam na leitura**). Selo
anteprojeto, RT e ART/RRT vazios em conjunto de propriedades.
**Espessura da parede é campo do RT**: sem ela não há sólido
extrudado inventado — a parede sai sem representação sólida e
com a ausência nomeada; com espessura declarada em teste, o
sólido sai. Colocação sem posição no modelo sai sem placement,
nunca posição presumida.

**Validação estrutural independente** (parser que não usa o
exportador): moldura ISO-10303-21, esquema IFC4, ids únicos,
referências existentes, GlobalId válido e único, um único
projeto, contagens por tipo. **Recusa sem clamp** sem alterar o
estado anterior em 8 casos (vazio, truncado, esquema IFC2X3, id
duplicado, referência quebrada, sem fechamento). Não é
certificação nem validação de terceiro.

**Viewer próprio** lê o mesmo arquivo exportado: árvore espacial
projeto > terreno > edifício > pavimentos, contagens por tipo,
parede com dimensões do modelo. **Viewer de terceiro
(IfcOpenShell/BlenderBIM ou equivalente) segue ausência
declarada** — não foi instalado nem afirmado. Arquivo:
`modelo-anteprojeto.ifc` (SHA-256
`770210bacaf346feac1f26a10651145f02b4bc3d0ba3d783fc8978b6122ba974`,
igual byte a byte à exportação, conferido em teste).
Consolidado R45 intacto (0/21 campos do RT), orçamento R46
intacto (0/5 precificados). Matriz par a par: 4 pares, GUIDs
todos no modelo. Proxy 220 triângulos na viewport, 16.000 no
render. Lavras na régua intacta.

**Índice R47** (`indice-ifc-viewer.csv` + memória MD/JSON):
**31 folhas** (29 da R46 + IFC-01/IFC-02), escala 1:20
declarada, revisão R47, estado anteprojeto, executivo
`bloqueado_sem_assinatura_rt_art_rrt`, pendência do RT por folha
e SHA-256 de cada SVG conferido byte a byte em teste.

**Pranchas** (`pranchas_rodada47.py`, A3 paisagem, 1:20
declarada, carimbo Rev. R47, GUIDs do mesmo modelo, selo
anteprojeto, assinatura RT/ART-RRT vazia): **IFC-01**
exportação/validação (entidades, round-trip 67/67, hash, viewer
de terceiro e espessura em campo vazio); **IFC-02** viewer
próprio/árvore espacial (elementos lidos, parede, colocação e
terceiro ausentes). Na viewport, aba **Modelo aberto** sobre a
mesma planta com ficha "Modelo aberto — exportação e leitura"
(66 elementos, 104 registros, 67/67, 31 folhas, IFC-01/IFC-02,
externo/espessura/RT ausentes; bastidor zero no E2E). Ressalva
honesta repetida: a barra de abas segue rolando na horizontal e
pede agrupamento em rodada de interface.

## Screenshot da viewport

`screenshots/desktop.png` (1440x900, SHA-256
`d539b95374f0fbe4543c733a7dc3760803e81aa4077cd2c85e18df448749fcc9`,
conferido visualmente): aba Modelo aberto ativa, planta técnica
inteira do lote 10x20 m, overlay do arquivo aberto sobre a casa
e ficha "Modelo aberto — exportação e leitura", Minerva
contida, selo anteprojeto/ART-RRT e atribuição OpenStreetMap
(ODbL). É a viewport do projeto, não painel.

## Testes

385 testes, todos passando (`evidencia-testes.txt`): 17 novos da
rodada 47 (bijeção GUID/GlobalId, exportação determinística,
round-trip 67/67 com 104 entidades, espessura ausente sem
sólido e declarada com sólido, viewer árvore/ausências, recusa
sem clamp sem alterar em 8 casos, importação com hash, arquivo
.ifc igual à exportação, índice R47 31 folhas com hash e
bloqueio executivo, CSV, GUIDs/normas/ausências/proxy e
consolidados R45/R46, matriz par a par, pranchas com
selo/campo vazio, memória MD/JSON, viewport sem bastidor, régua
Lavras/selo) + 368 de regressão das rodadas 20-46, sem
alteração em testes antigos. E2E desktop
(`evidencia-screenshot.txt`): zero erro de console, zero rede,
zero bastidor, sem rolagem da página, planta inteira (SVG
771x701); abas anteriores intactas e Modelo aberto com 66
elementos, 67/67, 31 folhas, IFC-01/IFC-02 e ausências.

## Arquivos

- `ifc_viewer.py` — exportação IFC4, parser/validador
  independente, round-trip, viewer próprio, índice R47.
- `pranchas_rodada47.py`, `pranchas/IFC-01-*.svg`,
  `pranchas/IFC-02-*.svg`, `modelo-anteprojeto.ifc`,
  `indice-ifc-viewer.csv`, `memoria-ifc-viewer.md`,
  `memoria-ifc-viewer.json`.
- `propriedades.py` (ficha Modelo aberto), `gerar_viewport.py`
  (aba/overlay), `index.html`, `gerar_screenshot.mjs`.
- Base reaproveitada sem retrabalho: módulos das rodadas 20-46
  e `identidade/`.
- `tests/test_rodada47.py` (+ 20-46), `evidencia-testes.txt`,
  `evidencia-screenshot.txt`, `screenshots/desktop.png`. **Sem
  push da rodada 47** (pacote pronto aguardando aprovação: 153
  arquivos de texto no mesmo padrão `docs/rodada47-26dez/`,
  incluindo as 31 pranchas SVG, o índice CSV, as memórias
  MD/JSON e o `.ifc`; PNG fica local, conector só texto).

## Pronto comercial (estimativa honesta)

Aurion **~70% pronto, falta ~30%** (rodada 46: ~69%): push 46 no
PR e o IFC4 exportado/lido de volta com identidade preservada
fecham a rota de interoperabilidade própria, mas nenhum viewer
de terceiro abriu o arquivo, nenhuma base SINAPI real foi
importada (0/5 precificados) e executivo segue bloqueado sem RT
assinando (0/21 campos declarados); faltam abertura em viewer
externo com registro, arquivo mensal real e vínculos do
orçamentista, declarações reais do RT (incl. espessura e
colocação), cálculo de outros materiais, merge/check do PR#1,
agrupamento da barra de disciplinas, instalação/cobrança,
campos RT e validação com cliente.

**Estimativa para segunda-feira, 28/12/2026** (estimativa, não
compromisso): com aprovação do push da rodada 47 e mais uma
fatia do roadmap (agrupamento da barra de disciplinas ou SBOM),
o pronto comercial sobe para **~71%**; sem a fatia nova, fica em
~70% com o PR atualizado. Check do PR#1, viewer de terceiro,
base mensal real e campos RT dependem do dono/RT/orçamentista e
não entram na estimativa.

## Pendências do dono

- **Check do PR#1:** segue 0 check runs; CI não afirmado até
  aparecer check real. Merge não feito.
- **Branding no frontend** e **nomes Topos/Janus:** abertos.
- **Viewer de terceiro** (instalar/autorizar IfcOpenShell ou
  equivalente e registrar a abertura), **base mensal real +
  vínculos + BDI** (orçamentista/RT) e **campos RT/fonte (21
  nomeados no consolidado R45)**, incl. espessura da parede e
  colocação das instâncias.
- Push da rodada 47 quando aprovar; P0 restantes do roadmap
  (check PR#1, SBOM, agrupamento de abas) sem pular fila.
- Próximo lógico na fila: agrupamento da barra de disciplinas
  (ressalva repetida desde a rodada 46) ou SBOM.

## Descartado

Merge, push da rodada 47 sem aprovação, viewer de terceiro
afirmado sem abertura registrada, certificação IFC pelo
software, sólido com espessura presumida, colocação presumida de
instância, clamp de importação, tabela de norma copiada, norma
inventada, veredito/conformidade pelo software, pacote chamado
de executivo sem RT/ART-RRT, espelho de modelo por disciplina,
identidade pessoal no software, bastidor na tela, CI verde sem
check, pool/Colab com código do produto, vídeo nesta rota, dado
real/contato/gasto.
