# Memoria calculo completo RT consolidado (rodada 45)

casa unifamiliar ficticia, lote-base 10x20 m em Lavras, mesmo federado um GUID.

Demanda do modelo por disciplina (quadro geral da rodada 43), comercial/coeficientes/limites so declarados do RT:

- Estrutural: 7 linhas de demanda; campos do RT 0/14 declarados (14 ausencia declarada); folhas EST-01, EST-08, EST-10
- Hidraulica: 4 linhas de demanda; campos do RT 0/4 declarados (4 ausencia declarada); folhas HID-03
- Eletrica: 3 linhas de demanda; campos do RT 0/3 declarados (3 ausencia declarada); folhas ELE-03
- Arquitetura: 2 linhas de demanda; campos do RT 0/0 declarados (0 ausencia declarada); folhas ARQ-01

Limites de servico por item:

- momento da viga: demanda 18.144 kN.m (EST-01, GUID b8a56c26-8ff4-529d-b218-bf9fd2fd9829); limite: ausencia declarada
- momento da faixa de laje: demanda 5.04 kN.m/m (EST-01, GUID 032e9e24-70d0-5756-91a6-c70c13ef6816); limite: ausencia declarada
- normal de calculo do pilar: demanda 24.08 kN (EST-01, GUID 6526c81e-2244-5096-a340-68ddbfcb7be6); limite: ausencia declarada
- pressao de contato da sapata: demanda 36.87 kPa (EST-08, GUID 9ccab371-103a-5cc8-8472-bb22461d5884); limite: ausencia declarada
- P1 escada, momento: demanda 10.915 kN.m (EST-10, GUID 99c1ee57-c08b-5d71-bc47-b6e6be585938); limite: ausencia declarada
- P2 rampa, momento: demanda 10.547 kN.m (EST-10, GUID e45d8e8e-00ae-5582-93ff-707656e811ad); limite: ausencia declarada
- P3 fundacao, reacao total: demanda 93.322 kN (EST-10, GUID 9ccab371-103a-5cc8-8472-bb22461d5884); limite: ausencia declarada
- pressao residual no ponto: demanda 1.297 mca (HID-03, GUID 9c4fec4b-f6d8-5c35-953d-3bb0baff007f); limite: ausencia declarada
- queda de tensao na secao requerida: demanda 1.06 V (ELE-03, GUID 38161c04-dafb-5cb4-9881-550310665cd9); limite: ausencia declarada

Completude: 0/21 campos do RT declarados (contagem, nao conformidade).

Indice R45: 27 folhas, todas anteprojeto; executivo bloqueado sem assinatura do RT + ART/RRT em cada folha.

| Folha | Disciplina | Pendencia RT | SHA-256 |
|---|---|---|---|
| EST-01 | Estrutural | limites e solo do RT | 02139f4ae7be0f10… |
| EST-02 | Estrutural | limites e solo do RT | 5173061bc077ad85… |
| HID-01 | Hidraulica | diametro real e pressao do RT | 97e92cda14611898… |
| HID-02 | Hidraulica | diametro real e pressao do RT | e29e2f2884f020d6… |
| ELE-01 | Eletrica | circuito, quadro e protecao do RT | 2e40c555f6b1cdc6… |
| ELE-02 | Eletrica | circuito, quadro e protecao do RT | afe2731142f68b96… |
| EST-03 | Estrutural | velocidade do local do RT | 9e4bd2863b405d12… |
| MAR-01 | Marcenaria | aparelho e manual reais | c5559bb6bf25e243… |
| EST-04 | Estrutural | ligacoes e flambagem do RT | b6a4c57e702c5a00… |
| MAR-02 | Marcenaria | vao de 700 mm e medida de campo | 8c685774e0891524… |
| EST-05 | Estrutural | combinacoes e deslocamento admissivel do RT | 6e45b29264ca3eac… |
| EST-06 | Estrutural | secao, material e resistencia declarados do RT | a2177f18f9a40c59… |
| EST-07 | Estrutural | bitola, quantidade e cobrimento declarados do RT | b9b785b0c3a2f599… |
| EST-08 | Estrutural | tipo, dimensoes e sondagem do RT/geotecnia | 903742887d37cf7a… |
| ARQ-01 | Arquitetura | aberturas, revestimento e soleira do projeto/RT | 0fafcdca53e6c03b… |
| EST-09 | Estrutural | dobra, raio, gancho e ancoragem declarados do RT | 15cb7194448adb28… |
| EST-10 | Estrutural | ancoragem, emenda e estribos declarados do RT | 0fb168f688523a38… |
| CAL-01 | Calculo | declaracao comercial/real de cada disciplina do RT | 363ed4a2fd29ae74… |
| HID-03 | Hidraulica | diametros e volume comerciais declarados do RT | 3633258fed1c0dec… |
| ELE-03 | Eletrica | secao comercial e protecao declaradas do RT | 26437a474739699c… |
| EST-11 | Estrutural | coeficientes e vaos declarados do RT com fonte | 5cc75756e366cd74… |
| CAL-02 | Calculo | combinacao declarada por disciplina do RT | e45218110afb331c… |
| EST-12 | Estrutural | limites de servico declarados do RT com fonte | 2fd361c145218d10… |
| HID-04 | Hidraulica | limite de pressao e comercial declarados do RT | 27f5f087b9ba9bfd… |
| ELE-04 | Eletrica | limite de queda e comercial declarados do RT | 486cce158fe530c0… |
| ARQ-02 | Arquitetura | aberturas e revestimento declarados do projeto/RT | 0510a2e458371e87… |
| CAL-03 | Calculo | declaracao completa de cada disciplina do RT | 8e63f1fec9072893… |

Normas citadas: ABNT NBR 8681 (acoes e seguranca nas estruturas); ABNT NBR 6118 (projeto de estruturas de concreto); ABNT NBR 6122 (projeto e execucao de fundacoes); ABNT NBR 5626 (sistemas prediais de agua fria e agua quente); ABNT NBR 8160 (sistemas prediais de esgoto sanitario); ABNT NBR 5410 (instalacoes eletricas de baixa tensao); ABNT NBR 6492 (representacao de projetos de arquitetura).

## Exemplo ficticio (so aritmetica, nao aplicado)

ficticio: limite da viga 25,000 - demanda 18,144 = 6,856 kN.m; limite do pilar 30,000 - 24,080 = 5,920 kN; limite de queda 6,000 - 1,060 = 4,940 V (margem aritmetica, sem veredito).

Ausencias declaradas (campo do RT):
- limites de servico reais por item, com criterio e edicao da norma (RT, copia licenciada)
- coeficientes de combinacao, vaos e premissas reais (rodada 44, RT)
- comercial/real das disciplinas HID/ELE, ancoragem, emenda e estribos reais (rodadas 39-43, RT)
- aberturas, revestimento e soleira reais da arquitetura (projeto/RT)
- assinatura do RT e ART/RRT em cada folha (sem isso o pacote segue anteprojeto, nao executivo)
- edicao vigente e tabelas das normas citadas (copia licenciada do RT)
- preco, tarifa e BDI com fonte e data (Saturno/RT)

Veredito: ausencia_declarada: executivo so com RT habilitado + ART/RRT assinando cada folha.

Selo: anteprojeto; executivo so com responsavel tecnico habilitado + ART/RRT; Cleber e projetista; software e ferramenta, veredito e do profissional habilitado.
