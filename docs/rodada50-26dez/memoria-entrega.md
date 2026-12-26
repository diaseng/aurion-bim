# Memoria entrega comercial (rodada 49)

casa unifamiliar ficticia, lote-base 10x20 m em Lavras, mesmo federado um GUID.

SBOM CycloneDX com 58 componentes e SHA-256 por arquivo; dependencias externas: 0 (biblioteca padrao apenas); scanner de segredos: 0 achados. Instalacao limpa de um comando (`python3 aurion.py demo --saida &lt;pasta&gt;`), sem rede, provada em copia isolada.

Intake do RT: 21 campos nomeados, 0 declarados de verdade; declarar exige nome, registro, ART/RRT e fonte, e nao aprova nada — veredito e do RT assinando cada folha. Arquivo aberto: 106 entidades, pre-checagem sem_defeito_detectado; abertura em terceiro segue ausencia declarada, certificado false.

Indice R49: 35 folhas, todas anteprojeto; executivo bloqueado sem assinatura do RT + ART/RRT em cada folha.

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
| ORC-01 | Orcamento | arquivo mensal SINAPI real com fonte, mes e UF | 076772d02eaf54e7… |
| ORC-02 | Orcamento | vinculo item-codigo e BDI declarados do orcamentista/RT | d16be8f3a3f128fb… |
| IFC-01 | Interoperabilidade | abertura em visualizador de terceiro e espessura RT | d74cd654a9de6bf7… |
| IFC-02 | Interoperabilidade | colocacao real das instancias e assinatura RT/ART-RRT | 31a0efb06e6c4ba6… |
| INT-01 | Interface | limiar de legibilidade e assinatura RT/ART-RRT | 77eb15825d702c22… |
| INT-02 | Interface | teste com usuario real e assinatura RT/ART-RRT | 9f26b5f044e72e5a… |
| ENT-01 | Entrega | licenca do produto (dono) e assinatura RT/ART-RRT | 2d4ddcc9b53c0f3e… |
| ENT-02 | Entrega | 21 campos do RT, viewer de terceiro e ART/RRT | bd9ac9faf87c12e0… |

Normas/fontes citadas: CycloneDX (formato de SBOM): citado por nome e assunto; conformidade do formato nao certificada pelo software; buildingSMART IFC4 (arquivo aberto): citado por nome; certificado false, abertura em terceiro ausencia declarada; ABNT NBR 6492 (representacao de projetos): citada por numero e assunto, tabela nao copiada.

Ausencias declaradas (campo do dono/RT/terceiro):
- licenca de distribuicao do produto decidida pelo dono (SBOM declara a ausencia; nada e presumido)
- assinatura de codigo/instalador e canal de cobranca ligados (dono; instalacao limpa local provada)
- 21 campos do RT declarados de verdade (intake pronto, 0/21; exemplo ficticio nao aplicado ao modelo)
- abertura do IFC em visualizador de terceiro registrada (pre-checagem local nao substitui o terceiro)
- arquivo mensal SINAPI real, vinculos e BDI (orcamentista/RT, rodada 46: 0/5 precificados)
- check do PR, merge e validacao com cliente real (dono/cliente; sem isso nao ha venda de prateleira)
- assinatura do RT e ART/RRT em cada folha (sem isso o pacote segue anteprojeto, nao executivo)

Veredito: ausencia_declarada: executivo so com RT habilitado + ART/RRT assinando cada folha.

Selo: anteprojeto; executivo so com responsavel tecnico habilitado + ART/RRT; Cleber e projetista; software e ferramenta, veredito e do profissional habilitado.
