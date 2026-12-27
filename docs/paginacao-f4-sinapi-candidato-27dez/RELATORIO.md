# Aurion BIM — paginação F4: quantitativo das fiadas → candidato SINAPI MG (27/12/2026, noite10)

Partida relatada pelo pai: **~98,24%**, interface congelada, SINAPI
confirmado **0/147**, RT **0/21** (só ato do RT move), zero cliente, selo
Lavras genérico declarado, caixa da prefeitura vazia NÃO APROVADO,
marketing começa em Lavras (onda 0), golden 10×20 dentro da lei, Asaas por
último, nada publicado/contatado/gasto. Lacuna fechada atrás da tela:
**F4** da skill `paginacao-alvenaria-estrutural-aurion` (F1 contagem,
F2 prancha A1 e F3 clash MEP entregues nas rodadas anteriores).
Cleber Dias, projetista.

## % honesto

**+0,02 → ~98,26% do produto, falta ~1,74%** (faixa 97,8–98,4%). O
quantitativo contado agora chega à fila do RT já ligado às fichas e aos
candidatos reais da base MG — mas candidato não é orçamento: **SINAPI
confirmado 0/147, RT 0/21, especificação do bloco não declarada (F6
catálogo de fabricante 0), critério de medição não declarado, composição
para canaleta ausente (receita do RT), animação F5 0, fps não medido,
merge+CI/PR #2 pendente, gateway/NF/chave/termos live 0, produção/TLS 0,
corpus Minerva 0, cliente 0.** O que o mercado compra não se moveu.

## Entregue — `aurion_paginacao_f4.py` + `gerar_pacote.py` (atrás da tela)

- **Quantitativo derivado das fiadas, reconciliado**: alvenaria corrente
  **98,24 m²** (1.193 inteiros × 0,08 + 70 meios × 0,04; por parede
  frontal 16,64 / lateral D 30,64 / fundos 20,32 / lateral E 30,64) e
  canaleta de verga/contraverga **4,40 m** (11 × 0,40 m) **fora** do m².
  Hash do modelo F1 inalterado
  `ae46ddf7b98662a36e16dd9868aa3619588161ecaba9c469faa9cbb3f65c1171`;
  hash F4 `a00cbf2cc825f21719d1235ae09bf514b01f6169fa937a66053bd552bd6c0a12`.
  Divergiu 1 bloco do quantitativo F1: vínculo recusado nomeando a conta.
- **Item 1 — ficha `fam64-961927d835` "Parede vedação 14 cm" (m²)** ligada
  aos **33 candidatos reais** da base oficial SINAPI CAIXA 11/2026 UF MG
  (retrato top-5 de `sinapi-elementos-27dez`, só código/descrição/
  unidade/escore, nenhum preço copiado). **Nenhum candidato selecionado**:
  os 33 empatam em escore e o topo `composicao:101159` é espessura 10 cm
  contra parede de 14 cm — motor não desempata nem pelo topo nem pelo
  preço; eixos de escolha nomeados (material, furação, dimensão,
  espessura, preparo, aferição AF) para o RT decidir e justificar.
- **Seleção preparada, nunca confirmação**: com especificação declarada
  completa (material/tipo/espessura/preparo/fonte/data/justificativa)
  casando exatamente um candidato, ele vira "candidato selecionado para a
  fila do RT" (ensaio testado: cerâmico furado vertical 14 cm betoneira →
  `composicao:103324`); estado segue candidato, confirmado segue **0/147**.
  Especificação incompleta, espessura divergente da parede ou casamento
  ≠1: recusa nomeada.
- **Item 2 — ficha `vul-verga` (m), receita a montar**: os 8 candidatos da
  base são insumos de viga de madeira, incompatíveis com canaleta de
  alvenaria — ausência de composição nomeada, coeficiente não inventado;
  receita é do RT. Canaleta dentro do m² = dupla contagem recusada.
- **Ausências declaradas no pacote**: especificação do bloco da fixture
  F1 (F6), critério de medição da composição (vão descontado ou não — a
  quantidade é nomeada "área líquida paginada derivada das fiadas"),
  composição da canaleta, confirmação do RT.
- **Fail-closed herdado e novo**: UF ≠ MG recusa (candidato MG não orça
  outra UF), mês da base divergente de 2026-11 recusa, qualquer chave de
  preço recusa, multifamiliar/misto/econômico local no 10×20 recusa
  citando LC 156/2008 Anexo III (LC 377/2018) — 300 m²/12 m; hotelaria
  1.000 m²/20 m idem. RT vazio, selo genérico declarado, caixa
  "AGUARDANDO PROTOCOLO/APROVAÇÃO — NÃO APROVADO".
- **Pacote** em `pacote/`: `quantitativo-sinapi-candidato.csv` (coluna de
  preço vazia), `quadro-f4-sinapi-candidato.md`, `modelo-f4.json`,
  `manifesto.json` com SHA-256 e preço `null`.

## Testes / interface congelada

- **9/9 novos OK** (`evidencia-testes.txt`): conta à mão 98,24 m² +
  4,40 m por parede, candidato não escolhido sem especificação (topo
  10 cm nomeado), seleção 103324 continua candidato 0/147, especificação
  incompleta/divergente/sem casamento recusando, receita da canaleta +
  dupla contagem, UF/mês/preço, terreno fora da lei citando LC 156/2008,
  quantitativo divergente, hash estável/sensível. **Regressão F1:
  12/12 OK** (vendorizada em `tests/test_regressao_f1.py`; motor F1
  byte a byte idêntico ao das rodadas F1/F2/F3).
- **Interface congelada provada**: screenshot 1440×900
  (`screenshots/01-viewport-congelada.png`, erros/rede/overflow = 0,
  conferida visualmente) com SHA-256 **idêntico** ao das rodadas
  anteriores (`81d072b2ae27950f…`) e `index.html` idêntico
  (`843f17724f7d3ca9…`). Nenhum arquivo de UI tocado.
- Regeneração: `python3 gerar_pacote.py && python3 -m unittest discover
  -s tests && node gerar_screenshots.mjs`

## Marketing (onda 0 Lavras, rascunho)

`MARKETING-ATUALIZACAO-27DEZ.md` atualizado: livro de prova (98,24 m² +
4,40 m derivados das fiadas, 33 candidatos empatados, topo divergente
nomeado, nenhum preço), roteiro um-por-vez, legenda sem percentual,
lacuna no mesmo tamanho (0/147, RT vazio, zero cliente), lista do que
não dizer. **Nada publicado, ninguém contatado.**

## Concorrentes — onde cada um ainda ganha

Valores relatados pelo dono (27/12; não reverificados nesta rodada).

| Concorrente | Ganha em | Aurion responde |
|---|---|---|
| AltoQi (~R$ 10.704/ano) | base de custos própria, orçamento pronto | quantitativo das fiadas ligado a candidato SINAPI MG com empate e divergência nomeados; falta RT confirmar (0/147) e catálogo real |
| Revit (~R$ 10.735/ano) | autoria BIM, famílias, quantitativo maduro | área derivada bloco a bloco reconciliada com hash e recusa de dupla contagem; famílias/orçamento confirmado = falta |
| Archicad (~R$ 8.205–9.652/ano) | autoria/render/biblioteca | fila do RT pronta com eixos de escolha por item; biblioteca de blocos = falta (F6) |

Diferencial sustentado: o Aurion mostra os 33 candidatos empatados, diz
que o topo é da espessura errada e se recusa a escolher ou precificar sem
o RT — orçamento que não nasce de chute.

## Rota de delegação / descartado

Skills da casa: paginacao-alvenaria-estrutural-aurion (F4) →
demo-prova-numero-um-por-vez → terrenos-lavras-dentro-da-lei →
no-ai-slop no texto. Código local direto (CPU, stdlib); pool gratuito e
Colab não usados (F5 animação é Colab quando for). Descartado: escolher
candidato pelo topo/preço, copiar preço da base, inventar coeficiente de
receita, declarar critério de medição sem RT, tocar UI,
publicar/contatar, Asaas live, merge, PR #2.

## Falta / próximos passos (dono/RT)

1. **RT habilitado**: declarar especificação do bloco, escolher/confirmar
   candidato na fila (0/147), fechar critério de medição, montar receita
   da canaleta, assinar (0/21).
2. **Software**: F5 animação bloco por bloco no Colab (contador = modelo);
   F6 catálogos de fabricante com fonte/data; fps medido no aparelho
   declarado; selo oficial da Prefeitura quando localizado.
3. Merge+CI verde lido ao produto; **PR #2 só com o dono**. Gateway/NF/
   chave/termos (Asaas por último), produção/TLS, corpus Minerva, cliente.

## Push/commit (regra pétrea)

PUSH_PENDENTE
