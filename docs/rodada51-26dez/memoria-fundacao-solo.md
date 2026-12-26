# Memoria fundacao e solo com RT declarado (rodada 40)

casa unifamiliar ficticia, lote-base 10x20 m, fundacao/solo com RT declarado.

Demanda: rodada 37 (carga vertical) via rodadas 38-39, mesmo federado; demanda arredondada a 3 casas da memoria.

Declaracao do RT: nenhuma — ausencia declarada.

Normas citadas: ABNT NBR 6122 (projeto e execucao de fundacoes); ABNT NBR 6118 (projeto de estruturas de concreto); ABNT NBR 6120 (cargas para o calculo de estruturas); ABNT NBR 8681 (acoes e seguranca nas estruturas); ABNT NBR 6484 (sondagem de simples reconhecimento); ABNT NBR 6492 (representacao de projetos de arquitetura).

## Exemplo ficticio (so aritmetica, nao aplicado)

FICTICIO, so para conferir a aritmetica; nao aplicado ao modelo, nao e sondagem, tabela de norma nem recomendacao de dimensao/tensao admissivel.

| Passo | Formula | Substituicao | Valor |
|---|---|---|---|
| area de contato declarada | A = B*L | 1.20*1.20 | 1.44 m2 |
| pressao de contato | q = N/A | 93.322/1.44 | 64.8069 kPa |
| razao q/q_adm declarada (sem veredito) | r = q/q_adm_declarada | 64.807/150.0 | 0.432 - |
| volume de concreto declarado | V = A*h | 1.44*0.40 | 0.576 m3 |
| volume de escavacao declarado | V_esc = A*profundidade_declarada | 1.44*1.00 | 1.44 m3 |

Ausencias declaradas (campo do RT):
- tipo, dimensoes, profundidade e tensao admissivel reais da fundacao (declaracao do RT/geotecnia com fonte)
- sondagem real, perfil do solo e nivel d'agua (RT/geotecnia)
- capacidade de carga, recalque total/diferencial e coeficientes (RT, copia licenciada)
- puncao, cisalhamento e armadura da sapata (RT; quadro P3 da rodada 39 segue campo do RT)
- distribuicao real da reacao entre sapatas e vigas baldrame (RT)
- impermeabilizacao, lastro e protecao da fundacao (RT)
- edicao vigente e tabelas das normas citadas (copia licenciada do RT)
- preco e BDI com fonte e data (Saturno/RT)

Veredito: ausencia_declarada: veredito e do responsavel tecnico habilitado com ART/RRT; software e ferramenta.

Selo: anteprojeto; executivo so com responsavel tecnico habilitado + ART/RRT; Cleber e projetista; software e ferramenta, veredito e do profissional habilitado.
