# Memoria caminho de carga vertical (rodada 37)

## Cobertura, escada e rampa

casa unifamiliar ficticia, lote-base 10x20 m, caminho de carga vertical declarado.

Premissas declaradas do caso ficticio (nao sao tabela de norma): g_cobertura_kn_m2=0.8, q_cobertura_kn_m2=0.5, espacamento_caibro_m=0.5, g_escada_kn_m2=3.0, q_escada_kn_m2=2.5, g_rampa_kn_m2=2.0, q_rampa_kn_m2=3.0.

Normas citadas: ABNT NBR 6120 (cargas para o calculo de estruturas); ABNT NBR 8681 (acoes e seguranca nas estruturas); ABNT NBR 6118 (projeto de estruturas de concreto); ABNT NBR 7190 (estruturas de madeira, conforme aplicavel); ABNT NBR 8800 (estruturas de aco, conforme aplicavel); ABNT NBR 9050 (acessibilidade a edificacoes); ABNT NBR 9077 (saidas de emergencia, conforme aplicavel); ABNT NBR 6492 (representacao de projetos de arquitetura).

| Passo | Formula | Substituicao | Valor |
|---|---|---|---|
| carga vertical total da cobertura | (g+q)*area_projecao | (0.80+0.50)*15.64 | 20.332 kN |
| reacao por linha de apoio da cobertura (2 beirais) | R = carga_cobertura/2 | 20.332/2 | 10.166 kN |
| carga linear no apoio da cobertura | w = R/comprimento_apoio | 10.166/4.60 | 2.21 kN/m |
| carga por caibro de uma agua (contagem declarada) | carga_agua/n_caibros | 10.166/11 | 0.9242 kN |
| momento do caibro biapoiado (vao horizontal da agua) | M = w*L^2/8, w=carga_caibro/corrida | 0.544*1.70^2/8 | 0.1964 kN.m |
| carga vertical total do lance da escada | (g+q)*area_projecao | (3.00+2.50)*3.78 | 20.79 kN |
| carga linear do lance da escada | w = carga/projecao_horizontal | 20.790/4.20 | 4.95 kN/m |
| reacao de cada apoio da escada | R = w*L/2 | 4.950*4.20/2 | 10.395 kN |
| momento maximo do lance da escada | M = w*L^2/8 | 4.950*4.20^2/8 | 10.9147 kN.m |
| carga media por degrau | carga_escada/degraus | 20.790/15 | 1.386 kN |
| carga vertical total da rampa (lances+patamar) | (g+q)*(area_lances+area_patamar) | 5.00*(9.00+1.44) | 52.2 kN |
| carga linear de cada lance da rampa | w = (g+q)*largura | 5.00*1.20 | 6.0 kN/m |
| reacao de cada apoio do lance da rampa | R = w*L/2 | 6.000*3.75/2 | 11.25 kN |
| momento maximo do lance da rampa | M = w*L^2/8 | 6.000*3.75^2/8 | 10.5469 kN.m |
| momento do patamar biapoiado declarado | M = w*L^2/8, w=(g+q)*largura | 6.000*1.20^2/8 | 1.08 kN.m |
| reacao total nomeada na fundacao (cobertura+escada+rampa) | carga_cobertura+carga_escada+carga_rampa | 20.332+20.790+52.200 | 93.322 kN |
| conferencia: soma das reacoes de apoio | 2R_cob+2R_esc+lances*2R_rampa+carga_patamar | 2*10.166+2*10.395+2*2*11.250+7.200 | 93.322 kN |

Ausencias declaradas (campo do RT/fabricante):
- resistencia, secao e armadura de caibro/terca, lance da escada e laje da rampa (RT)
- material e classe de resistencia (RT/fabricante com fonte)
- ligacoes, apoios reais e ancoragem (RT)
- combinacoes de acoes e coeficientes de ponderacao (RT)
- flecha, vibracao e conforto (RT, copia licenciada)
- puncao, cisalhamento e torcao (RT)
- carga horizontal de corrimao/guarda-corpo (RT)
- succao/levantamento de vento na cobertura (RT)
- peso proprio de parede, laje e fundacao fora desta soma (RT)
- solo, tensao admissivel e dimensao da sapata (RT/geotecnia)
- edicao vigente e tabelas das normas citadas (copia licenciada do RT)
- preco e BDI com fonte e data (Saturno/RT)

Veredito: ausencia_declarada: veredito e do responsavel tecnico habilitado com ART/RRT; software e ferramenta.

Selo: anteprojeto; executivo so com responsavel tecnico habilitado + ART/RRT; Cleber e projetista; software e ferramenta, veredito e do profissional habilitado.
