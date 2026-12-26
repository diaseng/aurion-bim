# Memoria de sistemas — hidraulico e eletrico (rodada 34)

casa unifamiliar ficticia, lote-base 10x20 m, ambiente 3,60x2,40 m, parede ancorada terreo->cobertura.

Premissas declaradas do caso ficticio (nao sao tabela de norma): vazao_pia_l_s=0.25, velocidade_alvo_m_s=1.0, hazen_williams_c=140.0, comprimento_ramal_m=5.1, cota_ponto_agua_m=1.1, fator_retorno_esgoto=0.8, manning_n=0.013, declividade_esgoto=0.02, consumo_l_pessoa_dia=150.0, moradores=4.0, autonomia_dias=2.0, carga_tomada_w=2000.0, tensao_v=127.0, fator_potencia=0.95, comprimento_planta_circuito_m=2.25, resistividade_ohm_mm2_m=0.0175, queda_alvo_frac=0.03, densidade_corrente_a_mm2=6.0, teto_secao_circuito_mm2=25.0, uso_h_dia=2.0, dias_mes=30.0.

Normas citadas: ABNT NBR 5626 (sistemas prediais de agua fria e agua quente); ABNT NBR 8160 (sistemas prediais de esgoto sanitario); ABNT NBR 5410 (instalacoes eletricas de baixa tensao); ABNT NBR 6492 (representacao de projetos de arquitetura).

| Passo | Formula | Substituicao | Valor |
|---|---|---|---|
| vazao de projeto da pia | Q = vazao declarada | 0.25 L/s | 0.0003 m3/s |
| area requerida do ramal (velocidade alvo) | A = Q/v | 0.00025/1.0 | 0.0003 m2 |
| diametro interno requerido continuo | D = raiz(4*A/pi) | raiz(4*0.00025/pi) | 0.0178 m |
| perda de carga do ramal (Hazen-Williams declarado) | hf = 10,67*L*Q^1,852/(C^1,852*D^4,87) | 10,67*5.1*0.00025^1,852/(140.0^1,852*0.01784^4,87) | 0.4033 mca |
| carga por gravidade (cobertura - ponto) | H = cota_cobertura - cota_ponto | 2.8 - 1.1 | 1.7 mca |
| pressao residual no ponto | p_res = H - hf | 1.6999999999999997 - 0.4033 | 1.2967 mca |
| vazao de retorno do esgoto | Qe = retorno*Q | 0.8*0.00025 | 0.0002 m3/s |
| diametro requerido do esgoto (Manning, secao plena) | D = [Qe*n/((pi/4)*(1/4)^(2/3)*raiz(S))]^(3/8) | n=0.013, S=0.02 | 0.0259 m |
| volume requerido do reservatorio | V = moradores*consumo*autonomia | 4.0*150.0*2.0 | 1200.0 L |
| corrente de projeto da tomada | I = P/(V*fp) | 2000.0/(127.0*0.95) | 16.5769 A |
| comprimento do circuito (planta + parede ancorada) | L = L_planta + altura_parede | 2.25 + 2.8 | 5.05 m |
| secao requerida pela queda alvo | S = 2*rho*L*I/(queda_alvo*V) | 2*0.0175*5.05*16.577/(0.03*127.0) | 0.769 mm2 |
| secao requerida pela densidade declarada | S = I/J | 16.577/6.0 | 2.7628 mm2 |
| secao requerida continua (maior criterio declarado) | S_req = max(S_queda, S_densidade) | max(0.769, 2.763) | 2.7628 mm2 |
| queda de tensao com a secao requerida | dV = 2*rho*L*I/S_req | 2*0.0175*5.05*16.577/2.763 | 1.0605 V |
| energia mensal do uso declarado | E = P*uso*dias/1000 | 2000.0*2.0*30.0/1000 | 120.0 kWh/mes |

Ausencias declaradas (campo do RT/fabricante):
- vazao real, simultaneidade e pressao da rede (RT/concessionaria)
- diametro comercial, material e fabricante do ramal (RT/fabricante)
- agua quente, ventilacao do esgoto e caixa de inspecao (RT)
- volume comercial e estrutura do reservatorio (RT/fabricante)
- carga real, demanda e fator de potencia medidos (RT)
- secao comercial, protecao/disjuntor e quadro (RT/fabricante)
- aterramento, SPDA e equipotencializacao (RT)
- edicao vigente e tabelas das normas citadas (copia licenciada do RT)
- preco, tarifa e BDI com fonte e data (Saturno/RT)

Veredito: ausencia_declarada: veredito e do responsavel tecnico habilitado com ART/RRT; software e ferramenta.

Selo: anteprojeto; executivo so com responsavel tecnico habilitado + ART/RRT; Cleber e projetista; software e ferramenta, veredito e do profissional habilitado.
