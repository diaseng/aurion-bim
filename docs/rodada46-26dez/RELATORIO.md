# Aurion BIM, rodada 46 de 26/12/2026

Duas entregas: (a) push aprovado da rodada 45 para o PR#1 draft,
conferido, sem merge; (b) rodada 46 local, sem push — SINAPI
mensal importado (base com fonte/mês/UF + vínculo item-código +
BDI declarado) sobre o quantitativo Saturno, pranchas ABNT
ORC-01/ORC-02 e índice R46 de 29 folhas, no mesmo federado um
GUID, lote-base Lavras 10x20. CI não afirmado, sem merge, deploy,
contato, gasto ou dado real. Rota: Muse local; código do produto
é sensível e não foi ao pool nem ao Colab.

Selo em tudo: anteprojeto; executivo só com responsável técnico
habilitado e ART/RRT assinando cada folha, selo RT vazio. Cleber
é projetista, nunca engenheiro ou arquiteto. Software é
ferramenta, o veredito é do profissional habilitado. Identidade
do produto vigente (grafite/aço, Minerva âmbar contida), fora
identidade pessoal Instagram/Cartografia do Passo, tela limpa
sem bastidor (nome da base fora da viewport).

## (a) Push da rodada 45 — conferido, sem merge

- Repo `diaseng/aurion-bim`, PR#1 draft, branch
  `fase0/ci-sem-mascara-glb-gitignore`: head
  `4f079f341c6c54c6dce32b3236ca79fa0fe40032` (rodada 44) ->
  `f7907d835329854e18708c3fe869a7b3f8553a44` (rodada 45, 136
  arquivos em `docs/rodada45-26dez/`, identidade não duplicada).
  Arquivos do PR 1309 -> 1445, commits 26 -> 27, `draft=true`,
  `merged=false`, aberto (conferido via `pull_request_read` após
  o push; `calculo_completo.py` relido no SHA novo). Ausência
  remota do caminho conferida antes; nada sobrescrito. Sem
  rate-limit nesta rota.
- Testes locais reconferidos antes do push: rodada 45 351/351.
- Binário que o conector não sobe, nomeado e local:
  `screenshots/desktop.png` da rodada 45.
- Check runs do PR#1 após o push: **0** (total_count 0). CI não
  afirmado; primeiro check segue pendência do dono. Staging em
  `workspace/aurion-rodada45-push/` + registro de sync ao lado.

## (b) Rodada 46: SINAPI mensal importado

**`sinapi_mensal.py`** sobre o federado das rodadas 20-45 intacto.
A tabela SINAPI (CAIXA/IBGE) **não é embutida, raspada nem
inventada**: preço só entra de arquivo mensal importado pelo
usuário/orçamentista em CSV (`codigo;descricao;unidade;preco`),
com **fonte, mês de referência AAAA-MM e UF declarados** e
SHA-256 do arquivo registrado. Quantitativo Saturno de 5 itens
do modelo (cerâmica 5,40 m², nicho 1 un, ripado 3,36 m², rodapé
3,60 m, pintura 1,32 m²), GUID por item. **Vínculo declarado**
item -> código com unidade compatível (rodapé "m bruto" casa com
"m", não casa com "m²"); sem base ou sem vínculo, ausência
declarada e preço nunca zero. Com vínculo, só aritmética
conferível à mão: subtotal = quantidade do modelo × preço
importado; **total parcial nomeado parcial** enquanto houver
item sem preço; soma completa nomeada soma dos itens vinculados,
sem BDI e sem veredito. **BDI** é declaração do
orçamentista/RT com fonte; sem ela, ausência declarada, e total
com BDI só com todos os itens precificados. **Recusa sem clamp**
sem alterar o estado anterior: importação em 13 casos (vazio,
sem fonte, mês inválido, UF fora da lista, cabeçalho errado, sem
linha, preço zero/negativo/não numérico, código duplicado, campo
vazio, colunas erradas), vínculo em 5 (sem base, vazio, item ou
código fora, unidade incompatível) e BDI em 5. Hoje **0/5 itens
precificados** — nenhuma base real importada.

**Exemplo fictício separado** (rotulado, não aplicado ao modelo
nem às folhas): cerâmica 5,40 × R$ 100,00 = **R$ 540,00**;
pintura 1,32 × R$ 50,00 = **R$ 66,00**; total parcial
**R$ 606,00** (2/5, sem BDI). Conferência à mão nos testes com
base declarada de teste: 650,70 + 52,80 + 90,00 = 793,50 parcial
(3/5); soma completa 1.765,50 e BDI declarado de 20% =
2.118,60, nomeado aritmética sem veredito. Normas/fontes citadas
sem tabela e sem inventar norma: ABNT NBR 6492 e SINAPI
(CAIXA/IBGE) como fonte importada. Consolidado R45 intacto
(0/21 campos do RT). Matriz par a par: 8 pares, GUIDs todos no
modelo. Proxy 220 triângulos na viewport, 16.000 no render.
Lavras na régua intacta.

**Índice R46** (`indice-sinapi-mensal.csv` + memória MD/JSON):
**29 folhas** (27 da R45 + ORC-01/ORC-02), escala 1:20
declarada, revisão R46, estado anteprojeto, executivo
`bloqueado_sem_assinatura_rt_art_rrt`, pendência do RT por folha
e SHA-256 de cada SVG conferido byte a byte em teste.

**Pranchas** (`pranchas_rodada46.py`, A3 paisagem, 1:20
declarada, carimbo Rev. R46, GUIDs do mesmo modelo, selo
anteprojeto e assinatura do RT/ART-RRT vazia): **ORC-01** base
mensal importada (fonte/mês/UF/hash ou campo vazio nomeado);
**ORC-02** quantitativo precificado parcial (quantidade do
modelo, código/preço ou campo vazio, total parcial nomeado, BDI
campo do RT). Na viewport, aba **Orç. mensal** sobre a mesma
planta com ficha "Orçamento mensal — base importada" (5 itens,
0/5, 29 folhas, ORC-01/ORC-02, base/vínculo/BDI ausentes; nome
da base fora da tela, bastidor zero conferido no E2E). Ressalva
honesta repetida: a barra de abas segue rolando na horizontal e
pede agrupamento em rodada de interface; a aba nova entra
rolada, sem quebrar layout.

## Screenshot da viewport

`screenshots/desktop.png` (1440x900, SHA-256
`a99ea4c650378426ce57448743eb9b342421f0be71c48462d30aa9b91c7f90c8`,
conferido visualmente): aba Orç. mensal ativa, planta técnica
inteira do lote 10x20 m, overlay da base mensal sobre a casa e
ficha "Orçamento mensal — base importada", Minerva contida,
selo anteprojeto/ART-RRT e atribuição OpenStreetMap (ODbL). É a
viewport do projeto, não painel.

## Testes

368 testes, todos passando (`evidencia-testes.txt`): 17 novos da
rodada 46 (quantitativo 5 itens/GUIDs, sem base ausência sem
preço zero, importação com fonte/mês/UF/hash, vínculo com
subtotal/total parcial à mão 793,50, soma completa 1.765,50 e
BDI 20% = 2.118,60 sem veredito, exemplo fictício 540/66/606
não aplicado, recusa sem clamp sem alterar em 13+5+5 casos,
índice R46 29 folhas com hash recomputado e bloqueio executivo,
CSV, GUIDs/normas/ausências/proxy e consolidado 0/21, matriz par
a par, vista sem preço, pranchas sem e com base, memória
MD/JSON, viewport sem nome da base na tela, régua Lavras/selo)
+ 351 de regressão das rodadas 20-45, sem alteração em testes
antigos. E2E desktop (`evidencia-screenshot.txt`): zero erro de
console, zero rede, zero bastidor, sem rolagem da página,
planta inteira (SVG 771x701); abas anteriores intactas e
Orç. mensal com 5 itens, 0/5, 29 folhas, ORC-01/ORC-02 e
ausências.

## Arquivos

- `sinapi_mensal.py` — importação da base mensal, vínculo
  item-código, BDI declarado, índice R46 com hash.
- `pranchas_rodada46.py`, `pranchas/ORC-01-*.svg`,
  `pranchas/ORC-02-*.svg`, `indice-sinapi-mensal.csv`,
  `memoria-sinapi-mensal.md`, `memoria-sinapi-mensal.json`.
- `propriedades.py` (ficha Orçamento mensal),
  `gerar_viewport.py` (aba/overlay), `index.html`,
  `gerar_screenshot.mjs` — ficha/aba/overlay/E2E novos.
- Base reaproveitada sem retrabalho: módulos das rodadas 20-45
  e `identidade/`.
- `tests/test_rodada46.py` (+ 20-45), `evidencia-testes.txt`,
  `evidencia-screenshot.txt`, `screenshots/desktop.png`. **Sem
  push da rodada 46** (pacote pronto aguardando aprovação: 144
  arquivos de texto no mesmo padrão `docs/rodada46-26dez/`,
  incluindo as 29 pranchas SVG, o índice CSV e as memórias
  MD/JSON; PNG fica local, conector só texto).

## Pronto comercial (estimativa honesta)

Aurion **~69% pronto, falta ~31%** (rodada 45: ~68%): push 45 no
PR e o SINAPI mensal importado fecham a rota de preço com fonte
(base + vínculo + BDI declarados, total parcial honesto), mas
nenhuma base real foi importada (0/5 precificados) e executivo
segue bloqueado sem RT assinando (0/21 campos declarados);
faltam arquivo mensal real e vínculos do orçamentista,
declarações reais do RT, cálculo de outros materiais, IFC em
viewer real, merge/check do PR#1, agrupamento da barra de
disciplinas, instalação/cobrança, campos RT e validação com
cliente.

**Estimativa para segunda-feira, 28/12/2026** (estimativa, não
compromisso): com aprovação do push da rodada 46 e mais uma
fatia do roadmap (IFC em viewer real), o pronto comercial sobe
para **~70%**; sem a fatia nova, fica em ~69% com o PR
atualizado. Check do PR#1, base mensal real e campos RT
dependem do dono/RT/orçamentista e não entram na estimativa.

## Pendências do dono

- **Check do PR#1:** segue 0 check runs; CI não afirmado até
  aparecer check real. Merge não feito.
- **Branding no frontend** e **nomes Topos/Janus:** abertos.
- **Base mensal real + vínculos + BDI** (orçamentista/RT) e
  **campos RT/fonte (21 nomeados no consolidado R45)**: limites
  de serviço, coeficientes/vãos e comercial HID/ELE reais, além
  dos já abertos (ancoragem/emenda/estribos,
  aberturas/revestimento, dobra/raio/gancho, fundação/solo com
  sondagem, bitola/As requerido, seção/material/resistência,
  velocidade do local, aparelho real, circuito do forno).
- Push da rodada 46 quando aprovar; P0 restantes do roadmap
  (check PR#1, IFC em viewer real, SBOM) sem pular fila.
- Próximo lógico na fila: IFC em viewer real.

## Descartado

Merge, push da rodada 46 sem aprovação, tabela SINAPI embutida/
raspada/inventada, preço sem fonte/mês/UF, preço zero no lugar
de ausência, vínculo com unidade incompatível, clamp de
importação/vínculo/BDI, total parcial chamado de orçamento
fechado, soma/BDI chamados de veredito, exemplo fictício
aplicado ao modelo ou às folhas, nome da base como bastidor na
viewport, veredito/conformidade pelo software, pacote chamado
de executivo sem RT/ART-RRT, espelho de modelo por disciplina,
identidade pessoal no software, bastidor na tela, CI verde sem
check, pool/Colab com código do produto, vídeo nesta rota, dado
real/contato/gasto, edição dos documentos compartilhados
(roadmap/panorama/aprendizado).
