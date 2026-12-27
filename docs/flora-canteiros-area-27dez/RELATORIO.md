# Flora canteiros + aplicar varias plantas na area — Aurion ~98,47% -> ~98,48%
Falta ~1,52% interno, fora de legenda. E8 orcamento em andamento em
paralelo (soma final coordenada). Interface congelada, atras da tela.
Ordem do dono 27/12 20:14: ferramentas muito usadas no Edificius,
inspiracao de fluxo em engenharia reversa limpa, nada copiado de
tela/texto/dataset/biblioteca ACCA.

Verificacao E2: ja havia canteiro retangular tipo area e distribuicao
grade de especie unica + caminho. Faltava a ferramenta canteiro de
contorno livre e a selecao de area com varias especies ao mesmo tempo.

Aplicado (aurion_flora_canteiros.py):
1. Ferramenta canteiro: contorno poligonal livre, borda tipo/largura/peca,
   solo e mulch por profundidade/espessura premissa fonte/data,
   quantitativo reconciliado (area, perimetro, pecas de borda, area util
   descontada faixa de borda premissa geometrica declarada, solo m3,
   mulch m3). Sem premissa = ausencia declarada; premissa sem fonte/data
   = recusa nomeada.
2. Selecionar area e aplicar varias plantas: mistura de especies com
   percentual de area (soma 100 ou recusa), densidade area_i/espacamento^2,
   grade com jitter pseudoaleatorio seed declarada reproduzivel (mesma
   seed = mesmo hash; seed diferente = outro arranjo), quotas maior resto
   soma == total, pontos dentro do contorno provado. Catalogo so
   fonte/data; especie nomeada sem fonte = quarentena.
3. Pincel: carimbos circulares, area efetiva uniao grade 0,25 m declarada,
   mesma mistura/quotas/seed.

Prova ensaio declarado kitnets: canteiro contorno com recorte 24 m2,
perimetro 26 m, borda pedra 52 pecas de 0,5 m, area util 20,1 m2,
solo 6,03 m3, mulch 1,005 m3. Area selecionada 24 m2 mistura
50/30/20 espacamentos 1,0/0,5/2,0 m seed 42: 42 plantas
(A 21, B 13, C 8) reconciliadas. Pincel 2 carimbos r=2 m: area
efetiva 20,75 m2, 36 plantas. 13/13 testes OK.
RT vazio, prefeitura NAO APROVADO, SINAPI por estado preco fora.
Pendentes nomeadas: catalogo especies real fonte/data, offset exato de
borda em contorno livre, copa/sombra/crescimento, posicoes do pincel no
contorno real (hoje quadrado equivalente declarado), tela->API ao
descongelar, merge/CI/PR #2, cliente.
