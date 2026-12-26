# Memoria resistencia e secoes com RT declarado (rodada 38)

casa unifamiliar ficticia, lote-base 10x20 m, verificacao de secoes com RT declarado.

Demandas: rodada 37 (carga vertical) e rodada 36 (axial da diagonal), mesmo federado; demanda arredondada a 3 casas da memoria.

Elementos declarados pelo RT: nenhum. Ausencia declarada: caibro, escada, rampa, diagonal, fundacao.

Normas citadas: ABNT NBR 6118 (projeto de estruturas de concreto); ABNT NBR 7190 (estruturas de madeira, conforme aplicavel); ABNT NBR 8800 (estruturas de aco, conforme aplicavel); ABNT NBR 6122 (projeto e execucao de fundacoes); ABNT NBR 6120 (cargas para o calculo de estruturas); ABNT NBR 8681 (acoes e seguranca nas estruturas); ABNT NBR 9050 (acessibilidade a edificacoes); ABNT NBR 6492 (representacao de projetos de arquitetura).

## Exemplo ficticio (so aritmetica, nao aplicado)

FICTICIO, so para conferir a aritmetica; nao aplicado ao modelo, nao e tabela de norma nem recomendacao de secao.

| Passo | Formula | Substituicao | Valor |
|---|---|---|---|
| area da secao declarada (caibro) | A = b*h | 0.05*0.10 | 0.005 m2 |
| inercia da secao declarada (caibro) | I = b*h^3/12 | 0.05*0.10^3/12 | 4.17e-06 m4 |
| modulo resistente declarado (caibro) | W = b*h^2/6 | 0.05*0.10^2/6 | 8.333e-05 m3 |
| tensao de flexao (caibro) | sigma = M/W | 0.196/0.000083/1000 | 2.352 MPa |
| utilizacao (caibro) | sigma/sigma_adm_declarado | 2.352/10.00 | 0.2352 - |
| W requerido (caibro) | W_req = M/sigma_adm_declarado | 0.196/10000 | 1.96e-05 m3 |
| flecha elastica biapoiada (caibro) | delta = 5*w*L^4/(384*E*I) | 5*0.543*1.70^4/(384*10000000*0.000004)*1000 | 1.4186 mm |
| area da secao declarada (escada) | A = b*h | 0.90*0.12 | 0.108 m2 |
| inercia da secao declarada (escada) | I = b*h^3/12 | 0.90*0.12^3/12 | 0.0001296 m4 |
| modulo resistente declarado (escada) | W = b*h^2/6 | 0.90*0.12^2/6 | 0.00216 m3 |
| tensao de flexao (escada) | sigma = M/W | 10.915/0.002160/1000 | 5.0532 MPa |
| utilizacao (escada) | sigma/sigma_adm_declarado | 5.053/12.00 | 0.4211 - |
| W requerido (escada) | W_req = M/sigma_adm_declarado | 10.915/12000 | 0.00090958 m3 |
| flecha elastica biapoiada (escada) | delta = 5*w*L^4/(384*E*I) | 5*4.950*4.20^4/(384*25000000*0.000130)*1000 | 6.1901 mm |
| area da secao declarada (rampa) | A = b*h | 1.20*0.12 | 0.144 m2 |
| inercia da secao declarada (rampa) | I = b*h^3/12 | 1.20*0.12^3/12 | 0.0001728 m4 |
| modulo resistente declarado (rampa) | W = b*h^2/6 | 1.20*0.12^2/6 | 0.00288 m3 |
| tensao de flexao (rampa) | sigma = M/W | 10.547/0.002880/1000 | 3.6622 MPa |
| utilizacao (rampa) | sigma/sigma_adm_declarado | 3.662/12.00 | 0.3052 - |
| W requerido (rampa) | W_req = M/sigma_adm_declarado | 10.547/12000 | 0.00087892 m3 |
| flecha elastica biapoiada (rampa) | delta = 5*w*L^4/(384*E*I) | 5*6.000*3.75^4/(384*25000000*0.000173)*1000 | 3.5763 mm |
| area da secao declarada (diagonal) | A = b*h | 0.05*0.10 | 0.005 m2 |
| tensao axial media (diagonal) | sigma = N/A | 4.227/0.0050/1000 | 0.8454 MPa |
| utilizacao (diagonal) | sigma/sigma_adm_declarado | 0.845/10.00 | 0.0845 - |
| pressao media na area declarada (fundacao) | p = N/A_apoio_total | 93.322/2.56 | 36.4539 kPa |
| utilizacao (fundacao) | p/sigma_adm_solo_declarado | 36.454/100.00 | 0.3645 - |

Ausencias declaradas (campo do RT/geotecnia):
- secao, material e resistencia admissivel reais de caibro, escada, rampa e diagonal (declaracao do RT com fonte)
- armadura, bitola, espacamento, cobrimento e ancoragem (RT)
- cisalhamento, puncao e torcao (RT)
- flambagem/esbeltez da diagonal e ligacoes/apoios reais (RT)
- combinacoes de acoes e coeficientes de ponderacao (RT)
- fissuracao e conforto/vibracao (RT, copia licenciada)
- distribuicao real da reacao entre sapatas, sondagem, tensao admissivel real do solo e recalque (RT/geotecnia)
- edicao vigente e tabelas das normas citadas (copia licenciada do RT)
- preco e BDI com fonte e data (Saturno/RT)

Veredito: ausencia_declarada: veredito e do responsavel tecnico habilitado com ART/RRT; software e ferramenta.

Selo: anteprojeto; executivo so com responsavel tecnico habilitado + ART/RRT; Cleber e projetista; software e ferramenta, veredito e do profissional habilitado.
