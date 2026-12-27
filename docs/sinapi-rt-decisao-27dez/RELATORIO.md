# Aurion BIM — SINAPI nos elementos: decisão do RT + 27 UFs + metodologia (27/12/2026)

Partida relatada pelo pai: **~97,97%**, interface congelada, SINAPI
candidatos 103/111, cobertura confirmada **0/147**, RT **0/21**, falta
gateway/NF/termos, produção/TLS, CI/PR #2 do dono, corpus Minerva,
BlenderBIM. Regras cumpridas: **interface intacta** (hash abaixo),
nenhum preço inventado, nada publicado/contatado/gasto, Asaas off,
push/commit + marketing atualizado ao avançar (regras do dono).
Cleber Dias, projetista. Preço aprovado: R$ 299/mês.

## % honesto

**+0,05 → ~98,02% do produto, falta ~1,98%** (faixa 97,7–98,3%).
A fila do RT deixou de ser beco (exportava decisão que nada importava)
e a base deixou de ser só MG: as 27 UFs entram em uma passagem com os
campos de metodologia que eram descartados. Mas o que o mercado
compra não se moveu: **cobertura confirmada 0/147 (0/111), RT 0/21,
merge+CI/PR #2 pendente, gateway/NF/chave/termos live 0, produção/
TLS 0, corpus Minerva 0, BlenderBIM externo 0, cliente 0.**

## Entregue

### 1. Circuito de decisão do RT (`aurion_sinapi_decisao_rt.py`)
- **Fila v2 importável** (`saida-exemplo/fila-rt-v2.csv`, 111 linhas,
  sem preço): vocabulário fechado no cabeçalho —
  `decisao_rt` confirmar|recusar|ausencia|receita, `chave_escolhida`
  tipo:codigo, `confirmado_por`, `regime`, `override`,
  `justificativa_rt`, `data_decisao`.
- **Importação dry-run por padrão, atômica ao aplicar**: valida todas
  as linhas contra a base (unidade/exclusão gates duros; núcleo/tipo
  só com override justificado; preço no regime declarado; ambíguo/
  receita/condicional exigem justificativa); qualquer erro = nada
  gravado. Linha em branco nunca confirma o top-1 — provado na base
  real: importar a fila como exportada = 111 ignoradas, **0/147**.
  Idempotente (reimportar = `ja_aplicada`); decisão divergente sobre
  confirmado recusa. `receita` registra decisão de receita própria
  sem precificar; `recusar/ausencia` gravam motivo auditado.
- **Filtro por especificação**: RT declara tokens do projeto e os
  candidatos estreitam sem preço e sem auto-confirmar. Real: tubo
  água fria 691 candidatos → **7 com "25mm"** (ainda ambíguo, decisão
  segue humana).
- **Quantidades do modelo → orçamento**: elementos do projeto
  (guid+elemento_id+quantidade) validados contra as fichas; instância
  sem quantidade só conta 1 se `un`; m/m² sem quantidade é ausência
  nomeada. Exemplo real precifica **0/3** sem confirmação, ausências
  listadas, fonte SINAPI CAIXA/IBGE · MG · 2026-11.
- **Progresso da fila** por prioridade/categoria (P1 = 33 mapeáveis).

### 2. SINAPI por estado — 27 UFs (`aurion_sinapi_uf.py`)
- **Uma passagem** pelo ZIP oficial 11/2026 (~25 s) extrai as 27 UFs,
  cada uma compatível com o ingestor de elementos. MG confere com a
  ingestão anterior: 15.795 registros, 4.532 insumos e 8.549
  composições com preço sem desoneração.
- Campos de metodologia antes descartados, agora ingeridos:
  **localidade de coleta** (capital; 27/27 conferem, 0 avisos),
  **encargos sociais horista/mensalista** por UF/regime (MG sem
  desoneração 1,1623/0,7383), **origem do preço** do insumo
  (C coletado × CR representatividade: 297 C, 4.741 CR) e **%AS** da
  composição (parcela atribuída a SP: SP 0, MG 2.077, AC 3.296,
  RR 4.793 composições com %AS>0, sem desoneração).
- Ausência por UF é dado: insumos sem preço vão de 0 em SP a 2.154
  em RR. **Gate de UF da obra**: base MG não orça obra em SP;
  troca de UF exige revalidação do RT (relatório sem gravar).
- Saída `cobertura-27-ufs.json`: contagens por UF, **sem tabela de
  preços** (base não redistribuída).

### 3. Metodologia CAIXA/IBGE + gatilhos + plano da API
- `METODOLOGIA` codificada com grau de fonte + `METODOLOGIA-SINAPI.md`:
  CAIXA engenharia/aferição × IBGE coleta/mediana, famílias
  homogêneas C/CR, %AS, regimes, BDI fora, Decreto 7.983/2013, sem
  API oficial localizada, redistribuição não presumida.
- **Gatilhos mensais** determinísticos: mês novo esperado (janela
  secundária dias 9–13), base defasada, retificação por hash, layout
  mudou por fingerprint (parar, fail-closed), código confirmado que
  sumiu (suspender e bloquear preço). Hoje: nenhum gatilho; próximas
  tentativas propostas 10/13/16 de jan/2027 p/ referência 12/2026 —
  **cron não instalado**, ativar só com aprovação do dono.
- **Plano da API de autoextração** (`PLANO_API_AUTOEXTRACAO` +
  `saida-exemplo/plano-api-autoextracao.json`): pipeline em 7 etapas
  (gatilho → entrada pelo dono → conferir hash/fingerprint → ingerir
  UFs → vincular 147 → revalidar → publicar interno), 8 endpoints
  locais `/v1/sinapi/*`, idempotência mes+sha+ufs, fail-closed, sem
  redistribuição, aceite testável. Autoextração nunca é scraping da
  consulta web nem contorno de robots.

## Testes / staging / interface
- **25/25 testes novos OK** (17 decisão/modelo + 8 UF/gatilhos,
  integração com ZIP real) + regressões sinapi-elementos **15/15**,
  sprint100 **22/22**, sprint100b **20/20**. `evidencia-testes.txt`.
- **Staging local smoke OK** (`staging_smoke.py`, loopback efêmero):
  healthz/readyz 200, cobrança off, hash da UI servida confere,
  traversal 404. **LetsCloud remota não tocada**: deploy remoto exige
  acesso à instância + aprovação do passo (pacote segue pronto);
  nada publicado. Observado outro processo já ouvindo em
  127.0.0.1:18099 com UI diferente — não tocado.
- **Interface congelada**: screenshot 1440×900 erros/rede/overflow=0,
  conferida visualmente; SHA-256 idêntico nos quatro lugares:
  `843f17724f7d3ca935b56461004cf1690e5fa8a27e097b019ca046658f35156d`.
  A tela ainda diz "sem base SINAPI" — desatualizado, não mexido pela
  regra do dono; corrigir ao descongelar, ligando UI à fila/API.

## Marketing (regra pétrea: atualizar ao avançar)
`MARKETING-ATUALIZACAO-27DEZ.md`: claim só do comprovado (27 UFs,
103/111 candidatos, fila importável, %AS/origem visíveis), legenda
rascunho e lista do que não dizer. **Nada publicado**; estreia
@aurionbim 30/12 10h não tocada.

## Concorrentes — onde cada um ainda ganha
Valores das rodadas anteriores (27/12, pelo dono; não reverificados).

| Concorrente | Ganha em | Aurion responde |
|---|---|---|
| AltoQi (~R$ 10.704/ano) | base de custos própria, orçamento pronto | SINAPI oficial 27 UFs + decisão RT auditável; falta RT confirmar |
| Revit (~R$ 10.735/ano) | autoria BIM, famílias | modelo federado 17 módulos; famílias/assets = falta |
| Archicad (~R$ 8.205–9.652/ano) | autoria/render/biblioteca | render gratuito próprio; assets = falta |
| Promob/SketchUp/Twinmotion | catálogos, modelagem livre, render RT | Lares/Topos/render próprios; catálogos = falta |

Diferencial sustentado: orçamento que declara ausência por item e
por UF, mostra origem do preço e %AS, não desempata variante pelo
preço e só precifica após decisão registrada do profissional.

## Rota de delegação / descartado
Skills da casa: programação-desenvolvimento → segurança-software →
SINAPI extrator mensal → no-ai-slop no texto; marketing só rascunho.
Código de produto = Muse direto local (CPU, stdlib); pool gratuito e
Colab não usados, saldo intacto. Descartado: baixar base nova,
scraping/robots contornado, auto-confirmar top-1, desempatar por
preço, emprestar preço de outra UF, redistribuir tabela, tocar UI,
instalar cron, deploy remoto sem acesso/aprovação, Asaas live,
publicar/contatar.

## Falta / próximos passos (dono/pai)
1. **RT**: preencher `fila-rt-v2.csv` P1→P4 (77 ambíguos pedem
   especificação; 8 sem candidato pedem receita/ausência; estrutural
   pede coeficientes) e importar com `aplicar=True`. Cobertura sai
   de 0/111 só aí. Declarar UF e regime da obra.
2. Merge ao produto + CI verde lido; **PR #2 só com o dono** (aberto,
   head rodada53). Ao descongelar: corrigir "sem base SINAPI" e ligar
   UI à API local planejada.
3. Aprovar (ou não) cron mensal dias 10/13/16 e deploy staging
   LetsCloud com acesso à instância.
4. Gateway/NF/chave no cofre/termos com advogado/conta PJ (Asaas por
   último); produção/TLS/domínio com aprovação.
5. BlenderBIM externo, corpus Minerva licenciado, assets/catálogos;
   RT assinando 0/21; primeiro cliente.

Regeneração: `python3 aplicar.py && python3 -m unittest discover -s
tests && node gerar_screenshots.mjs && python3 staging_smoke.py`

## Push/commit (regra pétrea)
Branch `sinapi-rt-decisao-27dez` a partir da main
(`dbad9e660379efc01e43cc63061c018d172f107e`), commit
`737740da7b1a360a6824e84337f80137c1bc9e6e` com 27 arquivos texto em
`docs/sinapi-rt-decisao-27dez/` (sem PNG/SQLite/fila CSV com
descrições da base). PR #2 não tocado; nenhum merge feito.
