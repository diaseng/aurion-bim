# Aurion BIM — materiais extras Caixa/SINAPI como referência (27/12/2026)

Partida relatada pelo pai: **~98,08%**, interface congelada, diff/
prévia de virada entregue, base oficial 2026-11, cobertura confirmada
**0/147**, RT **0/21**, cron não instalado, PR #2 do dono, Asaas off.
Lacuna fechada: o ZIP mensal oficial tem 4 arquivos e só a planilha
de Referência era ingerida — famílias/coeficientes, % mão de obra,
manutenções e a aba Analítico eram **descartados**. Agora são
referência técnica atrás da tela, sem redistribuir preço. Cleber
Dias, projetista. Preço aprovado: R$ 1.490 licença + R$ 1.490
implantação + R$ 299/mês.

## % honesto

**+0,02 → ~98,10% do produto, falta ~1,90%** (faixa 97,8–98,3%).
Os extras completam o material de orçamento Caixa que o RT usa para
julgar vínculo (estrutura da composição, origem CR, %MO, manutenção
do mês), mas o que o mercado compra não se moveu: **cobertura
confirmada 0/147, RT 0/21, merge+CI/PR #2 pendente, gateway/NF/
chave/termos live 0, produção/TLS 0, corpus Minerva 0, cliente 0.**

## Entregue — `aurion_sinapi_extras.py` + 5 rotas de leitura

- **Analítico de composições** (aba "Analítico"; "Analítico com
  Custo" recusada por desenho): grupo, descrição, unidade, situação,
  itens com tipo/código/coeficiente/situação e **aferição
  AF_MM/AAAA** nomeada da descrição oficial (caderno técnico não
  baixado nem redistribuído — ausência declarada). Expansão recursiva
  até insumo-folha com coeficientes multiplicados; ciclo e teto de
  nós são recusas nomeadas, sem truncar em silêncio.
- **Famílias e coeficientes**: família homogênea + coeficiente CR
  por UF do insumo — explica a origem CR do preço; ausência na UF
  nunca vira zero nem coeficiente de outra UF.
- **% mão de obra** por composição/UF/regime (sem × com desoneração
  não se misturam; regime declarado pelo profissional).
- **Manutenções do mês** por código e resumo por tipo/manutenção —
  sinal de virada ao lado do diff entre meses.
- **API** (viewer/editor/owner, loopback): `GET /v1/sinapi/extras`,
  `/composicao-analitica?codigo=&expandir=1`, `/familia?insumo=&uf=`,
  `/mao-de-obra?codigo=&uf=&regime=`, `/manutencoes?codigo=`.
  Extras lidos do ZIP da versão ativa com hash conferido; mês dos
  extras divergente do mês da base recusa.
- **Fail-closed**: mês divergente entre os 4 arquivos recusa; layout
  sem cabeçalho recusa nomeado; arquivo extra ausente vira ausência
  declarada no manifesto (não bloqueia o resto, não inventa).
  **Nenhuma saída leva preço** (guarda `_sem_preco` nas rotas).

## Prova no arquivo oficial real (`aplicar.py`, dados temporários)

- Ingestão MG do ZIP 2026-11 (sha256 a0cc876c6a20…): 20,64 s,
  cobertura confirmada **0/147**. Extras em 20,8 s, **zero ausências**:
  **10.757 composições analíticas, 57.401 itens, 10.145 com
  aferição AF; 5.038 insumos em 297 famílias; 8.551 composições
  %MO por regime; 34.995 manutenções** (6.322 insumos / 28.673
  composições).
- Exemplo real: composição 104658 (AF_03/2024), 5 itens, expansão a
  14 insumos-folha; %MO MG sem desoneração 0,3241; família do insumo
  34353 com CR MG declarado. HTTP 200 nas 5 rotas com viewer, 401
  sem token, sem preço em corpo algum.

## Testes / staging / interface

- **10/10 novos** (`test_sinapi_extras`) + suíte do pacote 56 testes:
  55 OK + **1 falha intermitente pré-existente** registrada em
  `evidencia-testes.txt` (fixture ZIP cruza o segundo entre
  ingestões; isolado passa aqui e no pacote anterior — flake de
  fixture, não desta rodada). Regressões sinapi-elementos **15/15**,
  sprint100 **22/22**, sprint100b **20/20**.
- **Staging local smoke OK** (loopback efêmero): healthz/readyz 200,
  cobrança off, hash da UI confere, traversal 404. **LetsCloud
  remota não tocada.**
- **Interface congelada**: screenshot 1440×900 erros/rede/overflow=0,
  conferida visualmente; SHA-256 idêntico:
  `843f17724f7d3ca935b56461004cf1690e5fa8a27e097b019ca046658f35156d`.
  A tela ainda diz "sem base SINAPI" — corrigir só ao descongelar.

## Marketing (regra pétrea: atualizar ao avançar)

`MARKETING-ATUALIZACAO-27DEZ.md`: claim só do comprovado (extras
oficiais como referência sem redistribuir preço), legenda rascunho e
lista do que não dizer. **Nada publicado.**

## Concorrentes — onde cada um ainda ganha

Valores relatados pelo dono (27/12; não reverificados nesta rodada).

| Concorrente | Ganha em | Aurion responde |
|---|---|---|
| AltoQi (~R$ 10.704/ano) | base de custos própria, orçamento pronto | SINAPI oficial 27 UFs + ciclo mensal auditável + extras Caixa (analítico/CR/%MO/manutenções); falta RT confirmar |
| Revit (~R$ 10.735/ano) | autoria BIM, famílias | modelo federado 17 módulos; famílias/assets = falta |
| Archicad (~R$ 8.205–9.652/ano) | autoria/render/biblioteca | render gratuito próprio; assets = falta |

Diferencial sustentado: o RT julga o vínculo com a estrutura oficial
da composição, a aferição, a origem CR por UF e o %MO do regime —
sem a tabela de preços ser redistribuída e sem ausência virar zero.

## Rota de delegação / descartado

Skills da casa: programação-desenvolvimento → segurança-software →
SINAPI extrator mensal → no-ai-slop no texto; marketing só rascunho.
Código de produto = Muse direto local (CPU, stdlib); pool gratuito e
Colab não usados, saldo intacto. Descartado: aba "Analítico com
Custo", baixar cadernos técnicos, scraping, auto-confirmar, preço de
outra UF, redistribuir tabela, tocar UI, instalar cron, bind fora de
loopback, deploy remoto, Asaas live, publicar/contatar.

## Falta / próximos passos (dono/RT)

1. **RT**: preencher a fila P1→P4 e importar com `aplicar=1`;
   cobertura sai de 0/147 só aí. Declarar UF e regime. Os extras
   desta rodada apoiam esse julgamento, não o substituem.
2. **Dono**: base 12/2026 quando sair (diff/prévia + extras mostram
   a virada); aprovar (ou não) cron dias 10/13/16 e deploy staging
   LetsCloud; merge ao produto + CI verde lido; **PR #2 só com o
   dono**. Corrigir o flake de fixture do teste HTTP no merge.
3. Ao descongelar: corrigir "sem base SINAPI" e ligar UI à API
   (virada + extras sobre estas rotas).
4. Gateway/NF/chave no cofre/termos com advogado/conta PJ (Asaas por
   último); produção/TLS/domínio com aprovação.
5. Corpus Minerva licenciado, assets/catálogos, BlenderBIM externo;
   RT assinando 0/21; primeiro cliente.

Regeneração: `python3 aplicar.py && python3 -m unittest discover -s
tests && node gerar_screenshots.mjs && python3 staging_smoke.py`

## Push/commit (regra pétrea)

Branch `sinapi-extras-caixa-27dez` em diaseng/aurion-bim, arquivos
texto em `docs/sinapi-extras-caixa-27dez/` (sem PNG/SQLite/ZIP da
base), commit lido de volta — ver registro ao fim da rodada no
relatório ao pai. PR #2 não tocado; nenhum merge feito.
