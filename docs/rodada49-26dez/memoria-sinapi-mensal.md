# Memoria SINAPI mensal importado (rodada 46)

casa unifamiliar ficticia, lote-base 10x20 m em Lavras, mesmo federado um GUID.

Quantidade do modelo (Saturno); preco so de base mensal importada com fonte, mes e UF e vinculo item-codigo declarado:

- revestimento-ceramico-parede: 5.4 m2 (ORC-02, GUID c036635b-b6a3-517f-aa36-10469399f6e0); preco: ausencia declarada
- nicho-embutido-parede: 1 un (ORC-02, GUID 8cfebc2c-a3e1-5fc7-8840-954c36061ee8); preco: ausencia declarada
- painel-ripado: 3.36 m2 (ORC-02, GUID 74ad62fa-38f3-5f28-8973-ae1ad29f2c1b); preco: ausencia declarada
- rodape-parede: 3.6 m (bruto, vaos ausentes) (ORC-02, GUID 107628d1-a446-5ef8-94f0-cfecab649b7d); preco: ausencia declarada
- pintura-parede: 1.32 m2 (ORC-02, GUID a0779fee-2e62-5439-a323-6eb946068334); preco: ausencia declarada

Base mensal: ausencia_declarada.
Contagem: 0/5 itens precificados (contagem, nao orcamento fechado).
Total parcial: ausencia_declarada; soma vinculados: ausencia_declarada; BDI: ausencia_declarada.

Indice R46: 29 folhas, todas anteprojeto; executivo bloqueado sem assinatura do RT + ART/RRT em cada folha.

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

Normas/fontes citadas: ABNT NBR 6492 (representacao de projetos de arquitetura); SINAPI (CAIXA/IBGE): base mensal de precos importada pelo usuario com fonte, mes e UF; tabela nao embutida.

## Exemplo ficticio (so aritmetica, nao aplicado)

ficticio: ceramica 5,40 m2 x R$ 100,00 = R$ 540,00; pintura 1,32 m2 x R$ 50,00 = R$ 66,00; total parcial R$ 606,00 (2/5 itens, sem BDI, sem veredito).

Ausencias declaradas (campo do RT):
- arquivo mensal SINAPI real importado, com fonte, mes de referencia e UF (usuario/orcamentista)
- vinculo real item do quantitativo -> codigo da base, com composicao conferida (orcamentista/RT)
- BDI, encargos e desoneracao declarados com fonte (orcamentista/RT)
- perda, recorte e vaos reais do quantitativo (projeto/RT)
- campos do RT do consolidado R45 (0/21 declarados)
- assinatura do RT e ART/RRT em cada folha (sem isso o pacote segue anteprojeto, nao executivo)

Veredito: ausencia_declarada: executivo so com RT habilitado + ART/RRT assinando cada folha.

Selo: anteprojeto; executivo so com responsavel tecnico habilitado + ART/RRT; Cleber e projetista; software e ferramenta, veredito e do profissional habilitado.
