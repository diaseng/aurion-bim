# Memoria armadura e detalhamento com RT declarado (rodada 39)

casa unifamiliar ficticia, lote-base 10x20 m, armadura/detalhamento com RT declarado.

Demandas: rodada 37 (carga vertical) via rodada 38 (secoes), mesmo federado; demanda arredondada a 3 casas da memoria.

Elementos declarados pelo RT: nenhum. Ausencia declarada: escada, rampa, fundacao.

Normas citadas: ABNT NBR 6118 (projeto de estruturas de concreto); ABNT NBR 7480 (aco destinado a armaduras de concreto); ABNT NBR 6122 (projeto e execucao de fundacoes); ABNT NBR 6120 (cargas para o calculo de estruturas); ABNT NBR 8681 (acoes e seguranca nas estruturas); ABNT NBR 9050 (acessibilidade a edificacoes); ABNT NBR 6492 (representacao de projetos de arquitetura).

## Exemplo ficticio (so aritmetica, nao aplicado)

FICTICIO, so para conferir a aritmetica; nao aplicado ao modelo, nao e tabela de norma nem recomendacao de bitola.

| Passo | Formula | Substituicao | Valor |
|---|---|---|---|
| area de uma barra declarada (escada) | A_barra = pi*d^2/4 | pi*10.0^2/4 | 78.5398 mm2 |
| area de aco declarada (escada) | As = n*A_barra | 10*78.540 | 785.3982 mm2 |
| comprimento total declarado (escada) | L_total = n*L | 10*4.50 | 45.0 m |
| massa declarada (escada) | m = As*L*densidade_declarada | 785.4e-6*4.50*7850 | 27.7442 kg |
| taxa geometrica declarada (escada) | rho = As/(b*d_util) | 785.4/(900*90) | 0.009696 - |
| area de uma barra declarada (rampa) | A_barra = pi*d^2/4 | pi*10.0^2/4 | 78.5398 mm2 |
| area de aco declarada (rampa) | As = n*A_barra | 12*78.540 | 942.4778 mm2 |
| comprimento total declarado (rampa) | L_total = n*L | 12*4.00 | 48.0 m |
| massa declarada (rampa) | m = As*L*densidade_declarada | 942.5e-6*4.00*7850 | 29.5938 kg |
| taxa geometrica declarada (rampa) | rho = As/(b*d_util) | 942.5/(1200*90) | 0.008727 - |
| area de uma barra declarada (fundacao) | A_barra = pi*d^2/4 | pi*10.0^2/4 | 78.5398 mm2 |
| area de aco declarada (fundacao) | As = n*A_barra | 8*78.540 | 628.3185 mm2 |
| comprimento total declarado (fundacao) | L_total = n*L | 8*1.60 | 12.8 m |
| massa declarada (fundacao) | m = As*L*densidade_declarada | 628.3e-6*1.60*7850 | 7.8917 kg |

Quadro de barras do exemplo ficticio:
- P1 escada: 10 x diam. 10.0 mm, L 4.50 m, As 785.4 mm2, massa 27.744 kg
- P2 rampa: 12 x diam. 10.0 mm, L 4.00 m, As 942.5 mm2, massa 29.594 kg
- P3 fundacao: 8 x diam. 10.0 mm, L 1.60 m, As 628.3 mm2, massa 7.892 kg

Ausencias declaradas (campo do RT):
- bitola, quantidade, comprimento e cobrimento reais de escada, rampa e fundacao (declaracao do RT com fonte)
- As requerido, coeficientes de ponderacao e combinacoes de acoes (RT, copia licenciada)
- ancoragem, emenda, gancho, dobra e raio de dobramento (RT)
- estribos, armadura de cisalhamento/puncao e distribuicao (RT)
- fissuracao, flecha diferida e conforto/vibracao (RT)
- classe de agressividade e cobrimento nominal real (RT)
- distribuicao real da reacao entre sapatas e sondagem (RT)
- edicao vigente e tabelas das normas citadas (copia licenciada do RT)
- preco e BDI com fonte e data (Saturno/RT)

Veredito: ausencia_declarada: veredito e do responsavel tecnico habilitado com ART/RRT; software e ferramenta.

Selo: anteprojeto; executivo so com responsavel tecnico habilitado + ART/RRT; Cleber e projetista; software e ferramenta, veredito e do profissional habilitado.
