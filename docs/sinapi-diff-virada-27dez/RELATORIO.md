# Aurion BIM — diff entre meses SINAPI + prévia de virada (27/12/2026)

Partida relatada pelo pai: **~98,06%**, interface congelada, API de
autoextração executável (10 rotas), base oficial 2026-11, candidatos
103/111, cobertura confirmada **0/147**, RT **0/21**, cron não
instalado, PR #2 do dono, Asaas off. Lacuna fechada nesta rodada: o
ciclo mensal ingeria e revalidava, mas não dizia **o que mudou** entre
um mês e outro nem o impacto previsto na fila RT antes da virada.
Regras cumpridas: interface intacta (hash abaixo), nenhum preço
inventado nem redistribuído, nada publicado/contatado/gasto, push +
marketing ao avançar. Cleber Dias, projetista. Preço: R$ 299/mês.

## % honesto

**+0,02 → ~98,08% do produto, falta ~1,92%** (faixa 97,8–98,3%).
O diff/prévia completa o ciclo mensal auditável (ingerir → comparar →
prever impacto → RT decide), mas o que o mercado compra não se moveu:
**cobertura confirmada 0/147 (0/111), RT 0/21, merge+CI/PR #2
pendente, gateway/NF/chave/termos live 0, produção/TLS 0, corpus
Minerva 0, cliente 0.** Diff sem RT confirmando não precifica obra —
por desenho.

## Entregue — `aurion_sinapi_diff.py` + 3 rotas de leitura

- **`diff_bases(antiga, nova)`** por UF: códigos que entraram/saíram
  (listas nomeadas com teto + total), descrição/unidade/origem de
  preço que mudaram, transições de preço por regime
  (ganhou/perdeu/manteve — ausência nunca vira zero nem −100%),
  movimento em % por regime e por tipo (comparados, subiram/caíram/
  estáveis, mediana/p10/p90, 20 maiores altas/baixas por código),
  %AS que mudou, encargos sociais, localidade e layout fingerprint.
  Tipo de virada rotulado: `mes_novo`, `retificacao_mesmo_mes`,
  `mesmo_arquivo`. **Nenhuma saída leva preço** — só % e estatística.
- **`previa_impacto_fila(fila, nova)`**: dry-run puro do impacto na
  fila RT — confirmados que seriam suspensos (mesmos motivos da
  revalidação real: código sumiu, descrição/unidade mudou, sem preço
  no regime confirmado) e candidatos não confirmados que somem na
  base nova (parcial ou total). Não grava, não suspende, não ativa;
  reconfirmar segue ato do RT.
- **API**: `GET /v1/sinapi/diff`, `GET /v1/sinapi/virada-previa`,
  `GET /v1/sinapi/diff.csv` (relatório interno da virada p/ o RT
  arquivar, sem preço) — papéis viewer/editor/owner, loopback, CLI
  `diff|virada-previa`. Padrão: anterior → ativa; `de`/`para`
  explícitos por chave de versão. Uma versão só: diff recusa 409
  nomeado, prévia declara a ausência de mês anterior.
- **Fail-closed**: UF divergente, mês regredindo, fonte divergente,
  versão desconhecida e UF não ingerida na versão recusam nomeado.
- Bug real achado pelos testes e corrigido: ordenar versões do mesmo
  mês pela chave (hash) invertia retificações — anterior é por ordem
  de ingestão, não pelo hash.

## Prova no arquivo oficial real (`aplicar.py`, dados temporários)

- Ingestão MG do ZIP 2026-11 (sha256 a0cc876c6a20…): 23,13 s,
  cobertura confirmada **0/147**.
- **Auto-diff MG real: zero em tudo** — 15.795 registros, entraram/
  saíram/descrição mudada = 0, 13.081 comparados por regime,
  mediana/p10/p90 = 0,00%, em 0,32 s.
- Prévia da primeira versão: ausência de mês anterior declarada,
  impacto na fila 0 suspensos previstos / 0 candidatos afetados,
  dry-run. Diff com uma versão: recusado 409 nomeado.
- Retificação em fixture sintética rotulada (preço fictício):
  movimento +10,00% nomeado por código, CSV da virada gerado, HTTP
  diff sem token 401, viewer 200 nas 3 rotas, sem preço em corpo
  algum.

## Testes / staging / interface

- **46/46 na rodada** (9 novos de diff/prévia + 37 anteriores) +
  regressões sinapi-elementos **15/15**, sprint100 **22/22**,
  sprint100b **20/20**. `evidencia-testes.txt`.
- **Staging local smoke OK** (loopback efêmero): healthz/readyz 200,
  cobrança off, hash da UI servida confere, traversal 404.
  **LetsCloud remota não tocada.**
- **Interface congelada**: screenshot 1440×900 erros/rede/overflow=0,
  conferida visualmente; SHA-256 idêntico:
  `843f17724f7d3ca935b56461004cf1690e5fa8a27e097b019ca046658f35156d`.
  A tela ainda diz "sem base SINAPI" — desatualizado, não mexido pela
  regra do dono; corrigir ao descongelar.

## Marketing (regra pétrea: atualizar ao avançar)

`MARKETING-ATUALIZACAO-27DEZ.md`: claim só do comprovado (diff entre
meses sem redistribuir preço, prévia de impacto na fila, ausência
nomeada), legenda rascunho e lista do que não dizer. **Nada
publicado**; estreia @aurionbim não tocada.

## Concorrentes — onde cada um ainda ganha

Valores relatados pelo dono (27/12; não reverificados nesta rodada).

| Concorrente | Ganha em | Aurion responde |
|---|---|---|
| AltoQi (~R$ 10.704/ano) | base de custos própria, orçamento pronto | SINAPI oficial 27 UFs + API mensal + diff/prévia de virada auditável; falta RT confirmar |
| Revit (~R$ 10.735/ano) | autoria BIM, famílias | modelo federado 17 módulos; famílias/assets = falta |
| Archicad (~R$ 8.205–9.652/ano) | autoria/render/biblioteca | render gratuito próprio; assets = falta |

Diferencial sustentado: na virada de mês o RT vê antes o que entrou,
saiu, mudou de descrição e quanto o preço se moveu em % — e quais
vínculos confirmados seriam suspensos — sem a tabela oficial ser
redistribuída e sem ausência virar zero.

## Rota de delegação / descartado

Skills da casa: programação-desenvolvimento → segurança-software →
SINAPI extrator mensal → no-ai-slop no texto; marketing só rascunho.
Código de produto = Muse direto local (CPU, stdlib); pool gratuito e
Colab não usados, saldo intacto. Descartado: baixar base nova,
scraping, auto-confirmar, desempatar por preço, emprestar preço de
outra UF, redistribuir tabela (diff sai sem preço), tocar UI,
instalar cron, bind fora de loopback, deploy remoto, Asaas live,
publicar/contatar.

## Falta / próximos passos (dono/RT)

1. **RT**: preencher a fila P1→P4 e importar com `aplicar=1`;
   cobertura sai de 0/111 só aí. Declarar UF e regime.
2. **Dono**: quando a base 12/2026 sair, baixar o ZIP oficial e
   ingerir — o diff/prévia desta rodada mostra a virada real;
   aprovar (ou não) cron dias 10/13/16 e deploy staging LetsCloud;
   merge ao produto + CI verde lido; **PR #2 só com o dono**.
3. Ao descongelar: corrigir "sem base SINAPI" e ligar UI à API
   (incluindo tela de virada sobre estas rotas).
4. Gateway/NF/chave no cofre/termos com advogado/conta PJ (Asaas por
   último); produção/TLS/domínio com aprovação.
5. Corpus Minerva licenciado, assets/catálogos, BlenderBIM externo;
   RT assinando 0/21; primeiro cliente.

Regeneração: `python3 aplicar.py && python3 -m unittest discover -s
tests && node gerar_screenshots.mjs && python3 staging_smoke.py`

## Push/commit (regra pétrea)

Branch `sinapi-diff-virada-27dez` em diaseng/aurion-bim, arquivos
texto em `docs/sinapi-diff-virada-27dez/` (sem PNG/SQLite/ZIP da
base), commit lido de volta — ver registro ao fim da rodada no
relatório ao pai. PR #2 não tocado; nenhum merge feito.
