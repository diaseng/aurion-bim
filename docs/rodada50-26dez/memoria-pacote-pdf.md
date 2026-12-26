# Memoria pacote PDF das pranchas (rodada 50)

casa unifamiliar ficticia, lote-base 10x20 m em Lavras, mesmo federado um GUID.

PDF A3 paisagem unico: 38 paginas (capa/indice + 37 folhas), 223006 bytes, SHA-256 365045c68b51550a…, escala declarada 1:20, gerador vetorial so com biblioteca padrao (`python3 aurion.py pdf --saida <arquivo.pdf>`). Subconjunto SVG declarado; elemento fora dele e recusado nomeado, nunca descartado em silencio.

Indice R50: 37 folhas, todas anteprojeto; executivo bloqueado sem assinatura do RT + ART/RRT em cada folha. Assinatura digital e conferencia impressa seguem ausencia declarada.

| Folha | Disciplina | Pagina | Pendencia RT | SHA-256 |
|---|---|---|---|---|
| EST-01 | Estrutural | 2 | limites e solo do RT | 02139f4ae7be0f10… |
| EST-02 | Estrutural | 3 | limites e solo do RT | 5173061bc077ad85… |
| HID-01 | Hidraulica | 4 | diametro real e pressao do RT | 97e92cda14611898… |
| HID-02 | Hidraulica | 5 | diametro real e pressao do RT | e29e2f2884f020d6… |
| ELE-01 | Eletrica | 6 | circuito, quadro e protecao do RT | 2e40c555f6b1cdc6… |
| ELE-02 | Eletrica | 7 | circuito, quadro e protecao do RT | afe2731142f68b96… |
| EST-03 | Estrutural | 8 | velocidade do local do RT | 9e4bd2863b405d12… |
| MAR-01 | Marcenaria | 9 | aparelho e manual reais | c5559bb6bf25e243… |
| EST-04 | Estrutural | 10 | ligacoes e flambagem do RT | b6a4c57e702c5a00… |
| MAR-02 | Marcenaria | 11 | vao de 700 mm e medida de campo | 8c685774e0891524… |
| EST-05 | Estrutural | 12 | combinacoes e deslocamento admissivel do RT | 6e45b29264ca3eac… |
| EST-06 | Estrutural | 13 | secao, material e resistencia declarados do RT | a2177f18f9a40c59… |
| EST-07 | Estrutural | 14 | bitola, quantidade e cobrimento declarados do RT | b9b785b0c3a2f599… |
| EST-08 | Estrutural | 15 | tipo, dimensoes e sondagem do RT/geotecnia | 903742887d37cf7a… |
| ARQ-01 | Arquitetura | 16 | aberturas, revestimento e soleira do projeto/RT | 0fafcdca53e6c03b… |
| EST-09 | Estrutural | 17 | dobra, raio, gancho e ancoragem declarados do RT | 15cb7194448adb28… |
| EST-10 | Estrutural | 18 | ancoragem, emenda e estribos declarados do RT | 0fb168f688523a38… |
| CAL-01 | Calculo | 19 | declaracao comercial/real de cada disciplina do RT | 363ed4a2fd29ae74… |
| HID-03 | Hidraulica | 20 | diametros e volume comerciais declarados do RT | 3633258fed1c0dec… |
| ELE-03 | Eletrica | 21 | secao comercial e protecao declaradas do RT | 26437a474739699c… |
| EST-11 | Estrutural | 22 | coeficientes e vaos declarados do RT com fonte | 5cc75756e366cd74… |
| CAL-02 | Calculo | 23 | combinacao declarada por disciplina do RT | e45218110afb331c… |
| EST-12 | Estrutural | 24 | limites de servico declarados do RT com fonte | 2fd361c145218d10… |
| HID-04 | Hidraulica | 25 | limite de pressao e comercial declarados do RT | 27f5f087b9ba9bfd… |
| ELE-04 | Eletrica | 26 | limite de queda e comercial declarados do RT | 486cce158fe530c0… |
| ARQ-02 | Arquitetura | 27 | aberturas e revestimento declarados do projeto/RT | 0510a2e458371e87… |
| CAL-03 | Calculo | 28 | declaracao completa de cada disciplina do RT | 8e63f1fec9072893… |
| ORC-01 | Orcamento | 29 | arquivo mensal SINAPI real com fonte, mes e UF | 076772d02eaf54e7… |
| ORC-02 | Orcamento | 30 | vinculo item-codigo e BDI declarados do orcamentista/RT | d16be8f3a3f128fb… |
| IFC-01 | Interoperabilidade | 31 | abertura em visualizador de terceiro e espessura RT | d74cd654a9de6bf7… |
| IFC-02 | Interoperabilidade | 32 | colocacao real das instancias e assinatura RT/ART-RRT | 31a0efb06e6c4ba6… |
| INT-01 | Interface | 33 | limiar de legibilidade e assinatura RT/ART-RRT | 77eb15825d702c22… |
| INT-02 | Interface | 34 | teste com usuario real e assinatura RT/ART-RRT | 9f26b5f044e72e5a… |
| ENT-01 | Entrega | 35 | licenca do produto (dono) e assinatura RT/ART-RRT | 2d4ddcc9b53c0f3e… |
| ENT-02 | Entrega | 36 | 21 campos do RT, viewer de terceiro e ART/RRT | bd9ac9faf87c12e0… |
| PDF-01 | Pacote PDF | 37 | assinatura RT/ART-RRT em cada folha do PDF | d552412c9e0d5faa… |
| PDF-02 | Pacote PDF | 38 | conferencia impressa pelo RT e ART/RRT | 240e77be599dc531… |

Normas/fontes citadas: ISO 32000 (PDF): citado por nome e assunto; conformidade nao certificada pelo software, gerador proprio stdlib; ABNT NBR 6492 (representacao de projetos) e folha A3: citadas por numero/assunto, tabela nao copiada; buildingSMART IFC4: mesmo GUID do arquivo aberto nas folhas; certificado false, terceiro ausencia declarada.

Ausencias declaradas (campo do dono/RT/terceiro):
- assinatura digital do PDF e do instalador (dono; PDF sai sem assinatura, selo RT vazio em cada folha)
- conferencia do PDF impresso em A3 pelo RT (escala declarada 1:20; impressao fora de 100% invalida a cota)
- licenca do produto e canal de cobranca (dono, R49)
- 21 campos do RT declarados (0/21) e abertura do IFC em terceiro (R49, ausencia declarada)
- check do PR, merge e cliente real (dono/cliente)
- assinatura do RT e ART/RRT em cada folha (sem isso o pacote segue anteprojeto, nao executivo)

Veredito: ausencia_declarada: executivo so com RT habilitado + ART/RRT assinando cada folha.

Selo: anteprojeto; executivo so com responsavel tecnico habilitado + ART/RRT; Cleber e projetista; software e ferramenta, veredito e do profissional habilitado.
