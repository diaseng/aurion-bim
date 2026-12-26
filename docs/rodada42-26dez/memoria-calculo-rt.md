# Memoria calculo RT consolidado (rodada 42)

casa unifamiliar ficticia, lote-base 10x20 m em Lavras, mesmo federado um GUID.

Demanda do modelo: P1 escada momento 10.915 kN.m, P2 rampa 10.547 kN.m, P3 fundacao reacao total 93.322 kN, fachadas 16.80 m2.

Declaracao de ancoragem/estribos do RT: nenhuma — ausencia declarada.

Indice R42: 17 folhas, todas anteprojeto; executivo bloqueado sem assinatura do RT + ART/RRT em cada folha.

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

Normas citadas: ABNT NBR 6118 (projeto de estruturas de concreto); ABNT NBR 7480 (aco destinado a armaduras de concreto); ABNT NBR 6122 (projeto e execucao de fundacoes); ABNT NBR 8681 (acoes e seguranca nas estruturas); ABNT NBR 6492 (representacao de projetos de arquitetura).

## Exemplo ficticio (so aritmetica, nao aplicado)

P1 ficticia: ancoragem 10 x 0,40 = 4,00 m; estribos teto(4,20/0,15)+1 = 29; comprimento 29 x 0,80 = 23,20 m; bitola 5 mm ficticia.

Ausencias declaradas (campo do RT):
- comprimento de ancoragem, emenda e gancho reais por posicao (declaracao do RT com fonte)
- bitola, espacamento e perimetro reais dos estribos e armadura de cisalhamento/puncao (RT)
- As requerido, coeficientes e combinacoes de acoes (RT, copia licenciada)
- bitola, quantidade e cobrimento reais (rodada 39, RT)
- dobra, angulo, raio e gancho reais (rodada 41, RT)
- tipo, dimensoes e tensao admissivel da fundacao com sondagem (rodada 40, RT/geotecnia)
- assinatura do RT e ART/RRT em cada folha (sem isso o pacote segue anteprojeto, nao executivo)
- edicao vigente e tabelas das normas citadas (copia licenciada do RT)
- preco e BDI com fonte e data (Saturno/RT)

Veredito: ausencia_declarada: executivo so com RT habilitado + ART/RRT assinando cada folha.

Selo: anteprojeto; executivo so com responsavel tecnico habilitado + ART/RRT; Cleber e projetista; software e ferramenta, veredito e do profissional habilitado.
