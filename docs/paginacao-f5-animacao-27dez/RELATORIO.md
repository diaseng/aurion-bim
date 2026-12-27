# Aurion BIM — paginação F5: animação bloco por bloco determinística (27/12/2026, noite11)

Partida relatada pelo pai: **~98,26%**, interface congelada, SINAPI
confirmado **0/147**, RT **0/21**, zero cliente, selo Lavras genérico
declarado, caixa da prefeitura vazia NÃO APROVADO, marketing Lavras
onda 0, golden 10×20 dentro da lei, Asaas por último, nada
publicado/contatado/gasto. **Correção do dono (19:13): a base SINAPI
completa já está ingerida — não é lacuna.** A lacuna é só a
confirmação/seleção dos candidatos pelo RT (**0/147**), sem precificar
nem inventar. Lacuna fechada atrás da tela: **F5** (F1 contagem, F2
prancha, F3 clash, F4 candidato SINAPI nas rodadas anteriores).
Cleber Dias, projetista.

## % honesto

**+0,02 → ~98,28% do produto, falta ~1,72%** (faixa 97,82–98,42%). A
parede agora sobe bloco por bloco com contador reconciliado ao modelo —
mas animação de estudo não é obra nem aprovação: **confirmação/seleção
SINAPI pelo RT 0/147 (base completa ingerida, não lacuna), RT 0/21,
catálogo de fabricante F6 0 (fixture declarada), fps de render não
medido, merge+CI/PR #2 pendente, gateway/NF/chave/termos live 0,
produção/TLS 0, corpus Minerva 0, cliente 0.**

## Entregue — `aurion_paginacao_f5.py` + `gerar_animacao.py` (atrás da tela)

- **Sequência determinística reconciliada**: ordem declarada fiada
  crescente → ordem da parede → posição; **1.274 blocos** (1.193
  inteiros + 70 meios + 11 canaletas), cada um com `bloco_id` estável
  derivado de GUID da parede/fiada/posição/tipo. Hash do modelo F1
  conferido (`ae46ddf7…`); divergiu, animação recusa. Hash F5
  `4a0b2b6e47d6f44d4971a0485fd024a737265476ebf85ff5b440e3250b87aeb6`.
- **81 frames** (frame 0 vazio + passo de 16 blocos; último fecha em
  1.274), contador e por-tipo de **cada** frame reconciliados com a
  sequência — manifesto adulterado em 1 bloco é recusado nomeando o
  frame. `animacao/manifesto.json` traz câmera, seed, ordem completa,
  SHA-256 de cada frame e instancing por frame.
- **Mesma câmera / mesma seed**: isométrica fixa (azimute 45°, elevação
  30°), seed 20261227 registrada, jitter 0, nenhum movimento, nenhum
  sorteio — mesmo frame renderiza byte a byte igual (testado).
- **Instancing declarado**: batches por tipo (inteiro/meio/canaleta),
  **máx. 3 draw calls/frame** independente das instâncias (1.274 no
  frame final). É o desenho do manifesto, **fps de render NÃO medido
  nem prometido**; 12 fps é só a cadência de reprodução do arquivo.
- **Vídeo/GIF leves, locais, sem Colab**: `animacao/paginacao-f5.mp4`
  (160 KB, 7,75 s, H.264) e `animacao/paginacao-f5.gif` (428 KB),
  960×540, render CPU PIL + ffmpeg; 81 PNG em `animacao/frames/`.
  Canaleta âmbar, contador e fiada na tela, rodapé "ESTUDO DECLARADO —
  NÃO APROVADO · RT 0/21 · SINAPI 0/147". Frame final conferido
  visualmente (porta/janela e canaletas de verga/contraverga legíveis).
- **Fail-closed herdado**: multifamiliar/misto/econômico local no 10×20
  recusa citando LC 156/2008 Anexo III (LC 377/2018) — 300 m²/12 m;
  preço presente recusa; RT vazio, selo genérico declarado, caixa
  "AGUARDANDO PROTOCOLO/APROVAÇÃO — NÃO APROVADO". Nenhum preço, nenhum
  fabricante inventado.

## Testes / interface congelada

- **9/9 novos OK** (`evidencia-testes.txt`): contador final 1.274 por
  tipo, ordem determinística fiada crescente + hash estável, 81 frames
  monotônicos passo ≤16, câmera/seed fixos sem jitter, instancing ≤3
  draw calls, manifesto adulterado recusando, modelo divergente
  recusando pelo hash, terreno fora da lei + preço recusando, render do
  mesmo frame byte a byte igual e frame seguinte diferente.
  **Regressão F1: 12/12 OK.**
- **Interface congelada provada**: screenshot 1440×900
  (`screenshots/01-viewport-congelada.png`, erros/rede/overflow = 0) com
  SHA-256 **idêntico** ao das rodadas anteriores (`81d072b2ae27950f…`)
  e `index.html` idêntico (`843f17724f7d3ca9…`). Nenhum arquivo de UI
  tocado.
- Regeneração: `python3 gerar_animacao.py && python3 -m unittest
  discover -s tests && node gerar_screenshots.mjs`

## Decisões de autonomia (dono, 19:15)

Autonomia total registrada para aprovações internas/merges/CI/deploy
**provados**, mantidos os limites: gate formal/RT, dado real, contato,
gasto, Asaas e interface congelada. **PR #2: decisão de NÃO mergear
nesta frente** — sem prova/CI lida do PR nesta rodada, merge não é
seguro; segue com o dono. Nenhum deploy feito (nada provado para
deployar atrás da tela congelada).

## Marketing (onda 0 Lavras, rascunho)

`MARKETING-ATUALIZACAO-27DEZ.md` atualizado: livro de prova (animação
1.274 blocos contador reconciliado, base SINAPI completa ingerida como
fato — não lacuna —, confirmação do RT 0/147), roteiro um-por-vez,
legenda sem percentual, lacuna no mesmo tamanho, lista do que não
dizer (sem fps, sem preço, sem aprovação). **Nada publicado, ninguém
contatado.**

## Concorrentes — onde cada um ainda ganha

Valores relatados pelo dono (27/12; não reverificados nesta rodada).

| Concorrente | Ganha em | Aurion responde |
|---|---|---|
| AltoQi (~R$ 10.704/ano) | base de custos própria, orçamento pronto | base SINAPI completa ingerida + candidato ligado às fiadas; falta só o RT confirmar/selecionar (0/147) |
| Revit (~R$ 10.735/ano) | autoria BIM, famílias, visualização madura | parede sobe bloco por bloco com contador = modelo e hash; famílias/render fotorrealista = falta |
| Archicad (~R$ 8.205–9.652/ano) | autoria/render/biblioteca | animação determinística reproduzível (mesma câmera/seed); biblioteca de blocos = falta (F6) |

Diferencial sustentado: o contador da animação é o próprio modelo
reconciliado — o que sobe na tela é o que foi contado, bloco a bloco,
sem número de enfeite.

## Rota de delegação / descartado

Skills da casa: paginacao-alvenaria-estrutural-aurion (F5) →
demo-prova-numero-um-por-vez → terrenos-lavras-dentro-da-lei →
no-ai-slop no texto. Render local CPU (PIL/ffmpeg); Colab não usado
(viável local, mais leve). Descartado: prometer fps, câmera animada/
jitter, tocar UI, publicar/contatar, Asaas live, merge do PR #2 sem
prova/CI.

## Falta / próximos passos (dono/RT)

1. **RT habilitado**: confirmar/selecionar candidatos SINAPI (0/147 —
   base já ingerida), declarar especificação, assinar (0/21).
2. **Software**: F6 catálogos de fabricante com fonte/data (sem
   inventar fabricante); fps medido no aparelho declarado; selo oficial
   da Prefeitura quando localizado.
3. Merge+CI verde lido ao produto; **PR #2 só com prova/CI ou o dono**.
   Gateway/NF/chave/termos (Asaas por último), produção/TLS, corpus
   Minerva, cliente.

## Push/commit (regra pétrea)

Push via conector GitHub para branch nova
`aurion/paginacao-f5-animacao-27dez` em diaseng/aurion-bim, snapshot só
de texto em `docs/paginacao-f5-animacao-27dez/` (sem PNG/GIF/MP4), sem
merge, PR #2 não tocado. Commit e leitura de volta registrados no
retorno da rodada ao pai. (Esta seção não se autoatualiza após o push
para o hash do commit não divergir do snapshot enviado.)
