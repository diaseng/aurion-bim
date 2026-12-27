# Netuno OA hidrossanitário — cobertura atrás da interface congelada (27/12/2026)

Kernel Python (stdlib) no padrão Jupiter OA da frente-a. Nenhuma
interface/index tocado, nada publicado/gasto, sem push (coordenador integra).
Auditoria OA de referência na mesma pasta: `AUDITORIA-OA-NETUNO.md`
(fluxo por subsistemas AF/AQ/esgoto/pluvial; clean room).

**Selo em toda saída:** ferramenta Aurion, anteprojeto **RT 0/21**, RT vazio,
veredito do profissional habilitado. Número sem fonte/data não entra;
ausência é declarada, nunca preenchida. Nenhuma tabela normativa paga
transcrita (NBR 5626/8160/10844 apenas citadas).

## Arquivos

| Arquivo | O quê |
|---|---|
| `aurion_netuno_oa.py` | fluxo OA completo (abaixo) |
| `test_aurion_netuno_oa.py` | 20 testes unittest (mão, recusas, determinismo) |
| `evidencia-testes.txt` | `Ran 20 tests … OK`, EXIT=0 |
| `exemplos/isometrico-prancha-kitnets.svg` | isométrico/prancha do ensaio 8 kitnets |
| `exemplos/resumo-kitnets.json` | quantitativo/pluvial/clash/SINAPI/lote do ensaio |

Rodar: `python3 -m unittest test_aurion_netuno_oa -v` (nesta pasta).

## Fluxo implementado

1. **Ambiente → pontos por kit reutilizável** (`gerar_pontos`,
   `KITS_APARELHOS`): banho (chuveiro AF/AQ/esgoto, lavatório, bacia),
   cozinha (pia AF/AQ/esgoto), área de serviço (tanque). Kit desconhecido
   = `KIT_DESCONHECIDO`, não inventa aparelho.
2. **Pontos → trechos/rede** (`lancar_rede`): origem (shaft) → ramal por
   ambiente/sistema → sub-ramal por ponto; esgoto no sentido do fluxo
   (ponto → ramal → coletor); comprimento Manhattan esquemático declarado;
   peças por regra de lançamento declarada (joelho/tê/registro/junção/inspeção).
3. **Dimensionamento premissa declarada, fail-closed**
   (`dimensionar_rede`): AF/AQ por Q = k·√(Σ pesos jusante), Hazen-Williams
   com C declarado, pressão residual propagada origem → ramal → ponto
   (hf com comprimento equivalente das peças); menor DN **candidato
   declarado** que atende velocidade máxima e pressão residual mínima
   declaradas — nenhum atende = `DN_SEM_CANDIDATO_QUE_ATENDA`, sem clamp.
   Esgoto por Σ UHC jusante contra tabela DN × UHC/declividade declarada;
   sem tabela = `ESGOTO_SEM_TABELA_UHC_RT`. Todo trecho carrega
   `estado_dimensionamento: premissa declarada — confirmação RT pendente`
   (UHC/DN inclusive). Premissa sem fonte/data = `PREMISSA_SEM_FONTE_DATA`.
4. **Pluvial** (`dimensionar_pluvial`): sem IDF local =
   `PLUVIAL_SEM_IDF_LOCAL` e, no fluxo, **ausência declarada** (não derruba
   nem inventa); com IDF declarada (K,a,b,c,T,duração,fonte) + tabela de
   capacidade declarada, calcula I, Q e DN.
5. **Quantitativo reconciliado** (`quantitativo_reconciliado`): peças (un)
   e m de tubo por sistema/DN; sub-ramais == pontos, soma por DN == soma
   dos trechos, peças == soma das peças — divergência = `NAO_RECONCILIA`.
6. **Isométrico/prancha SVG** (`isometrico_prancha_svg`): projeção
   isométrica cor por sistema + painel do quantitativo + selo RT vazio,
   determinístico.
7. **Clash nomeado** (`clash_trechos`): segmento 3D × obstáculo declarado
   de **estrutura** ou **elétrica** (raio do obstáculo + raio do tubo);
   clash nomeado com distância/folga, trecho nunca movido sozinho.
8. **SINAPI candidato** (`registrar_candidatos_sinapi`): uma ficha por item
   do quantitativo com **critério de seleção Muse registrado** e rótulo
   "seleção Muse registrada; selo RT vazio 0/21; veredito profissional do
   RT"; código/descrição só se declarados com fonte/data-base; **preço
   recusado neste módulo** (`SINAPI_PRECO_FORA_DO_MODULO`) — preço só da
   base oficial ingerida no pipeline SINAPI. Sem candidato: ausência
   nomeada, sem preço.
9. **Lavras dentro da lei** (`validar_lote_lavras`): mínimo por uso
   (LC 156/2008 Anexo III, redação LC 377/2018, fonte registrada;
   certidão pendente): popular/unifamiliar 200 m²/10 m; multifamiliar,
   misto e econômico local 300 m²/12 m; hotelaria 1.000 m²/20 m. Abaixo do
   mínimo = recusa, sem adaptar a lei.

## Prova número um por vez (ensaio kitnets 12×25, premissas declaradas)

Premissas de ensaio = valores de teste da frente-a, fonte/data registradas
em `premissas_ensaio_kitnets()` — **não normativas, RT confirma ou troca**.

- 8 unidades × 3 ambientes = **24 ambientes**, **40 aparelhos**
- **96 pontos** (AF 40 + AQ 16 + esgoto 40) — mesmo universo dos 96 trechos
  da frente-a, agora como pontos com ramal próprio
- **160 trechos** (64 ramais + 96 sub-ramais) dimensionados
- **532,0 m de tubo**: AF/DN20 237,6 m · AQ/DN15 96,8 m · esgoto/DN40
  166,4 m · esgoto/DN50 14,8 m · esgoto/DN75 16,4 m
- **472 peças** contadas e reconciliadas ponto a ponto
- Lote 12×25 = 300 m² multifamiliar: dentro do mínimo do uso pela premissa
  registrada (certidão pendente)
- Pluvial: **ausência declarada** (`PLUVIAL_SEM_IDF_LOCAL`) — IDF local de
  Lavras segue pendência nomeada do RT
- SINAPI: 14 fichas de item, critério Muse registrado, **0 com preço**

## Pendências nomeadas (não fechadas aqui)

- UHC/DN, pesos, C, pressões e IDF: premissa declarada de ensaio;
  confirmação/troca pelo RT com fonte/data (tabela normativa paga não
  transcrita).
- Ventilação de esgoto, caixa de gordura/inspeção como objetos, prumada/
  barrilete de edifício vertical e reservatório/bomba: fora deste fluxo OA
  (frente-a já cobre reserva/energia AQ; ventilação segue lacuna da
  auditoria OA).
- Preço/orçamento: pipeline SINAPI sobre a base oficial; aqui só candidato.
- Certidão/zoneamento do lote e assinatura: RT. Estado **RT 0/21** não muda.
