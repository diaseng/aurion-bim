# Memoria calculo completo RT disciplinas (rodada 43)

casa unifamiliar ficticia, lote-base 10x20 m em Lavras, mesmo federado um GUID.

Quadro geral: 16 linhas de demanda do modelo em Arquitetura, Eletrica, Estrutural, Hidraulica, cada linha com GUID e folha de destino.

- Estrutural: momento da viga = 18.144 kN.m (EST-01, GUID b8a56c26-8ff4-529d-b218-bf9fd2fd9829)
- Estrutural: momento da faixa de laje = 5.04 kN.m/m (EST-01, GUID 032e9e24-70d0-5756-91a6-c70c13ef6816)
- Estrutural: normal de calculo do pilar = 24.08 kN (EST-01, GUID 6526c81e-2244-5096-a340-68ddbfcb7be6)
- Estrutural: pressao de contato da sapata = 36.87 kPa (EST-08, GUID 9ccab371-103a-5cc8-8472-bb22461d5884)
- Estrutural: P1 escada, momento = 10.915 kN.m (EST-10, GUID 99c1ee57-c08b-5d71-bc47-b6e6be585938)
- Estrutural: P2 rampa, momento = 10.547 kN.m (EST-10, GUID e45d8e8e-00ae-5582-93ff-707656e811ad)
- Estrutural: P3 fundacao, reacao total = 93.322 kN (EST-10, GUID 9ccab371-103a-5cc8-8472-bb22461d5884)
- Hidraulica: diametro requerido do ramal = 17.84 mm (HID-03, GUID 9c4fec4b-f6d8-5c35-953d-3bb0baff007f)
- Hidraulica: pressao residual no ponto = 1.297 mca (HID-03, GUID 9c4fec4b-f6d8-5c35-953d-3bb0baff007f)
- Hidraulica: diametro requerido do esgoto = 25.94 mm (HID-03, GUID 9c4fec4b-f6d8-5c35-953d-3bb0baff007f)
- Hidraulica: volume requerido do reservatorio = 1200.0 L (HID-03, GUID 9c4fec4b-f6d8-5c35-953d-3bb0baff007f)
- Eletrica: corrente de projeto da tomada = 16.577 A (ELE-03, GUID 38161c04-dafb-5cb4-9881-550310665cd9)
- Eletrica: secao requerida do circuito = 2.763 mm2 (ELE-03, GUID 38161c04-dafb-5cb4-9881-550310665cd9)
- Eletrica: queda de tensao na secao requerida = 1.06 V (ELE-03, GUID 38161c04-dafb-5cb4-9881-550310665cd9)
- Arquitetura: fachada frontal, area = 10.08 m2 (ARQ-01, GUID 3bf6ea24-a63f-5683-86f2-08c48c174cf8)
- Arquitetura: fachadas, area total = 16.8 m2 (ARQ-01, GUID 3bf6ea24-a63f-5683-86f2-08c48c174cf8)

Declaracao comercial/real do RT: nenhuma — ausencia declarada.

Indice R43: 20 folhas, todas anteprojeto; executivo bloqueado sem assinatura do RT + ART/RRT em cada folha.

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

Normas citadas: ABNT NBR 6118 (projeto de estruturas de concreto); ABNT NBR 6122 (projeto e execucao de fundacoes); ABNT NBR 5626 (sistemas prediais de agua fria e agua quente); ABNT NBR 8160 (sistemas prediais de esgoto sanitario); ABNT NBR 5410 (instalacoes eletricas de baixa tensao); ABNT NBR 6492 (representacao de projetos de arquitetura).

## Exemplo ficticio (so aritmetica, nao aplicado)

ficticio: ramal 25,00 - 17,84 = 7,16 mm; reservatorio 1500 - 1200 = 300 L; secao 4,00 - 2,763 = 1,237 mm2 (diferenca aritmetica, sem veredito).

Ausencias declaradas (campo do RT):
- diametro comercial, material e fabricante do ramal e do esgoto (RT/fabricante)
- volume comercial e estrutura do reservatorio (RT/fabricante)
- secao comercial, protecao/disjuntor, quadro, aterramento e SPDA (RT/fabricante)
- vazao real, simultaneidade, pressao da rede, carga real e demanda medida (RT/concessionaria)
- ancoragem, emenda, estribos, bitola e cobrimento reais (rodadas 39-42, RT)
- combinacoes de acoes, coeficientes e limites de servico (RT, copia licenciada)
- assinatura do RT e ART/RRT em cada folha (sem isso o pacote segue anteprojeto, nao executivo)
- edicao vigente e tabelas das normas citadas (copia licenciada do RT)
- preco, tarifa e BDI com fonte e data (Saturno/RT)

Veredito: ausencia_declarada: executivo so com RT habilitado + ART/RRT assinando cada folha.

Selo: anteprojeto; executivo so com responsavel tecnico habilitado + ART/RRT; Cleber e projetista; software e ferramenta, veredito e do profissional habilitado.
