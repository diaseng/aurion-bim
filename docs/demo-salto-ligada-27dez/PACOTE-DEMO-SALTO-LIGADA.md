# Demo do salto Aurion — interface ligada executando (27/12/2026)

Pacote pronto para early adopter, refeito sobre a ligação tela→API entregue
em `ligacao-tela-api-27dez/` (143 ferramentas, 134 executando, 17 módulos).
**Rascunho: nada publicado, contatado ou gasto.** Skills na ordem:
marketing-comercial → design-grafico-marcas → no-ai-slop →
demo-prova-numero-um-por-vez → edicao-video. Identidade grafite/aço + âmbar
(produto), fonte substituta DejaVu declarada (Big Shoulders/Instrument Sans
não instaladas neste ambiente).

## O projeto único e como a captura foi feita

Kitnets de ensaio em Lavras/MG: lote **12×25 m (300 m²)**, frente de 12 m,
8 unidades, projeção 9×15 m, fundo com Flora + deck. Multifamiliar em Lavras
pede 300 m² e 12 m de frente (LC 156/2008 Anexo III, redação LC 377/2018):
o lote atende à régua de lote mínimo. **Ensaio declarado, sem cliente e sem
certidão.** Selo genérico, caixa da prefeitura vazia **NÃO APROVADO**, RT
vazio (0/21). Sem promessa de aprovação, certificação ou economia.
Percentual interno fora da peça.

Captura real declarada: servidor local da ligação tela→API no ar, navegador
headless clicando de verdade — aba do módulo, busca da ferramenta, entrada
editada quando declarado (Jupiter e Netuno com unidades = 8), botão
**Executar ferramenta**, resultado renderizado na tela e foto da tela de
trabalho. Foram 12 execuções com retorno HTTP 200, sem erro de página e sem
rede fora da origem; registro em `capturas/registro-capturas.json`, fotos em
`capturas/`. A cena de fechamento usa planta esquemática própria, declarada
na tela. Limite declarado: o rótulo e a viewport da interface ligada ainda
mostram o lote 10×20 de referência; os números executados e ditos na peça
são os do ensaio kitnets 12×25 (zoneamento 300 m²/frente 12 m, projeção
9×15 m, 8 unidades), conferidos executando cada ferramenta de novo em
`construir_demo.py`, com livro de prova em `exemplos/prova-demo-ligada.json`.

Vídeo: `demo-salto-ligada-78s-1080x1920.mp4`, 13 cenas de 6 s, legendas
queimadas em cada cena + `legendas.srt`, capa `capa-1080x1920.png`. Trilha
sintetizada própria (acordes gerados, sem biblioteca), loudnorm em dois
passes, medido -13,9 LUFS integrados e pico -6,5 dBFS. Sem voz: a legenda
carrega a fala. Conferência por ffprobe: H.264 1080×1920, 30 fps, AAC
48 kHz, 78,0 s.

## Roteiro da demo acompanhada (20 min, minuto a minuto, tela ligada)

| Min | Cena | Fala do apresentador | Clique e prova na tela |
|---|---|---|---|
| 0–1 | Abertura | "Um lote em Lavras, 12 por 25, 8 kitnets de ensaio. Vou clicar e executar cada disciplina sem trocar de programa." | Topos → ferramenta do projeto → Executar: zoneamento 300 m², frente 12 m, prefeitura NÃO APROVADO |
| 1–3 | Topos | "Terreno com pontos, curvas e movimentação calculados na tela." | Topos E1 → Executar: 24 pontos, desnível 2,36 m, curvas de 100,0 a 102,0 m |
| 3–4 | Lei municipal | "A lei entra carregada e confirmada regra a regra pelo RT. Sem confirmação, o programa declara a ausência e recusa o que não atende." | Leis municipais → Executar: 11 regras; kitnets em lote 10×20 recusado com veredito nomeado |
| 4–6 | Vulcano | "Estrutura com a sondagem do RT. O software calcula tudo, o RT concorda e assina." | Vulcano → Executar: 30 pilares, 44 vigas, 16 lajes, carga base 2.268 kN |
| 6–8 | Jupiter | "Edito a entrada para 8 unidades, na frente de vocês, e a elétrica conta ponto a ponto." | Jupiter, unidades = 8 → Executar: 96 pontos, 24 circuitos, 51.840 W |
| 8–10 | Netuno | "Mesmas 8 unidades na hidráulica, trecho e peça reconciliados." | Netuno, unidades = 8 → Executar: 160 trechos, 532,0 m de tubo, 472 peças |
| 10–11 | Visibilidade | "Cada disciplina vê só o seu elemento; a alvenaria vira fantasma-guia. Ocultar nunca apaga do modelo federado." | Jupiter + Alvenaria fantasma → Executar; alternar Sólido/Base 2D ao vivo |
| 11–13 | Flora/exterior | "Deck, pérgola e escada do fundo entram no mesmo quantitativo, com premissa declarada." | Flora exterior → Executar: deck 24 m², pérgola 24 m² |
| 13–14 | Lares/cozinha | "A cozinha de ensaio da unidade vira plano de corte." | Lares cozinha → Executar: 6 módulos, 74 peças de corte, 7 chapas |
| 14–15 | Frame | "A parede de ensaio vira painel com lista de peças para a fábrica." | Vulcano frame → Executar: 5 painéis, 65 peças |
| 15–17 | Saturno/SINAPI | "SINAPI sempre por estado. MG, regime e data-base declarados, XLS para o RT auditar. Seleção ainda sem confirmação do RT, e o orçamento sai lançado mesmo assim." | Saturno auditoria (UF MG, base 2026-11) → Executar: seleção 54/147, confirmado 0/147; Saturno orçamento → Executar: parede R$ 9.484,09, preço de outra UF em quarentena, BDI ausente até ser declarado |
| 17–19 | Lacuna | "Selo genérico, prefeitura NÃO APROVADO, RT vazio. A viewport ainda mostra o lote 10×20 de referência; os números que executei são do ensaio 12×25. Zero cliente até aqui." | Rodapé da tela: selo RT vazio 0/21, prefeitura NÃO APROVADO, SINAPI MG seleção 54/147 confirmado 0/147 |
| 19–20 | Convite | "Quer testar com um lote seu, numa demo acompanhada, com as suas premissas?" | Pergunta real, convite com consentimento, sem isca de comentário |

Oferta (só a aprovada): Aurion Profissional R$ 1.490 + R$ 1.490 + R$ 299/mês.
Não inclui assinatura do RT nem preço SINAPI não confirmado pelo RT.

## Storyboard do vídeo (78 s, 13 cenas de 6 s)

1. Um projeto só — captura Topos executado, 300 m², frente 12 m.
2. Topos — captura terreno executado, 24 pontos, desnível 2,36 m.
3. Lei municipal — captura leis executado, 11 regras, recusa do 10×20.
4. Vulcano — captura estrutura executada, 2.268 kN.
5. Jupiter — captura elétrica executada com unidades = 8, 96 → 24 → 51.840 W.
6. Netuno — captura hidráulica executada com unidades = 8, 532,0 m.
7. Visibilidade — captura Jupiter em alvenaria fantasma, executado.
8. Flora/exterior — captura exterior executado, deck e pérgola de 24 m².
9. Lares/cozinha — captura cozinha executada, 74 peças de corte.
10. Frame — captura painel executado, 5 painéis, 65 peças.
11. SINAPI/auditoria RT — captura Saturno executado, seleção 54/147, confirmado 0/147.
12. Saturno — captura orçamento executado, parede R$ 9.484,09 em MG.
13. A lacuna — planta esquemática própria declarada, RT vazio, convite à demo.

## Legenda/caption (rascunho, aprovar texto/canal/hora exatos)

Um lote em Lavras. Doze por vinte e cinco. Agora a tela executa.

Cliquei em cada disciplina e executei na interface ligada: terreno e lei
municipal com recusa nomeada, estrutura, elétrica contada ponto a ponto
(96 pontos, 24 circuitos), hidráulica reconciliada (532 m de tubo),
visibilidade por disciplina com alvenaria fantasma, exterior, cozinha que
vira plano de corte, parede que vira painel e orçamento SINAPI de Minas
Gerais com auditoria do RT. Um projeto só, todas as disciplinas.

É ensaio declarado: selo genérico, prefeitura NÃO APROVADO, RT vazio e
seleção SINAPI ainda sem confirmação do RT. Quem constrói em Lavras e quer
ver a demo acompanhada, chama no direct.

#AurionBIM #Lavras #BIM #ConstrucaoCivil #SINAPI

## Texto alternativo

Vídeo vertical de 78 segundos com fundo grafite e detalhes em âmbar. Treze
cenas numeradas mostram capturas reais da interface ligada do Aurion BIM
executando ferramentas de um projeto de ensaio de kitnets num lote 12 por 25
metros em Lavras: terreno, lei municipal, estrutura, elétrica, hidráulica,
visibilidade por disciplina, exterior, cozinha, painel de parede e orçamento
SINAPI de Minas Gerais, com os números de cada disciplina em legenda grande.
A última cena usa planta esquemática própria, declara RT vazio e prefeitura
não aprovado, e convida para demo acompanhada.

## Comentário fixado (rascunho)

Números do vídeo, executados na tela e conferidos de novo na API: lote de
ensaio 300 m² com frente de 12 m; elétrica com entrada editada para
8 unidades deu 96 pontos, 24 circuitos e 51.840 W; hidráulica nas mesmas
8 unidades deu 160 trechos, 532,0 m de tubo e 472 peças; parede
R$ 9.484,09 é SINAPI MG sem desoneração, base 2026-11, seleção 54/147 ainda
sem confirmação do RT (confirmado 0/147), sem BDI. A viewport da interface
ainda rotula o lote 10×20 de referência. Nada aqui é projeto aprovado.

## Checklist do apresentador

- [ ] Subir a interface ligada e conferir viewport limpa, sem bastidor.
- [ ] Dizer "ensaio declarado" na abertura e "RT vazio" no fechamento.
- [ ] Editar unidades para 8 na frente da pessoa, em Jupiter e Netuno.
- [ ] Mostrar a recusa dos kitnets em 10×20 com veredito nomeado.
- [ ] Alternar visibilidade Sólido/Fantasma/Base 2D ao vivo.
- [ ] SINAPI: falar UF, regime e data-base antes do valor; BDI só declarado.
- [ ] Declarar o limite da viewport 10×20 e da cozinha/frame de ensaio.
- [ ] Não prometer aprovação, certificação, economia ou prazo.
- [ ] Fechar com pergunta real e convite consentido, sem isca de comentário.
- [ ] Registrar objeção/resposta e atualizar o plano de marketing.

## Perguntas e respostas honestas

**Já dá para clicar em tudo isso na tela?**
Nas ferramentas ligadas, sim: são 143 ferramentas no registro, 134 executando
o kernel pela API com entradas editáveis e resultado na tela, nos 17
módulos. Nove itens de pesquisa/fila aparecem com bloqueio nomeado, sem
botão falso. O vídeo executa 12 delas, uma por cena.

**Isso aprova na prefeitura?**
Não. O selo é genérico, a caixa da prefeitura vai vazia com NÃO APROVADO e o
RT assina o projeto. O Aurion é ferramenta; o veredito é do profissional
habilitado.

**O preço do orçamento é garantido?**
É SINAPI do estado do projeto, com regime e data-base declarados e XLS para
o RT auditar e confirmar. Sem confirmação do RT, é preço lançado de ensaio,
não garantia. Preço de outra UF é recusado e vai para a quarentena.

**Por que a tela mostra lote 10×20 se o projeto é 12×25?**
A viewport da interface ligada ainda desenha o lote 10×20 de referência. Os
números executados nas cenas são do ensaio kitnets 12×25, e isso está
declarado na peça e no comentário fixado.

**Funciona para a minha cidade?**
Você carrega a lei municipal e confirma regra a regra; o programa trabalha
dentro das premissas confirmadas e recusa o que não atende, citando a fonte.

**Quanto custa?**
Profissional: R$ 1.490 + R$ 1.490 + R$ 299/mês. Não inclui assinatura do RT.

## Limites

Vídeo sem voz e sem render fotorrealista; capturas são da interface ligada
local em navegador headless, com a busca limpa antes da foto; cozinha e
frame são ensaios de unidade/parede declarados, não o prédio inteiro;
viewport ainda rotula o lote 10×20 de referência; deploy no staging privado,
merges/CI, catálogo RT, selo oficial, produção e cliente seguem pendentes
nomeados. Publicação só com texto, canal e hora exatos aprovados.
