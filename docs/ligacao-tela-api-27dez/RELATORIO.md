# Aurion BIM — ligação tela→API completa (27/12/2026, interface descongelada 21h20)

## Feito

- **Registro único extensível** (`registro_ferramentas.py`), gerado do
  `INVENTARIO-FERRAMENTAS.json` completo: **143 ferramentas** =
  47 candidatos de engenharia reversa limpa (OA/AltoQi itens 1–8 +
  Jupiter + Netuno; Edificius E1–E10; Pool Studio; Realtime lagos e
  exterior; Rhino+Lands; Landmark; Civil 3D; SketchUp; VizTerra;
  Arcadium; Promob; Hellomob; mCalcLSF; Vertex; FRAMECAD; Strucsoft;
  Be.Smart; SEMA; cadwork; Dietrich's; hsbcad; MiTek; ArchiFrame;
  Chief residencial e exterior; Medeek; Plan7; Wood Planner; DeckBuild)
  + **96 pacotes dos sprints** (noites/rodadas 58–78, lacunas, SINAPI
  XLS e afins, sondagem, perfil BDI/RT, leis municipais, norte Apolo,
  famílias, visibilidade, paginação F1–F5, demais pacotes 27dez).
- **134 ligáveis** executando o kernel real do pacote (import dinâmico,
  adaptador parametrizado ou função de prova do próprio kernel; nenhum
  resultado hardcoded, nenhum botão falso). Kernel compartilhado entre
  candidatos nomeado na matriz. **9 sem_kernel** (pesquisa/fila/demo:
  concorrentes-lagos-praias, concorrentes-steel-wood-frame,
  critica-externa, demo-salto, fila-edificius, fila-promob-hellomob,
  kitnets-teste, telas-modulos-complementares, teste-predio-clube-sp)
  listadas com bloqueio nomeado e HTTP 409 ao executar. **0 bloqueados
  com kernel.**
- **API stdlib** (`servidor.py`, mesma origem, loopback, fail-closed
  `ALLOW_REAL_DATA=0`/`BILLING=off`, CSP sem unsafe-inline):
  `GET /api/ferramentas`, `GET /api/ferramentas/{id}`,
  `POST /api/ferramentas/{id}/executar`, `GET /api/info`,
  `GET /healthz|/readyz`, `GET /api/visibilidade`,
  checkout 503 nomeando gates (Asaas desligado).
  `/api/info` corrige o rótulo antigo: SINAPI fonte CAIXA/IBGE 11/2026,
  UF MG, data-base 2026-11, regime sem_desoneracao, base ingerida,
  seleção Muse 54/147 em quarentena, confirmado RT 0/147, preço por UF.
- **Interface profissional grafite/aço** (`index.html`+`app.js`+`app.css`,
  base Tela A + conteúdo Tela B): abas dos **17 módulos** (nenhum vazio),
  lista de ferramentas por módulo com busca, viewport limpa do lote
  Lavras 10×20, painel executar com campos numéricos + JSON editável,
  resultado real renderizado (tabela + JSON), premissas/ausências/selo,
  **visibilidade por disciplina funcionando** a partir da matriz real da
  API (sólido só da disciplina, alvenaria fantasma α=0,18, base 2D
  α=0,35; ocultar nunca apaga). Sem bastidores, sem percentual interno
  (títulos limpos), sem cara de teste.
- **Testes E2E** (`tests/test_ligacao.py`, 8/8): servidor real, execução
  de **cada** ferramenta via HTTP conferindo resultado não-vazio (ou 409
  nomeado), entrada editável mudando resultado/hash, recusa do kernel
  sem clamp (422), visibilidade, SINAPI, checkout fail-closed.
- **Matriz** `MATRIZ-LIGACAO.md/json` (143 linhas): origem
  sprint/concorrente → ferramenta → tela/módulo → API → teste, com
  status de execução de cada linha.
- **Screenshots** headless Playwright 1440×900 dos 17 módulos em
  `screenshots/`, cada um após executar a primeira ferramenta ligável do
  módulo; conferidos visualmente (Vesta/Jupiter/Saturno/Vulcano + grade
  completa): sem erro de página, sem rede fora da origem, sem overflow.
- **Smoke local**: servidor em 127.0.0.1:8081, `/healthz` ok,
  `/api/info` e `/api/ferramentas` respondendo.
- **Marketing atualizado** em `campanha-early-adopters-27dez-v2`
  (`ATUALIZACAO-27DEZ-LIGACAO-TELA-API.md` + linha no plano); ofertas e
  estreias inalteradas, nada publicado/contatado/gasto, Asaas off.

## Falta / bloqueios nomeados

- **Deploy no staging privado**: não executado nesta rodada — bloqueio
  nomeado: o pacote de staging atual serve só a tela estática; trocar
  pelo servidor+registro exige empacotar os kernels dos 96 pacotes (ou
  subconjunto canônico) e acesso verificado à instância privada, passo
  separado sem gasto/produção pública. Smoke local provado.
- **Demo refeita** num projeto só sobre a tela ligada: etapa seguinte
  (ordem do dono), não nesta entrega.
- Merges/CI/PR #2 (intocado), produção TLS/domínio, catálogo RT:
  RT 0/21, SINAPI confirmado 0/147, selo prefeitura NÃO APROVADO,
  zero cliente, gateway/NF/termos/PJ — Asaas por último, desligado.
- mCalcLSF e flora-exterior: testes em script de asserts (0 `def test_*`
  coletáveis), nomeado nas ausências da ferramenta; executam de verdade.

## Concorrentes

Cobertura de engenharia reversa limpa completa na tela: os 47 candidatos
acima aparecem como ferramenta própria no módulo destino, executando o
kernel Aurion correspondente (compartilhado nomeado onde é o caso:
SketchUp/VizTerra/Arcadium, Strucsoft/Be.Smart, cadwork/Dietrich's/
hsbcad, Chief/Medeek/Plan7/Wood Planner, DeckBuild/Realtime/Chief
exterior, Rhino+Lands, Hellomob+CorteCloud). Nenhum texto/tela de
concorrente copiado.

## Percentual honesto

Antes: ~98,69% (falta ~1,31%), com a ligação tela→API como maior falta.
Agora: **~99,04% (falta ~0,96%)** — a ligação fecha a maior falta
(134/143 ferramentas executando na tela; 9 sem kernel são pesquisa, fora
do denominador funcional), sem inflar: o restante é deploy staging,
demo refeita, merges/CI, RT/SINAPI confirmado, selo oficial, produção
e cliente. Contagem: **ligado 134 · sem_kernel 9 · bloqueado 0**.

Selo RT vazio, prefeitura NÃO APROVADO, SINAPI sempre por estado.
Software é ferramenta; veredito é do profissional habilitado.
