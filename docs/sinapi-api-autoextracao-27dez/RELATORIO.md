# Aurion BIM — API de autoextração/ingestão mensal SINAPI executável (27/12/2026)

Partida relatada pelo pai: **~98,02%**, interface congelada, base
oficial SINAPI 2026-11 em disco, 103/111 mapeáveis com candidato,
cobertura confirmada **0/147**, RT **0/21**, plano da API especificado
mas não executável, cron não instalado, PR #2 do dono, Asaas off.
Regras cumpridas: interface intacta (hash abaixo), nenhum preço
inventado, nada publicado/contatado/gasto, saldo Colab intacto,
push/commit + marketing atualizado ao avançar. Cleber Dias,
projetista. Preço aprovado: R$ 299/mês.

## % honesto

**+0,04 → ~98,06% do produto, falta ~1,94%** (faixa 97,8–98,3%).
Denominador: produto comercial vendável (autoria federada 17 módulos,
orçamento SINAPI por UF com decisão RT, conta/gateway/NF/termos,
produção/TLS, CI/merge, corpus Minerva, assets, cliente). O plano da
API virou serviço rodando e provado no arquivo oficial real; o que o
mercado compra não se moveu: **cobertura confirmada 0/147 (0/111),
RT 0/21, merge+CI/PR #2 pendente, gateway/NF/chave/termos live 0,
produção/TLS 0, corpus Minerva 0, cliente 0.** API sem RT confirmando
não precifica obra nenhuma — por desenho.

## Entregue — `aurion_sinapi_api.py` (stdlib, loopback)

Pipeline do plano, executável de ponta a ponta: gatilho mensal →
ZIP oficial entregue pelo dono (upload ou inbox) → hash SHA-256 +
fingerprint de layout contra baseline → ingestão das UFs em uma
passagem → sincronização da fila dos 147 por UF → revalidação dos
confirmados → manifesto/cobertura internos sem preço. CLI equivalente
(`servir|ingerir|inbox|status|atualizacao`) e `cron.example` proposto,
**não instalado**.

- **10 rotas** `/v1/sinapi/*` + `/healthz`: status, ufs, metodologia,
  atualizacao, fila-rt (CSV v2 sem preço), progresso, ingestoes
  (upload do ZIP), inbox, decisoes (dry-run padrão, aplicar atômico),
  orcamentos (UF/regime/BDI declarados ou recusa nomeada).
- **Papéis por token Bearer**: viewer lê, editor/owner escreve;
  token vem de `AURION_SINAPI_TOKENS_JSON` (cofre → ambiente), nunca
  do repositório. Bind só loopback: expor pede proxy/TLS + conta do
  backend. Escrita local sem token só com flag explícita de staging.
- **Idempotência mês+sha+UFs**: reingerir é no-op auditado; expandir
  UFs do mesmo arquivo reingere a união; retificação (mesmo mês, hash
  novo) vira versão nova ao lado da antiga, nunca sobrescreve.
- **Fail-closed**: layout divergente do baseline recusa 409 antes de
  gravar (aceitar layout novo é ato explícito pós-conferência);
  fonte não-CAIXA/SINAPI, ZIP inválido, UF não ingerida, regime/BDI
  não declarados: recusa nomeada, nada parcial.
- **Revalidação na virada de base**: de-para confirmado cujo código
  sumiu, mudou descrição/unidade ou perdeu preço no regime
  confirmado fica **suspenso** e bloqueia preço até o RT decidir.
- **Sem redistribuição**: guarda `_sem_preco` nas respostas de
  manifesto/cobertura/status; preço só em item de orçamento com
  vínculo confirmado vigente. Fila persistente por UF (SQLite +
  auditoria encadeada), versões em disco com hash conferido no
  restart (ZIP corrompido não é servido).
- Dois bugs reais achados e corrigidos pelos testes: SQLite da fila
  entre threads do servidor HTTP (conexão cross-thread + rotas
  serializadas) e recusa de auth antes de ler corpo grande gerando
  broken pipe (drena o corpo antes do erro).

## Prova no arquivo oficial real (`aplicar.py`, dados temporários)

- Ingestão 27 UFs em uma passagem: **56,08 s**, mês 2026-11, MG
  15.795 registros (10.757 composições, 8.549 com preço sem
  desoneração; 5.038 insumos, 4.532 com preço) — confere a ingestão
  anterior. Candidatos MG 103/111, cobertura confirmada **0/147**.
- Reingestão MG: `no_op_idempotente`. Fila RT MG: 111 linhas;
  importar em branco: 111 ignoradas, 0 aplicadas, segue 0/147.
- Orçamento exemplo MG sem confirmação: **0/3 precificados**,
  subtotal R$ 0,00 declarado, ausências nomeadas, fonte SINAPI
  CAIXA/IBGE · MG · 2026-11 · sha256 a0cc876c6a20…
- HTTP loopback com papéis: healthz 200, status sem token 401,
  viewer 200, ingestão viewer 403, ingestão editor repetida 200
  no-op, rota inexistente 404.
- Gatilhos: nenhum hoje; próximas tentativas 10/13/16 jan/2027 para
  referência 12/2026. Cron **não instalado**.

## Testes / staging / interface

- **37/37 na rodada** (12 novos da API + 25 decisão/UF reverdes,
  integração ZIP oficial real) + regressões sinapi-elementos
  **15/15**, sprint100 **22/22**, sprint100b **20/20**.
  `evidencia-testes.txt`.
- **Staging local smoke OK** (loopback efêmero): healthz/readyz 200,
  cobrança off, hash da UI servida confere, traversal 404.
  **LetsCloud remota não tocada**: deploy do pacote na instância
  127.0.0.1:8081 exige acesso + aprovação do passo; nada publicado.
- **Interface congelada**: screenshot 1440×900 erros/rede/overflow=0,
  conferida visualmente; SHA-256 idêntico ao da rodada anterior:
  `843f17724f7d3ca935b56461004cf1690e5fa8a27e097b019ca046658f35156d`.
  A tela ainda diz "sem base SINAPI" — desatualizado, não mexido pela
  regra do dono; corrigir ao descongelar, ligando UI a esta API.

## Marketing (regra pétrea: atualizar ao avançar)

`MARKETING-ATUALIZACAO-27DEZ.md`: claim só do comprovado (API
executável, 27 UFs, idempotência, layout fail-closed, suspensão na
retificação), legenda rascunho e lista do que não dizer. **Nada
publicado**; estreia @aurionbim não tocada.

## Concorrentes — onde cada um ainda ganha

Valores relatados pelo dono (27/12; não reverificados nesta rodada).

| Concorrente | Ganha em | Aurion responde |
|---|---|---|
| AltoQi (~R$ 10.704/ano) | base de custos própria, orçamento pronto | SINAPI oficial 27 UFs + API mensal + decisão RT auditável; falta RT confirmar |
| Revit (~R$ 10.735/ano) | autoria BIM, famílias | modelo federado 17 módulos; famílias/assets = falta |
| Archicad (~R$ 8.205–9.652/ano) | autoria/render/biblioteca | render gratuito próprio; assets = falta |

Diferencial sustentado: ingestão mensal idempotente e fail-closed
sobre a fonte oficial, ausência declarada por item e por UF, origem
do preço e %AS visíveis, suspensão automática na retificação e preço
só após decisão registrada do profissional.

## Rota de delegação / descartado

Skills da casa: programação-desenvolvimento → segurança-software →
SINAPI extrator mensal → no-ai-slop no texto; marketing só rascunho.
Código de produto = Muse direto local (CPU, stdlib); pool gratuito e
Colab não usados, saldo intacto. Descartado: baixar base nova,
scraping/robots contornado, download automático da CAIXA,
auto-confirmar top-1, desempatar por preço, emprestar preço de outra
UF, redistribuir tabela, tocar UI, instalar cron, bind fora de
loopback, deploy remoto sem acesso/aprovação, Asaas live,
publicar/contatar.

## Falta / próximos passos (dono/RT)

1. **RT**: preencher a fila P1→P4 (77 ambíguos pedem especificação;
   8 sem candidato pedem receita/ausência) e importar pela API com
   `aplicar=1`. Cobertura sai de 0/111 só aí. Declarar UF e regime.
2. **Dono**: aprovar (ou não) cron dias 10/13/16 e deploy staging
   LetsCloud do pacote (API atrás da tela congelada, token pelo
   cofre); merge ao produto + CI verde lido; **PR #2 só com o dono**.
3. Ao descongelar: corrigir "sem base SINAPI" e ligar UI à API.
4. Gateway/NF/chave no cofre/termos com advogado/conta PJ (Asaas por
   último); produção/TLS/domínio com aprovação.
5. Corpus Minerva licenciado, assets/catálogos, BlenderBIM externo;
   RT assinando 0/21; primeiro cliente.

Regeneração: `python3 aplicar.py && python3 -m unittest discover -s
tests && node gerar_screenshots.mjs && python3 staging_smoke.py`

## Push/commit (regra pétrea)

Branch `sinapi-api-autoextracao-27dez` a partir da main
(`dbad9e660379efc01e43cc63061c018d172f107e`), commit
`35b2beb11c855787b9889a34a032776ea855b4fa` com 30 arquivos texto em
`docs/sinapi-api-autoextracao-27dez/` (sem PNG/SQLite/ZIP da base),
lido de volta (commit + RELATORIO.md). PR #2 não tocado; nenhum
merge feito.
