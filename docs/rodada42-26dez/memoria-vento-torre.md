# Memoria vento + torre quente (rodada 35)

## Vento — acoes horizontais

casa unifamiliar ficticia, lote-base 10x20 m, ambiente 3,60x2,40 m, parede ancorada terreo->cobertura.

Premissas declaradas do caso ficticio (nao sao tabela de norma): velocidade_caracteristica_m_s=30.0, coeficiente_pressao_dinamica=0.613, coeficiente_arrasto_fachada=1.2, coeficiente_succao_cobertura=-0.8, peso_cobertura_kn_m2=0.5.

Normas citadas: ABNT NBR 6123 (forcas devidas ao vento em edificacoes); ABNT NBR 8681 (acoes e seguranca nas estruturas); ABNT NBR 6118 (projeto de estruturas de concreto); ABNT NBR 6492 (representacao de projetos de arquitetura).

| Passo | Formula | Substituicao | Valor |
|---|---|---|---|
| pressao dinamica declarada | q = 0,613*Vk^2 | 0.613*30.0^2 | 551.7 N/m2 |
| area da fachada (parede ancorada) | A = comprimento*altura | 3.6*2.8 | 10.08 m2 |
| forca de vento na fachada | F = q*Ca*A/1000 | 551.7*1.2*10.08/1000 | 6.6734 kN |
| momento de tombamento na base (resultante a h/2) | M = F*h/2 | 6.673*2.8/2 | 9.3427 kN.m |
| excentricidade contra a normal do pilar (rodada 33) | e = M/Nd | 9.343/24.08 | 0.388 m |
| area da cobertura (ambiente do caso) | A_cob = 3,60*2,40 | 3,60*2,40 | 8.64 m2 |
| forca de succao na cobertura | Fs = q*|Cs|*A_cob/1000 | 551.7*0.8*8.64/1000 | 3.8134 kN |
| peso declarado da cobertura | W = peso*A_cob | 0.5*8.64 | 4.32 kN |
| levantamento liquido (succao - peso) | Fl = Fs - W | 3.813 - 4.320 | -0.5066 kN |

Ausencias declaradas (campo do RT/fabricante):
- velocidade basica do local e fatores topografico/rugosidade/estatistico (RT, copia licenciada)
- coeficientes de pressao e de forma reais da geometria (RT)
- combinacoes de acoes e coeficientes de ponderacao (RT)
- contraventamento, diafragma e caminho de carga horizontal (RT)
- ancoragem da cobertura e ligacoes (RT/fabricante)
- estabilidade global e deslocamento horizontal admissivel (RT)
- edicao vigente e tabelas das normas citadas (copia licenciada do RT)
- preco e BDI com fonte e data (Saturno/RT)

Veredito: ausencia_declarada: veredito e do responsavel tecnico habilitado com ART/RRT; software e ferramenta.

## Torre quente parametrica

torre quente na cozinha do projeto-tipo ficticio, parede ancorada terreo->cobertura.

Premissas declaradas do caso ficticio (nao sao tabela de norma): largura_mm=800.0, altura_mm=2100.0, profundidade_mm=600.0, rodape_mm=150.0, modulo_inferior_mm=650.0, modulo_superior_mm=450.0, espessura_mm=18.0, aparelho_largura_mm=595.0, aparelho_altura_mm=595.0, aparelho_profundidade_mm=550.0, folga_lateral_mm=20.0, folga_superior_mm=30.0, folga_traseira_mm=40.0, folga_fonte=manual ficticio do caso; conferir o manual real do fabricante com o RT/marceneiro, faixa_tamponamento_mm=70.0, ajuste_tamponamento_mm=0.0, fundo=15mm, acabamento_externo=Pau Ferro Natural (cor declarada de referencia, sem textura de fabricante), acabamento_interno=Branco TX (cor declarada de referencia), acabamento_individual=None, acabamento_individual_confirmado=False.

Normas citadas: ABNT NBR 14033 (moveis para cozinha); ABNT NBR 15316 (MDF) e NBR 14810 (MDP), conforme aplicavel; ABNT NBR 5410 (instalacoes eletricas de baixa tensao, aparelho); ABNT NBR 6492 (representacao de projetos de arquitetura).

| Passo | Formula | Substituicao | Valor |
|---|---|---|---|
| mascara do meio calculada | M = altura - rodape - inferior - superior | 2100 - 150 - 650 - 450 | 850.0 mm |
| largura interna da caixaria | Li = largura - 2*espessura | 800 - 2*18 | 764.0 mm |
| vao necessario em largura (aparelho + folgas) | Vl = aparelho + 2*folga_lateral | 595 + 2*20 | 635.0 mm |
| vao necessario em altura (aparelho + folga) | Va = aparelho + folga_superior | 595 + 30 | 625.0 mm |
| vao necessario em profundidade | Vp = aparelho + folga_traseira | 550 + 40 | 590.0 mm |

Ausencias declaradas (campo do RT/fabricante):
- aparelho real, manual do fabricante e folga de ventilacao real (RT/fabricante)
- ventilacao dimensionada do nicho e exaustao/coifa (RT)
- circuito eletrico, carga e protecao do forno/micro (RT/Jupiter)
- medida de campo, parede fora de esquadro e vao ate a parede (RT)
- ferragem com marca, modelo e carga (fabricante/marceneiro)
- textura de fabricante sem licenca; cor e declarada, nao amostrada
- rodape de alvenaria executado e impermeabilizacao (RT/obra)
- edicao vigente e tabelas das normas citadas (copia licenciada do RT)
- preco, chapa e BDI com fonte e data (Saturno/RT)

Veredito: ausencia_declarada: veredito e do responsavel tecnico/marceneiro; software e ferramenta.

Selo: anteprojeto; executivo so com responsavel tecnico habilitado + ART/RRT; Cleber e projetista; software e ferramenta, veredito e do profissional habilitado.
