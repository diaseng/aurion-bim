# Memoria combinacoes e vaos RT declarados (rodada 44)

casa unifamiliar ficticia, lote-base 10x20 m em Lavras, mesmo federado um GUID.

Demanda estrutural do modelo (quadro geral da rodada 43), coeficiente so declarado do RT:

- momento da viga: demanda 18.144 kN.m (EST-01, GUID b8a56c26-8ff4-529d-b218-bf9fd2fd9829); coeficiente: ausencia declarada
- momento da faixa de laje: demanda 5.04 kN.m/m (EST-01, GUID 032e9e24-70d0-5756-91a6-c70c13ef6816); coeficiente: ausencia declarada
- normal de calculo do pilar: demanda 24.08 kN (EST-01, GUID 6526c81e-2244-5096-a340-68ddbfcb7be6); coeficiente: ausencia declarada
- pressao de contato da sapata: demanda 36.87 kPa (EST-08, GUID 9ccab371-103a-5cc8-8472-bb22461d5884); coeficiente: ausencia declarada
- P1 escada, momento: demanda 10.915 kN.m (EST-10, GUID 99c1ee57-c08b-5d71-bc47-b6e6be585938); coeficiente: ausencia declarada
- P2 rampa, momento: demanda 10.547 kN.m (EST-10, GUID e45d8e8e-00ae-5582-93ff-707656e811ad); coeficiente: ausencia declarada
- P3 fundacao, reacao total: demanda 93.322 kN (EST-10, GUID 9ccab371-103a-5cc8-8472-bb22461d5884); coeficiente: ausencia declarada

Vaos declarados do RT: nenhum — ausencia declarada.

Indice R44: 22 folhas, todas anteprojeto; executivo bloqueado sem assinatura do RT + ART/RRT em cada folha.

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

Normas citadas: ABNT NBR 8681 (acoes e seguranca nas estruturas); ABNT NBR 6118 (projeto de estruturas de concreto); ABNT NBR 6122 (projeto e execucao de fundacoes); ABNT NBR 6492 (representacao de projetos de arquitetura).

## Exemplo ficticio (so aritmetica, nao aplicado)

ficticio: viga 1,25 x 18,144 = 22,680 kN.m; pilar 1,25 x 24,08 = 30,100 kN; vao 0,70 m com w 2,00 kN/m: momento 2,00 x 0,70^2 / 8 = 0,1225 kN.m, reacao 0,700 kN (aritmetica, sem veredito).

Ausencias declaradas (campo do RT):
- coeficientes de combinacao e de ponderacao reais, por acao (RT, copia licenciada)
- vaos adicionais reais, apoios, cargas e premissas de calculo (RT)
- limites de servico, flecha, fissuracao e vibracao (RT)
- combinacoes de servico e de fadiga, acoes de vento combinadas (RT)
- comercial/real das disciplinas HID/ELE e ancoragem/estribos reais (rodadas 39-43, RT)
- assinatura do RT e ART/RRT em cada folha (sem isso o pacote segue anteprojeto, nao executivo)
- edicao vigente e tabelas das normas citadas (copia licenciada do RT)
- preco, tarifa e BDI com fonte e data (Saturno/RT)

Veredito: ausencia_declarada: executivo so com RT habilitado + ART/RRT assinando cada folha.

Selo: anteprojeto; executivo so com responsavel tecnico habilitado + ART/RRT; Cleber e projetista; software e ferramenta, veredito e do profissional habilitado.
