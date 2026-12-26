# Memoria contraventamento + cozinha sala inteira (rodada 36)

## Contraventamento — caminho de carga horizontal

casa unifamiliar ficticia, lote-base 10x20 m, caminho de carga horizontal do vento declarado.

Premissas declaradas do caso ficticio (nao sao tabela de norma): linhas_contraventamento=2, largura_painel_m=3.6, profundidade_diafragma_m=2.4, rigidez_linha_kn_m=5000.0, diagonais_ativas_por_linha=1.

Normas citadas: ABNT NBR 6123 (forcas devidas ao vento em edificacoes); ABNT NBR 8681 (acoes e seguranca nas estruturas); ABNT NBR 6118 (projeto de estruturas de concreto); ABNT NBR 8800 (estruturas de aco, conforme aplicavel); ABNT NBR 6492 (representacao de projetos de arquitetura).

| Passo | Formula | Substituicao | Valor |
|---|---|---|---|
| fluxo de cisalhamento no diafragma da cobertura | qd = F / profundidade_diafragma | 6.673/2.40 | 2.7804 kN/m |
| cortante por linha de contraventamento | Vl = F / n_linhas (rigidez igual declarada) | 6.673/2 | 3.3365 kN |
| comprimento da diagonal do painel | Ld = sqrt(largura^2 + altura^2) | sqrt(3.60^2+2.80^2) | 4.5607 m |
| angulo da diagonal com a horizontal | theta = atan(altura/largura) | atan(2.80/3.60) | 37.875 graus |
| axial de tracao na diagonal ativa | N = Vl / (cos(theta)*diagonais_ativas) | 3.337/(0.789*1) | 4.2269 kN |
| componente vertical da diagonal no montante | Nv = N*sin(theta) | 4.227*0.614 | 2.5951 kN |
| binario de tombamento na fundacao (tracao/compressao) | T = C = M / largura_painel | 9.343/3.60 | 2.5953 kN |
| deslocamento estimado no topo (rigidez declarada) | delta = Vl / rigidez_linha * 1000 | 3.337/5000*1000 | 0.6673 mm |
| conferencia: soma dos cortantes das linhas | n*Vl = F | 2*3.337 | 6.673 kN |

Ausencias declaradas (campo do RT/fabricante):
- material, secao e resistencia da diagonal e dos montantes (RT)
- ligacoes, chapas, parafusos/solda e ancoragem na fundacao (RT)
- combinacoes de acoes e coeficientes de ponderacao (RT)
- rigidez real do diafragma, coletores e cordas (RT)
- estabilidade global, efeitos de segunda ordem e torcao (RT)
- deslocamento horizontal admissivel (RT, copia licenciada)
- edicao vigente e tabelas das normas citadas (copia licenciada do RT)
- preco e BDI com fonte e data (Saturno/RT)

Veredito: ausencia_declarada: veredito e do responsavel tecnico habilitado com ART/RRT; software e ferramenta.

## Cozinha sala inteira

cozinha inteira do projeto-tipo ficticio, parede ancorada de 3,60 m.

Premissas declaradas do caso ficticio (nao sao tabela de norma): parede_mm=3600.0, balcao_largura_mm=800.0, gaveteiro_largura_mm=500.0, inferior_altura_mm=700.0, inferior_profundidade_mm=550.0, superior_largura_mm=800.0, superior_altura_mm=700.0, superior_profundidade_mm=350.0, superior_base_mm=1500.0, nicho_largura_mm=500.0, nicho_destaque_altura_mm=30.0, nicho_destaque_profundidade_mm=18.0, nicho_prateleiras=2, nicho_individual_confirmado=True, rodape_alvenaria_altura_mm=150.0, rodape_alvenaria_espessura_mm=100.0, rodape_alvenaria_recuo_mm=50.0, alerta_vao_mm=300.0, espessura_mm=18.0.

Normas citadas: ABNT NBR 14033 (moveis para cozinha); ABNT NBR 15316 (MDF) e NBR 14810 (MDP), conforme aplicavel; ABNT NBR 5410 (instalacoes eletricas de baixa tensao, aparelho); ABNT NBR 6492 (representacao de projetos de arquitetura).

| Passo | Formula | Substituicao | Valor |
|---|---|---|---|
| soma inferiores + torre na parede | 2*balcao + gaveteiro + torre | 2*800 + 500 + 800 | 2900.0 mm |
| vao ate a parede (cota viva, inferiores) | vao = parede - soma | 3600 - 2900 | 700.0 mm |
| vao ate a parede (superiores + nicho) | vao = parede - (2*superior + nicho) | 3600 - 2100 | 1500.0 mm |
| altura do nicho (destaque sobre vizinhos) | superior_altura + destaque | 700 + 30 | 730.0 mm |
| profundidade do nicho (destaque a frente) | superior_profundidade + destaque | 350 + 18 | 368.0 mm |
| volume do rodape de alvenaria | comprimento*altura*espessura | 2.90*0.15*0.10 | 0.0435 m3 |
| total de pecas da sala (3 grupos) | inferiores + superiores/nicho + torre | 24 + 21 + 14 | 59 pecas |

Ausencias declaradas (campo do RT/fabricante):
- medida de campo, parede fora de esquadro e clash janela/tomada (RT)
- impermeabilizacao e execucao do rodape de alvenaria (RT/obra)
- ferragem com marca, modelo e carga (fabricante/marceneiro)
- circuito do forno/micro/coifa e ventilacao dimensionada (RT)
- textura de fabricante sem licenca; cor e declarada, nao amostrada
- edicao vigente e tabelas das normas citadas (copia licenciada do RT)
- preco, chapa e BDI com fonte e data (Saturno/RT)

Veredito: ausencia_declarada: veredito e do responsavel tecnico/marceneiro; software e ferramenta.

Selo: anteprojeto; executivo so com responsavel tecnico habilitado + ART/RRT; Cleber e projetista; software e ferramenta, veredito e do profissional habilitado.
