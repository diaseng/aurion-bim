# Memoria de calculo — projeto-tipo (rodada 33)

casa unifamiliar ficticia, lote-base 10x20 m, ambiente 3,60x2,40 m, parede ancorada terreo->cobertura.

Premissas declaradas do caso ficticio (nao sao tabela de norma): g_kn_m2=3.0, q_kn_m2=2.0, gama_g=1.4, gama_q=1.4, peso_concreto_kn_m3=25.0, fck_mpa=25.0, fyk_mpa=500.0, gama_c=1.4, gama_s=1.15, alfa_bloco=0.85, lambda_bloco=0.8, e_mpa=25000.0, d_viga_m=0.36, d_laje_m=0.09.

Normas citadas: ABNT NBR 6118 (projeto de estruturas de concreto); ABNT NBR 6120 (acoes para o calculo de estruturas); ABNT NBR 8681 (acoes e seguranca nas estruturas); ABNT NBR 6122 (projeto e execucao de fundacoes); ABNT NBR 6123 (forcas devidas ao vento); ABNT NBR 15575 (desempenho de edificacoes habitacionais); ABNT NBR 6492 (representacao de projetos de arquitetura).

| Passo | Formula | Substituicao | Valor |
|---|---|---|---|
| carga caracteristica na laje | pk = g + q | 3.0 + 2.0 | 5.0 kN/m2 |
| carga de calculo na laje | pd = gama_g*g + gama_q*q | 1.4*3.0 + 1.4*2.0 | 7.0 kN/m2 |
| carga total caracteristica da laje | Pk = pk*A | 5.0*8.64 | 43.2 kN |
| carga total de calculo da laje | Pd = pd*A | 7*8.64 | 60.48 kN |
| momento da faixa de laje (1 m, menor vao) | Md = w*L^2/8 | 7*2.4^2/8 | 5.04 kN.m/m |
| aco requerido da laje (braco declarado 0,9d) | As = Md/(fyd*0,9*d) | 5.040/(434783*0,9*0.09) | 1.4311 cm2/m |
| carga linear caracteristica da viga | wk = pk*(menor/2) + b*h*peso_concreto | 5.0*1.2 + 2 | 8.0 kN/m |
| carga linear de calculo da viga | wd = pd*(menor/2) + gama_g*b*h*peso_concreto | 7*1.2 + 1.4*2 | 11.2 kN/m |
| reacao de apoio da viga biapoiada | R = wd*L/2 | 11.2*3.6/2 | 20.16 kN |
| momento maximo da viga | Md = wd*L^2/8 | 11.2*3.6^2/8 | 18.144 kN.m |
| linha neutra da viga (bloco simplificado declarado) | Md = alfa*fcd*b*lambda*x*(d-lambda*x/2) | fcd=17857 kN/m2, b=0.2, d=0.36 | 0.0213 m |
| relacao x/d da viga | x/d | 0.0213/0.36 | 0.059 - |
| aco longitudinal requerido da viga | As = Md/(fyd*(d-lambda*x/2)) | 18.144/(434783*(0.36-0.8*0.0213/2)) | 1.1872 cm2 |
| estribo requerido (trelica 45 graus, braco 0,9d) | Asw/s = Vd/(0,9*d*fyd) | 20.16/(0,9*0.36*434783) | 1.4311 cm2/m |
| flecha elastica da viga (secao bruta declarada) | delta = 5*wk*L^4/(384*E*I) | 5*8.0*3.6^4/(384*25000000*0.001067) | 0.6561 mm |
| normal de calculo do pilar | Nd = R_viga + gama_g*b*h*altura*peso_concreto | 20.16 + 1.4*2.80 | 24.08 kN |
| tensao media de calculo no pilar | sigma = Nd/Ac | 24.08/0.04 | 0.602 MPa |
| esbeltez do pilar (le = altura, declarado) | lambda = le/i, i = h/raiz(12) | 2.8/0.0577 | 48.4974 - |
| parcela de concreto alfa*fcd*Ac (sem aco, nao e veredito) | Nc = alfa*fcd*Ac | 0.85*17857*0.04 | 607.1429 kN |
| pressao de contato caracteristica da sapata | qk = (Nk_pilar + peso_sapata)/A_sapata | (17.20 + 6.40)/0.64 | 36.875 kPa |

Ausencias declaradas (campo do RT/geotecnia):
- carga de uso real e combinacoes de acoes (RT)
- vento, sismo e acoes horizontais (RT)
- parede, cobertura, escada e rampa neste caminho de carga (RT)
- armadura minima, bitola, espacamento e ancoragem (RT)
- cobrimento, fissuracao e limite de flecha (RT)
- excentricidade, 2a ordem e armadura do pilar (RT)
- sondagem, tensao admissivel do solo e recalque (RT/geotecnia)
- edicao vigente e tabelas das normas citadas (copia licenciada do RT)
- preco e BDI com fonte e data (Saturno/RT)

Veredito: ausencia_declarada: veredito e do responsavel tecnico habilitado com ART/RRT; software e ferramenta.

Selo: anteprojeto; executivo so com responsavel tecnico habilitado + ART/RRT; Cleber e projetista; software e ferramenta, veredito e do profissional habilitado.
