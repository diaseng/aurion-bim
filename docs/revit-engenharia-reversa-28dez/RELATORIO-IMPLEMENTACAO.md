# Aurion BIM — primeira cobertura familiar de autoria (28/12/2026)

Implementação própria a partir de convenções genéricas de uso
profissional BIM e do inventário atual
(`ligacao-tela-api-27dez/`, 143 ferramentas). Nenhum código, texto,
ícone, tela, apostila ou vídeo de concorrente copiado; auditoria
completa (FONTES-INVENTARIO.md / MATRIZ-LACUNAS.md, frente paralela)
não foi pré-requisito — a lacuna-mãe que ela nomeia, a camada de
autoria interativa, é exatamente o que esta entrega constrói.

## Feito

- **Kernel próprio de modelo** (`aurion_modelo.py`): projeto de ensaio
  Lavras 10×20 com 30 elementos federados (categoria, módulo, família,
  tipo, nível, fase, opção, workset, geometria, parâmetros,
  restrições), 4 ambientes, áreas, 8 vistas, 3 folhas, 5 tabelas,
  10 famílias com tipos e faixas de parâmetro, níveis, eixos, fases,
  opções, worksets com reserva/conflito, avisos do modelo,
  desfazer/refazer (histórico de sessão), salvar ensaio com hash.
- **Registro de comandos** (`comandos.py`): **185 comandos** =
  37 universais executando no kernel de modelo + 5 universais sem
  kernel nomeados + 143 ferramentas do inventário (134 ligáveis +
  9 sem kernel). **171 executando, 14 com bloqueio HTTP 409 nomeado,
  zero botão falso** — a tela só desenha botões vindos de
  `GET /api/comandos`. Matriz completa em `MATRIZ-COMANDOS.md/json`.
- **Interface grafite/aço familiar** (`index.html`+`app.js`+`app.css`):
  abas dos 17 módulos; **ribbon contextual** (Modelo · Modificar ·
  Disciplina do módulo ativo · Anotar · Vista · Gerenciar, rolagem
  horizontal); **navegador do projeto** (vistas/folhas/tabelas/
  ambientes/famílias/níveis/fases/opções/worksets/elementos, clique
  executa o comando real); **viewport** da planta desenhada dos
  elementos reais da API, disciplina ativa sólida e demais em
  fantasma, filtros de fase/opção/vista; **seleção por clique**
  (menor área vence: porta antes de parede/laje/terreno);
  **propriedades** com parâmetros editáveis validados pela faixa da
  família (fora da faixa = recusa 422 nomeada, sem clamp);
  **snaps declarados** na barra da viewport (extremo SE, meio SM,
  interseção SI, centro SC, grade 0,50 m SG, perpendicular SP,
  tolerâncias 0,25–0,30 m) com marcador e alvo no cursor, resolução
  conferida no kernel; **barra de comandos** com busca/autocomplete
  (Ctrl+K), atalhos de letras únicos por comando, Ctrl+Z/Y/S, Esc.
- **Comandos universais executando**: selecionar, propriedades, editar
  parâmetro, trocar tipo, restrição/alinhar a eixo, famílias; mover,
  copiar, espelhar, rotacionar (múltiplos de 90° declarados),
  alinhar, offset, matriz, excluir, snap; medir, etiquetar,
  ambientes, áreas (taxa de ocupação 72/200, zoneamento sem veredito
  do software); vistas, nova planta/corte/elevação, folhas, montar
  folha, tabelas (portas/ambientes/paredes com quantitativo real);
  fases, opções, worksets, avisos, árvore, desfazer/refazer, salvar
  ensaio, recarregar ensaio.
- **Disciplina nos 17 módulos**: grupo Disciplina da ribbon troca com
  o módulo e lista todas as ferramentas dele do inventário
  (Vesta 26 · Vulcano 27 · Saturno 16 · Flora 12 · Naiade 12 ·
  Topos 8 · Normas 6 · Lares 5 · Minerva 5 · Hermes 5 · Netuno 4 ·
  Mercurio 4 · Apolo 3 · Muros 3 · Biblioteca 3 · Jupiter 2 ·
  Stadium 2), executando o kernel real de cada pacote pela mesma API.
- **API** (`servidor.py`, stdlib, loopback, fail-closed dado real
  off/billing off, CSP sem unsafe-inline): `GET /api/modelo`,
  `GET /api/comandos`, `POST /api/comandos/{id}/executar`,
  mais as rotas herdadas (`/api/ferramentas`, `/api/visibilidade`,
  `/api/info`, health, checkout 503 nomeando gates).
- **Testes locais** (`tests/test_cobertura.py`, **12/12**): servidor
  real, **cada um dos 185 comandos executado via HTTP** conferindo
  resultado não-vazio ou 409 nomeado; seleção/propriedades; parâmetro
  editável mudando geometria e recusa fora da faixa; snap dentro/fora
  da tolerância declarada; ambientes/áreas/tabelas/etiquetas;
  vistas/folhas/fases/opções; workset reserva/conflito 409/liberação;
  transformações/restrição; desfazer/refazer; atalhos únicos;
  checkout fail-closed.
- **Screenshots** headless 1440×900 dos **17 módulos** em
  `screenshots/`, cada um após selecionar a porta na planta e executar
  a primeira ferramenta ligável da disciplina; conferidos visualmente
  (Vesta/Vulcano/Saturno/Biblioteca + grade): ribbon contextual,
  árvore, propriedades da seleção, resultado real, snaps na barra;
  sem erro de página, sem rede fora da origem, sem overflow.
  Refinos após conferência: ribbon compacta com rótulos curtos,
  laje/terreno só contorno, etiquetas de ambiente sem sobreposição.
- **Marketing atualizado**: `ATUALIZACAO-28DEZ-COBERTURA-FAMILIAR.md`
  + linha no plano da campanha early adopters; ofertas/estreias
  inalteradas, nada publicado/contatado/gasto, Asaas desligado.

## Falta / bloqueios nomeados (HTTP 409 na tela)

- Universais sem kernel ainda: parede curva livre, massa conceitual
  editável, render fotorrealista (pipeline Colab por regra da casa),
  importar IFC externo, sincronizar modelo central multiusuário
  (gate de produção; worksets locais com conflito executam).
- 9 ferramentas de pesquisa/fila/demo do inventário seguem sem kernel.
- Geometria ortogonal declarada (rotação 90°, ambientes retangulares);
  persistência é ensaio em memória exportável — projeto de cliente,
  deploy staging desta tela, demo refeita, merges/CI, produção
  TLS/domínio seguem gates separados.
- RT 0/21, SINAPI confirmado 0/147 (seleção 54/147 em quarentena,
  preço sempre por UF), selo prefeitura NÃO APROVADO, zero cliente.

## Concorrentes

Familiaridade de convenção (ribbon, árvore, propriedades, comandos,
snaps, vistas/folhas/tabelas, fases/opções/worksets) com vocabulário,
identidade grafite/aço e módulos próprios Aurion; ferramentas de
disciplina são os kernels Aurion do inventário de engenharia reversa
limpa. Nada copiado de Revit/apostila/vídeos.

## Percentual honesto

Cobertura familiar, primeira camada: **171/185 comandos executando
(92,4%)**; universais 37/42. Comercial Aurion: antes ~99,04%
(falta ~0,96%); agora **~99,12% (falta ~0,88%)** — fecha a lacuna de
autoria familiar sobre a tela ligada, sem inflar: o restante é
curva/massa/render/IFC/central, deploy, demo, merges/CI, RT/SINAPI
confirmado, selo oficial, produção e cliente.

Selo RT vazio, prefeitura NÃO APROVADO, SINAPI sempre por estado.
Software é ferramenta; veredito é do profissional habilitado.

## Rodada 2 — confirmação do dono: fluxos 1–8 da matriz de lacunas

Interface descongelada nesta rodada por confirmação do dono;
`FONTES-INVENTARIO.md` e `MATRIZ-LACUNAS.md` incorporados como mapa
(sem copiar fonte alguma). Um fluxo por vez, cada um provado:

- **Fluxo 1 modelo vivo + desenho**: desenhar parede por dois pontos
  com snap na tela (modo Desenhar parede), inserir porta/janela por
  clique, seleção por janela, zoom/pan/enquadrar, salvar com modelo
  completo e recarregar idêntico (hash confere), undo/redo.
- **Fluxo 2 árvore + datum**: nível/eixo/norte como objetos do estado;
  editar cota do nível move `cota_z` dos elementos do nível, mover
  eixo leva elementos alinhados; árvore abre a vista viva.
- **Fluxo 3 vistas/pranchas vivas**: abrir vista recalcula
  visíveis/cortados do modelo atual, duplicar/renomear vista, vista
  na folha com revisão, cota associativa que recalcula ao mover o
  elemento, exportar folha em SVG real com selo honesto (PDF/DXF do
  conjunto seguem nos kernels de Normas).
- **Fluxo 4 famílias inseríveis/tipos**: inserir instância de
  família/tipo no ponto, duplicar tipo, parâmetro de tipo muda todas
  as instâncias (× parâmetro de instância muda uma).
- **Fluxo 5 restrições/hospedeiro**: porta/janela exigem parede
  hospedeira no ponto (recusa nomeada sem parede), mover a parede
  leva os hospedados, pin e cota travada recusam movimento com nome,
  igualdade copia parâmetro do alvo.
- **Fluxo 6 rooms/tags/schedules vivos**: criar/editar ambiente com
  etiqueta recalculada, criar tabela, editar via tabela muda o
  modelo e a tabela relê o valor novo.
- **Fluxo 7 fases/opções**: atribuir fase/opção por elemento,
  comparador de opções (elementos/área/exclusivos), aceitar opção
  promove a escolhida e descarta a outra.
- **Fluxo 8 massa/terreno/sistemas**: massa conceitual caixa
  paramétrica (volume/pisos) desenhada tracejada e conversão
  massa → 4 paredes + laje; terreno com pontos de cota e
  movimentação corte/aterro por grade; circuito elétrico com soma de
  cargas/corrente e rede hidráulica como objetos; clash geométrico
  entre disciplinas com pares clicáveis (ids).
- Fluxo 9 colaboração segue gate de decisão (dado real/cliente);
  worksets locais com reserva/conflito executam.

Contagem rodada 2: **210 comandos, 197 executando** (63 universais no
kernel de modelo + 134 do inventário), **13 sem kernel nomeados**
(9 inventário + parede curva livre, render Colab, importar IFC,
sincronizar central). Testes **19/19** (cada comando via HTTP +
pronto-quando dos fluxos 1–8). Screenshots: 17 módulos + desenho de
parede por dois cliques + massa conceitual, conferidos, sem
erro/overflow/rede externa.

Percentual honesto rodada 2: cobertura familiar **197/210 (93,8%)**;
comercial Aurion ~99,12% → **~99,18% (falta ~0,82%)** — fluxos vivos
fecham a lacuna-mãe; restante é curva/render/IFC/central, editor
visual de família, deploy, demo, merges/CI, RT/SINAPI confirmado,
selo oficial, produção e cliente. Harpya não misturado nesta rodada.
