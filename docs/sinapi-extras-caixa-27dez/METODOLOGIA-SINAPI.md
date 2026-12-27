# SINAPI no Aurion — metodologia CAIXA/IBGE e uso por UF (27/12/2026)

Fonte estruturada: `saida-exemplo/metodologia-caixa-ibge.json`
(`aurion_sinapi_uf.METODOLOGIA`, com grau de fonte por item).

- **CAIXA** define/mantém a engenharia (insumos, composições, aferição
  AF_MM/AAAA, cadernos técnicos) e publica os relatórios mensais.
  **IBGE** coleta, apura e calcula preços medianos e salários nas 27
  UFs. Base legal: Decreto 7.983/2013 (conferir texto vigente).
- **Por UF**: preço/custo refere-se à localidade de coleta da planilha
  (capital — ex. MG = Belo Horizonte, conferido na ingestão das 27
  UFs sem aviso). Preço em branco = sem coleta na UF: ausência
  oficial, nunca preencher com outra UF. Encargos sociais
  horista/mensalista vêm por UF e regime no topo de cada aba e agora
  são ingeridos (MG sem desoneração: horista 1,1623 · mensalista
  0,7383; com desoneração: 1,0033 · 0,6106 — referência 11/2026).
- **Origem do preço do insumo**: C = coletado pelo IBGE na UF;
  CR = coeficiente de representatividade da família homogênea.
  Na base 11/2026: 297 C e 4.741 CR em cada UF. CR é imputação
  metodológica declarada, não preço inventado — e o RT vê a origem.
- **%AS da composição**: parcela do custo obtida com preços de São
  Paulo por falta de coleta na UF. SP = 0 por definição; MG tem
  2.077 composições com %AS>0 (sem desoneração), AC 3.296, RR 4.793.
  %AS alto = custo menos local: sinalizar ao RT, nunca esconder.
- **Regimes**: sem × com desoneração não se misturam; regime da obra
  é decisão do profissional. **BDI** é fora do SINAPI.
- **API**: a CAIXA não publica API oficial localizada; a do Aurion é
  local sobre o ZIP oficial ingerido, sem endosso sugerido e sem
  redistribuir a tabela (licença de redistribuição não localizada).
- **Atualização mensal**: gatilhos em `saida-exemplo/gatilhos-atualizacao.json`
  (mês novo esperado, defasagem, retificação por hash, layout por
  fingerprint, código confirmado que sumiu). Tentativas propostas
  dias 10/13/16 — agendar só com aprovação do dono; download pelo
  navegador oficial, sem contornar robots.

## Materiais extras do ZIP mensal (27/12/2026)

Além da Referência, o ZIP oficial traz famílias/coeficientes,
% mão de obra e manutenções — antes descartados, agora ingeridos
como referência (`aurion_sinapi_extras.py`): analítico com
coeficientes e situação por item (expansão até insumo-folha, ciclo
recusado), CR da família por UF (explica origem CR, não é preço),
%MO por UF/regime (apoio a encargos/BDI do RT) e manutenções do mês
(sinal de virada ao lado do diff). Base 11/2026 real: 10.757
composições analíticas (57.401 itens, 10.145 com AF), 5.038 insumos
em 297 famílias, 8.551 composições %MO por regime, 34.995
manutenções. Ausência nunca vira zero; nada redistribui preço.
