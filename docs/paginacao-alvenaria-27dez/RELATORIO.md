# Aurion BIM — paginação de alvenaria F1: motor de fiadas + contagem reconciliada (27/12/2026, noite8)

Partida relatada pelo pai: **~98,18%**, interface congelada, SINAPI confirmado
**0/147**, RT **0/21**, zero cliente, Asaas desligado/por último, nada
publicado/contatado/gasto. Skill nova da casa aplicada:
`paginacao-alvenaria-estrutural-aurion` (F1) + `demo-prova-numero-um-por-vez`.
Último passo anterior: DXF Lavras em `dxf-exportacao-lavras-27dez/`.
Cleber Dias, projetista.

## % honesto

**+0,03 → ~98,21% do produto, falta ~1,79%** (faixa 97,8–98,4%). O motor de
fiadas com contagem reconciliada é a capacidade do gancho de demo (bloco por
bloco contado sem contar na mão), mas é F1 com fixture declarada: **catálogo
de fabricante 0 (F6), prancha A1 com selo 0 (F2 só ensaio A3), clash MEP nas
fiadas 0 (F3), SINAPI confirmado 0/147, RT 0/21, animação bloco por bloco 0
(F5), merge+CI/PR #2 pendente, gateway/NF/chave/termos live 0, produção/TLS
0, corpus Minerva 0, cliente 0.** O que o mercado compra não se moveu.

## Entregue — `aurion_paginacao.py` + `gerar_pacote.py` (atrás da tela)

- **Parede como elemento do modelo**: GUID determinístico, eixo
  (início/direção), comprimento/altura em mm inteiros, aberturas com
  posição/tamanho/peitoril, encontros L/T/cruz com dono da fiada par
  declarado, classificação declarada. Mesmo GUID na elevação, na lista 3D
  (centro de cada bloco) e no quantitativo.
- **Bloco só de fixture declarada**: fonte nomeada "FIXTURE DECLARADA de
  ensaio Aurion 27/12/2026 (premissa nomeada; não é catálogo de fabricante
  nem padrão chutado)", data 2026-12-27, junta 10 mm, inteiro/meio/canaleta
  400/200/400×200 nominais, compensador-100, espessura 140. Sem fonte/data
  no catálogo: recusa nomeando a ausência.
- **Normalização ao módulo**: preenchimento exato por DP com objetivo
  escrito (minimizar cortes, depois compensadores, depois meios). Fora do
  módulo com compensador declarado resolve (4.100 mm = 10 inteiros +
  compensador-100); sem ele, **recusa nomeando a sobra em mm** (100 mm,
  150 mm nos testes). Corte só declarado, contado e nomeado (`corte-150`),
  nunca escondido. Altura fora do módulo vertical também recusa com sobra.
- **Aberturas reservadas com verga/contraverga declaradas**: fiada da verga
  e da contraverga viram canaleta sobre o vão + apoio declarado (200 mm
  cada lado no golden); abertura sem verga, ou janela sem contraverga,
  **bloqueia nomeando a abertura**. Canaleta que não fecha no módulo com o
  apoio declarado recusa.
- **Amarração alternada declarada**: fiada ímpar deslocada de meio módulo;
  quebra só no início de segmento após abertura/verga/encontro, nomeada no
  desenho. Encontro L/T: na fiada da outra parede, recuo de 1 módulo
  declarado (premissa de ensaio, detalhe executivo é do RT).
- **Contagem reconciliada**: total por tipo = soma das fiadas = soma das
  elevações (recontagem independente da elevação serializada) = lista 3D =
  quantitativo. Divergiu 1 bloco: pacote recusado nomeando tipo, parede e
  fiada — sem ajuste silencioso (teste com adulteração).
- **Golden Lavras 10×20, projeção 8×12, sem dado de cliente**: altura
  premissa 2.600 mm (13 fiadas), porta 800×2.000 e janela 1.200×1.000
  (peitoril 1.000) na frontal. **Total reconciliado: 1.274 blocos —
  1.193 inteiros, 70 meios, 11 canaletas** (verga porta 3 + verga janela 4
  + contraverga 4, conferido à mão). Hash do modelo
  `ae46ddf7b98662a36e16dd9868aa3619588161ecaba9c469faa9cbb3f65c1171`.
- **Classificação sem RT recusa**: parede chamada "estrutural" sem
  classificação/dimensionamento do RT com ART/RRT é recusada; saída é
  estudo declarado, RT vazio (0/21), prefeitura "AGUARDANDO
  PROTOCOLO/APROVAÇÃO — NÃO APROVADO". RT ou prefeitura preenchidos pelo
  software: recusa. Software é ferramenta; veredito é do profissional
  habilitado.
- **Preço proibido**: chave de preço em qualquer nível recusa; SINAPI MG
  entra só como candidato (estado `candidato`, confirmado **0/147**,
  `precifica: false`); SINAPI "confirmado" recusa. Nenhum R$ no pacote.
- **Terreno dentro da lei**: multifamiliar/misto/econômico local no 10×20
  recusa citando LC 156/2008 Anexo III (LC 377/2018) — 300 m²/12 m; 200
  m²/10 m só residencial popular/unifamiliar; hotelaria 1.000 m²/20 m.
- **Pacote** em `pacote/`: elevação das 4 paredes em PDF A3 de ensaio
  declarado (protocolo físico em Lavras é A1/A0 — F2), quadro de contagem
  reconciliada com GUIDs, `modelo-paginado.json` (fiadas + lista 3D +
  quantitativo) e `manifesto.json` com SHA-256 e preço `null`.

## Testes / interface congelada

- **12/12 novos OK** (`evidencia-testes.txt`): cômodo retangular 4.000×3.200
  contagem à mão (418 inteiros + 48 meios = 466, aritmética no teste),
  encontro T à mão (18+2), porta+janela mesma parede (11 canaletas à mão),
  fora de módulo (compensador / recusa sobra 100 e 150 mm / corte nomeado),
  abertura sem verga e janela sem contraverga (bloqueio), reconciliação
  mesmo GUID/hash + divergência de 1 bloco recusada nomeando parede/fiada,
  golden sem dado de cliente com laterais/fundos conferidos à mão
  (377+12, 248+12), estrutural sem RT recusa, preço proibido + SINAPI
  candidato 0/147, multifamiliar/misto/econômico no 10×20 recusa citando a
  lei, sem catálogo declarado recusa, regressão de hash (mudar bloco muda
  hash/contagem, desfazer volta).
- **Interface congelada provada**: screenshot 1440×900
  (`screenshots/01-viewport-congelada.png`, erros/rede/overflow = 0) com
  SHA-256 **idêntico** ao das rodadas anteriores
  (`81d072b2ae27950f…`) e `index.html` idêntico:
  `843f17724f7d3ca935b56461004cf1690e5fa8a27e097b019ca046658f35156d`.
  Nenhum arquivo de UI tocado; motor atrás da tela.
- Elevação conferida visualmente (`screenshots/elevacoes-pagina-1.png`):
  amarração alternada, recuo do encontro, canaletas de verga/contraverga em
  âmbar sobre porta e janela, selo de ensaio com RT vazio e NÃO APROVADO.
- Regeneração: `python3 gerar_pacote.py && python3 -m unittest discover -s
  tests && node gerar_screenshots.mjs`

## Marketing (onda 0 Lavras, rascunho)

`MARKETING-ATUALIZACAO-27DEZ.md`: livro de prova com o número reconciliado
(1.274 blocos, fonte/data/hash), roteiro um-por-vez da skill de demo,
legenda sem percentual, lacuna no mesmo tamanho (RT vazio, SINAPI 0/147,
zero cliente), lista do que não dizer. **Nada publicado, ninguém contatado.**

## Concorrentes — onde cada um ainda ganha

Valores relatados pelo dono (27/12; não reverificados nesta rodada).

| Concorrente | Ganha em | Aurion responde |
|---|---|---|
| AltoQi (~R$ 10.704/ano) | base de custos própria, orçamento pronto | quantitativo reconciliado ligado a candidato SINAPI MG; falta RT confirmar (0/147) e catálogo real |
| Revit (~R$ 10.735/ano) | autoria BIM, famílias, DWG maduro | paginação fiada a fiada com GUID único elevação=3D=quantitativo + validadores Lavras; famílias/DWG = falta |
| Archicad (~R$ 8.205–9.652/ano) | autoria/render/biblioteca | elevação de ensaio gerada do modelo contado + render próprio; biblioteca de blocos = falta (F6) |

Diferencial sustentado: a contagem que sai do Aurion já nasce reconciliada
entre fiada, elevação, 3D e quantitativo com o mesmo GUID — e o pacote se
recusa a fechar se divergir um bloco, com RT vazio e SINAPI 0/147 ditos na
própria folha.

## Rota de delegação / descartado

Skills da casa: paginacao-alvenaria-estrutural-aurion →
demo-prova-numero-um-por-vez → terrenos-lavras-dentro-da-lei → no-ai-slop no
texto. Código local direto (CPU, stdlib + matplotlib da casa); pool gratuito
e Colab não usados (animação bloco por bloco é F5, e vídeo é sempre Colab
quando for). Descartado: copiar número/cena do reel de origem, dimensão de
bloco chutada, chamar parede de estrutural sem RT, preço SINAPI, tocar UI,
publicar/contatar, Asaas live, merge, PR #2.

## Falta / próximos passos (dono/RT/prefeitura)

1. **RT habilitado**: classificação/dimensionamento das paredes, detalhe de
   encontro/verga/graute, confirmar SINAPI na fila (0/147), assinar (0/21).
2. **Software, fatias da skill**: F2 elevação em prancha A1 com selo de
   Lavras; F3 clash MEP nas fiadas; F4 quantitativo → candidato SINAPI MG
   com código; F5 animação bloco por bloco no Colab com contador = modelo;
   F6 catálogos de fabricante com fonte/data.
3. Merge+CI verde lido ao produto; **PR #2 só com o dono**. Gateway/NF/
   chave/termos (Asaas por último), produção/TLS, corpus Minerva, cliente.

## Push/commit (regra pétrea)

Push em branch nova de diaseng/aurion-bim, sem merge, PR #2 intocado —
registro abaixo após leitura de volta. (Linha atualizada localmente após o push.)
