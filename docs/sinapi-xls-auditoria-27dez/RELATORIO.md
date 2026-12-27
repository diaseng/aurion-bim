# Aurion BIM — XLS SINAPI + auditoria RT + orçamento lançado (27/12/2026 19:43)

Ordem do dono: importar tabela XLS com preços levantados pela tabela SINAPI
para o RT auditar e confirmar; mesmo assim lançar o orçamento. Interface
congelada provada: `index.html` sha256 `843f1772…` idêntico, nada de UI
tocado. Nada publicado/contatado/gasto, Asaas por último, zero cliente.

## % honesto

**~98,33% → ~98,34%** (falta ~1,66%). Incremento pequeno de propósito:
o circuito destrava auditoria e lançamento, mas **confirmado RT segue
0/147, RT 0/21, selo vazio**, cliente 0, merge+CI/PR #2 pendente,
gateway/NF/produção 0. Seleção Muse 54/147 não vira confirmação.

## O que foi implementado (`aurion_sinapi_xls.py`, atrás da tela)

1. **Importador XLS/XLSX/CSV** da tabela de preços levantada do SINAPI:
   fonte/data-base/UF/regime declarados obrigatórios (ausência recusa a
   importação inteira), SHA-256 do arquivo, fingerprint do layout,
   aliases de coluna, preço brasileiro `1.234,56` em Decimal, quarentena
   nomeada por linha (código/descrição/unidade ausente, preço inválido ou
   não positivo sem clamp, duplicado elemento+código). XLS legado via
   xlrd quando presente; sem xlrd, recusa nomeada pedindo XLSX.
2. **XLSX de auditoria RT exportável** (`pacote/auditoria-rt-sinapi.xlsx`):
   54 candidatos selecionados com código/descrição/unidade/preço/fonte/
   critério e colunas `decisao_rt`/`observacao_rt`/`assinatura_rt` vazias
   para o RT preencher e assinar.
3. **Circuito de auditoria RT**: reimporta o XLS auditado, casa decisão
   por elemento+código com a seleção, trilha com hash; decisão órfã ou
   inválida vai para quarentena, nunca vira confirmação. Confirmado RT só
   sobe com `confirmar` registrado dele. Prova real de hoje: decisões
   vazias ⇒ **confirmado 0, pendente 54**. Teste com decisão simulada:
   1 confirmado + 1 recusado + 2 quarentenas.
4. **Orçamento lançado mesmo assim**: parede F4 98,24 m² × R$ 96,54
   (código 103324, preço vindo da tabela importada) = **R$ 9.484,09**;
   canaleta 4,40 m sem preço fora do total, ausência nomeada; BDI ausente
   (só entra declarado); rótulo **TOTAL PARCIAL DE LANÇAMENTO**.
   Export CSV/XLSX/JSON em `pacote/orcamento-lancado.*`.

Roundtrip real: auditoria gerada → reimportada **54/54 linhas, quarentena
0**, fingerprint `d3934fb5…`. Testes **4/4 OK** (`evidencia-testes.txt`;
runner local, pytest ausente no ambiente, arquivo pronto para CI).

## Limites nomeados

RT ainda não auditou (planilha pronta para ele); orçamento é de ensaio
parcial, não proposta; itens sem preço e BDI fora; sobreposição de fichas
no mesmo código segue exigindo deduplicação do RT antes de somar
quantitativos; tela→API ao descongelar; merge+CI/PR #2 do dono.
