# Aurion BIM — paginação F2+F3: prancha A1 + clash MEP nas fiadas (27/12/2026, noite9)

Partida relatada pelo pai: **~98,21%**, interface congelada, SINAPI confirmado
**0/147**, RT **0/21** (inalterados, só ato do RT), zero cliente, Asaas
desligado/por último, nada publicado/contatado/gasto, cron SINAPI **não
instalado** nesta rodada. Lacunas fechadas atrás da tela: **F2** (elevação em
prancha A1 com selo) e **F3** (clash MEP nas fiadas) da skill
`paginacao-alvenaria-estrutural-aurion`, + plano de cena leve P0 medido no
dado. Cleber Dias, projetista.

## % honesto

**+0,03 → ~98,24% do produto, falta ~1,76%** (faixa 97,8–98,4%). F2+F3 são
as duas fatias que transformam a contagem da F1 em documento de protocolo e
coordenação com instalações — mas seguem com fixture/premissa declarada:
**catálogo de fabricante 0 (F6), modelo oficial do selo não localizado (selo
genérico declarado), quantitativo→código SINAPI 0 (F4), SINAPI confirmado
0/147, RT 0/21, animação bloco por bloco 0 (F5, Colab), fps não medido,
merge+CI/PR #2 pendente, gateway/NF/chave/termos live 0, produção/TLS 0,
corpus Minerva 0, cliente 0.** O que o mercado compra não se moveu.

## Entregue — `aurion_paginacao_f2f3.py` + `gerar_pacote.py` (atrás da tela)

### F3 — clash MEP nas fiadas, fail-closed

- **4 elementos MEP de premissa declarada** (fonte/data nomeadas; não é
  catálogo nem projeto do RT): caixa de passagem CX-ELET-01, eletroduto
  vertical ELET-VERT-01, tubulação HID-HORIZ-01 e ponto hidráulico
  PONTO-HID-01, cada um amarrado à parede do modelo federado (GUID conferido
  quando declarado).
- **11 interseções MEP×bloco nomeadas** (parede/fiada/tipo/posição/área),
  **0 bloqueantes**, **10 blocos furados contados**: caixa fura 1 inteiro
  (fiada 5 frontal), eletroduto sobe as fiadas 1–5, tubulação de 1.600 mm
  atravessa 4 inteiros da fiada 2 dos fundos, ponto fura 1 inteiro — conta
  conferida à mão (1+5+4+1=11; caixa e eletroduto furam o mesmo inteiro da
  fiada 5 em trechos vizinhos, sem se sobrepor).
- **Quantitativo inalterado e reconciliado**: 1.274 blocos (1.193 inteiros,
  70 meios, 11 canaletas), hash do modelo F1
  `ae46ddf7b98662a36e16dd9868aa3619588161ecaba9c469faa9cbb3f65c1171`;
  bloco furado continua contado e nomeado, nunca some da conta.
- **Bloqueante recusa o pacote nomeando parede/fiada**, sem ajuste
  silencioso: furo não declarado, furo sem detalhe declarado, clash sobre
  canaleta de verga/contraverga, clash sobre abertura (porta/janela),
  MEP×MEP na mesma parede, diâmetro/profundidade maior que a espessura
  declarada (140 mm), GUID divergente, MEP fora da parede, sem fonte/data
  ou tipo não declarado.
- Leis herdadas da F1 e testadas de novo: preço proibido (SINAPI MG só
  candidato, confirmado 0/147), multifamiliar/misto/econômico local no
  10×20 recusa citando LC 156/2008 Anexo III (LC 377/2018) — 200 m²/10 m só
  residencial popular/unifamiliar; hotelaria 1.000 m²/20 m. Sem RT parede
  nunca sai "estrutural": estudo declarado, RT vazio.

### F2 — elevação em prancha A1 com selo de Lavras

- **Folha A1 841×594 mm** (formato de protocolo físico em Lavras, LC
  425/2021; A3 recusado como F2), PAG-01/01, revisão R00, elevações das 4
  paredes em **1:100 físico** (eixos dimensionados em mm de papel), detalhe
  ampliado 1:20 declarado da frontal (clash em vermelho, canaletas de
  verga/contraverga em âmbar), quadro clash, quantitativo por parede,
  legenda, notas/premissas e hash do modelo + hash F2/F3
  `7e790cd7d17b8ec5ce6462a29b5c79f3756cbf8fb21cf3d493c17c9cdeeb147a` na folha.
  Digital 1:1 no JSON.
- **Selo genérico declarado**: modelo oficial da Prefeitura de Lavras não
  localizado (busca pública 27/12/2026) — declarado na folha, com campos de
  proprietário/endereço/lote-quadra-bairro/inscrição vazios, projetista
  Cleber Dias (não RT), RT vazio (0/21) e caixa tracejada **"ESPAÇO PARA
  CARIMBO/APROVAÇÃO — PREFEITURA DE LAVRAS · AGUARDANDO
  PROTOCOLO/APROVAÇÃO — NÃO APROVADO"**, protocolo/DAP/alvará vazios.
  Nunca "aprovado pela prefeitura". Selo sem a declaração de genérico, RT/
  protocolo/DAP/alvará/proprietário preenchidos pelo software, escala fora
  de 1:100 ou caixa sem NÃO APROVADO: recusa nomeada.
- **Pacote** em `pacote/`: `prancha-paginacao-clash-A1.pdf`,
  `quadro-clash-cena-leve.md`, `modelo-f2f3.json`, `manifesto.json` com
  SHA-256 e preço `null`. Sem preço em nenhum arquivo.

### Cena leve P0 (skill cena-3d-bonita-leve, medido no dado)

- Técnicas nomeadas com onde/parâmetro/custo/como desligar: **14 instancing**
  e **21 batching** (1.274 blocos → **3 draw calls**, um lote por tipo, GUID
  preservado no dado), **19 frustum culling** (recorte só frontal desenha
  236, quantitativo segue 1.274 — contagem nunca depende do desenho),
  **22 LOD/proxy** (caixa de 12 triângulos/bloco = 15.288 triângulos de
  proxy). DOF/motion blur/bloom desligados na viewport de projeto.
- **FPS não medido** nesta rodada (sem aparelho declarado): nenhum número
  de fps entra em marketing até medir com livro de prova.

## Testes / interface congelada

- **14/14 novos OK** (`evidencia-testes.txt`): contagem clash à mão
  (11 interseções, 10 furados), quantitativo/hash inalterados, furo e
  detalhe não declarados bloqueando com fiada nomeada, canaleta de verga,
  abertura, MEP×MEP, diâmetro > 140 mm, sem fonte/fora da parede/GUID
  divergente, folha A1/selo/caixa vazia, 6 recusas de folha, cena leve
  (1.274→3, proxy, culling 236≠1.274), terreno/preço herdados, hash
  estável/sensível. **Regressão F1: 12/12 OK.**
- **Interface congelada provada**: screenshot 1440×900
  (`screenshots/01-viewport-congelada.png`, erros/rede/overflow = 0) com
  SHA-256 **idêntico** ao das rodadas anteriores
  (`81d072b2ae27950f…`) e `index.html` idêntico:
  `843f17724f7d3ca935b56461004cf1690e5fa8a27e097b019ca046658f35156d`.
  Nenhum arquivo de UI tocado; motor atrás da tela.
- Prancha conferida visualmente (`screenshots/prancha-A1-pagina-1.png`):
  elevações 1:100 com MEP em vermelho, detalhe 1:20 com verga/contraverga
  em âmbar, quadro clash, selo genérico e caixa NÃO APROVADO legíveis.
- Regeneração: `python3 gerar_pacote.py && python3 -m unittest discover -s
  tests && node gerar_screenshots.mjs`

## Marketing (onda 0 Lavras, rascunho)

`MARKETING-ATUALIZACAO-27DEZ.md` atualizado: livro de prova (11 interseções
nomeadas, prancha A1, 1.274→3 draw calls, fps não medido declarado),
roteiro um-por-vez ("o eletroduto fura 5 fiadas; o Aurion nomeia as 5"),
legenda sem percentual, lacuna no mesmo tamanho (selo genérico, RT vazio,
SINAPI 0/147, zero cliente), lista do que não dizer. **Nada publicado,
ninguém contatado** — campanha só com texto+canal+hora aprovados por peça.

## Concorrentes — onde cada um ainda ganha

Valores relatados pelo dono (27/12; não reverificados nesta rodada).

| Concorrente | Ganha em | Aurion responde |
|---|---|---|
| AltoQi (~R$ 10.704/ano) | base de custos própria, orçamento pronto | clash MEP nomeado por fiada + quantitativo reconciliado ligado a candidato SINAPI MG; falta RT confirmar (0/147) e catálogo real |
| Revit (~R$ 10.735/ano) | autoria BIM, famílias, DWG maduro, clash maduro | clash que recusa o pacote nomeando fiada/bloco + prancha A1 com selo de Lavras e caixa NÃO APROVADO; famílias/DWG = falta |
| Archicad (~R$ 8.205–9.652/ano) | autoria/render/biblioteca | elevação A1 gerada do modelo contado com detalhe de clash; biblioteca de blocos/MEP = falta (F6) |

Diferencial sustentado: instalação e alvenaria na mesma conta reconciliada
— cada furo é nomeado por parede/fiada/bloco, o pacote se recusa a fechar
sobre verga/abertura/sem detalhe, e a folha A1 diz na cara que o selo é
genérico, o RT está vazio e a prefeitura ainda não aprovou nada.

## Rota de delegação / descartado

Skills da casa: paginacao-alvenaria-estrutural-aurion (F2+F3) →
cena-3d-bonita-leve-30-tecnicas (P0 instancing/batching/culling/LOD) →
demo-prova-numero-um-por-vez → terrenos-lavras-dentro-da-lei → no-ai-slop
no texto. Código local direto (CPU, stdlib + matplotlib da casa); pool
gratuito e Colab não usados (animação bloco por bloco é F5, e vídeo é
sempre Colab quando for). Descartado: fingir modelo oficial do selo, chamar
A3 de protocolo, número de fps sem medir, detalhe executivo de furo sem RT,
preço SINAPI, tocar UI, publicar/contatar, Asaas live, merge, PR #2,
instalar cron.

## Falta / próximos passos (dono/RT/prefeitura)

1. **RT habilitado**: classificação/dimensionamento, detalhe executivo de
   furo/verga/graute, confirmar SINAPI na fila (0/147), assinar (0/21).
2. **Dono/prefeitura**: modelo oficial do selo (DWG) + decreto do DAP →
   trocar o selo genérico pelo oficial sem mudar o motor.
3. **Software, fatias restantes**: F4 quantitativo → candidato SINAPI MG
   com código; F5 animação bloco por bloco no Colab com contador = modelo;
   F6 catálogos de fabricante (bloco e MEP) com fonte/data; fps medido no
   aparelho declarado p/ livro de prova.
4. Merge+CI verde lido ao produto; **PR #2 só com o dono**. Gateway/NF/
   chave/termos (Asaas por último), produção/TLS, corpus Minerva, cliente.
   Cron SINAPI mensal segue **não instalado** (nomeado: instalar é ato com
   cartão/aprovação próprios, fora desta rodada).

## Push/commit (regra pétrea)

Push pendente de execução/leitura nesta rodada — linha atualizada após o
push com branch/commit conferidos no GitHub, sem merge, PR #2 intocado.
