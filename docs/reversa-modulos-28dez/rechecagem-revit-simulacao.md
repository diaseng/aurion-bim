# Rechecagem Revit clean-room × Aurion — preparar simulação completa da noite: prédio-clube (28/12/2026)

Engenharia reversa **limpa**: só convenções genéricas de modelador BIM paramétrico
(o que qualquer profissional espera), descritas com vocabulário próprio do Aurion.
Nenhum texto, ícone, layout, nome de comando, estrutura de menus ou família de
concorrente foi copiado. Marcas citadas apenas de forma descritiva.

Fontes desta checagem (lidas, nada reproduzido):

- `projeto-completo-rufos-calhas-28dez/` — código auditado linha a linha
  (`aurion_modelo.py` 1.493 linhas, `comandos.py`, `app.js` 497 linhas,
  `index.html`, `aurion_extensao.py`), `RELATORIO.md`,
  `RELATORIO-IMPLEMENTACAO.md`, `MATRIZ-COMANDOS.json/md`, `MATRIZ-LACUNAS.md`,
  `FONTES-INVENTARIO.md` (apostila + playlist já inventariadas em clean-room).
- `teste-predio-clube-sp-27dez/RELATORIO.md` — programa do clube usado no roteiro.
- Página pública de features do concorrente (consulta 28/12/2026) só para
  confirmar o conjunto genérico de capacidades: componentes paramétricos,
  interoperabilidade IFC/CAD, folhas/revisões, colaboração em modelo central,
  anotação/tags/cotas, tabelas, visibilidade, fases, toolsets multidisciplinares.

Prova executada nesta checagem: `python3 -m unittest discover -s tests` na pasta
dos 213 comandos → **21 testes, OK**. Contagem conferida importando o registro:
**213 comandos, todos com estado `ligavel`**.

Software é ferramenta; veredito é do profissional habilitado. Selo RT vazio
0/21, prefeitura NÃO APROVADO, SINAPI sempre pela UF do projeto.

---

## 1. Veredito honesto em uma página

**213/213 executando é verdade como execução HTTP; não é paridade com um
modelador BIM completo.** A contagem mistura três profundidades diferentes:

| Camada | Qtd | O que realmente é |
|---|---:|---|
| Universais de modelo (`kernel-modelo`) | 70 | Kernel próprio vivo: selecionar, desenhar parede, inserir família, propriedades tipo×instância, transformar, snaps, vistas/folhas/tabelas/tags, fases/opções/worksets, massa/terreno/sistemas/clash, rufos/calhas, projeto completo. Geometria = **retângulo alinhado aos eixos** (x, y, largura, profundidade) + parâmetros. |
| Ferramentas de disciplina (`inventario-27dez`) | 134 | Kernels de cálculo reais dos 17 módulos, mas executam sobre **entrada de ensaio em JSON** e devolvem **resultado em JSON**. Não leem o modelo desenhado na tela nem escrevem elementos de volta nele. |
| Auditoria de pacote | 9 | Pacotes de pesquisa/fila/demo sem kernel de ferramenta: o comando devolve a **auditoria executável do pacote**, não a ferramenta. Inclui justamente `ferr.pkg.teste-predio-clube-sp-27dez`. |

Leitura correta para a noite: o Aurion de hoje é **modelador 2D paramétrico de
ensaio (um pavimento legível por vez) + 134 calculadoras de disciplina
federadas por JSON + documentação esquemática**. Isso **simula** o prédio-clube
ponta a ponta como ensaio guiado (roteiro na seção 4), mas ainda não é
"desenhar o clube de 3 pavimentos + subsolo + rooftop num modelo único 3D e
emitir o conjunto" no sentido da convenção genérica.

O que já está à frente da convenção e deve ser mantido: premissa com
fonte/data e recusa nomeada sem clamp; SINAPI por UF com quarentena e sem
média entre estados; selo de estado honesto na tela; rufos/calhas como sistema
inteiro num comando (a convenção trata calha por aresta e rufo como repetição
manual); kernels brasileiros (zoneamento, paginação de alvenaria, steel/wood
com saída de fábrica).

---

## 2. Matriz por área pedida

Legenda: **● coberto** (funciona na tela sobre o modelo) · **◐ parcial**
(kernel/ensaio, sem autoria completa ou sem voltar ao modelo) · **○ falta** ·
**⛔ gate** (decisão/dado/RT, não é só código).

### 2.1 Interface e navegação

| Convenção genérica | Estado | Evidência Aurion | Lacuna real |
|---|---|---|---|
| Comandos agrupados por disciplina/tarefa, faixa contextual | ● | Abas dos 17 módulos + ribbon Modelo/Modificar/Disciplina/Anotar/Vista/Gerenciar, só botões vindos de `GET /api/comandos` | Grupo Disciplina lista rótulos do inventário (nomes de pacotes/candidatos), não comandos de modelagem da disciplina |
| Árvore do projeto (vistas/folhas/tabelas/ambientes/famílias/níveis/fases/opções/worksets) | ● | Navegador à esquerda, clique executa comando real | Árvore de níveis mostra os 3 níveis fixos da semente, não os criados depois (`arvore_projeto` usa a constante, não o estado) |
| Propriedades do selecionado, tipo × instância | ● | Clique seleciona (menor área vence), painel edita parâmetro com faixa validada e recusa 422 nomeada | Só parâmetros numéricos escalares; sem material, sem fórmula, sem parâmetro de texto/enum |
| Seleção clique/janela, filtro, snaps declarados | ●/◐ | Janela, snaps extremo/meio/interseção/centro/grade/perpendicular com tolerância declarada e marcador | Sem seleção múltipla por gesto na tela, sem ciclo de candidatos sobrepostos, sem cotas temporárias ao selecionar |
| Zoom/pan/enquadrar, barra de comandos, atalhos, desfazer/refazer | ● | Roda do mouse, arrastar com botão do meio/direito, Ctrl+K/Z/Y/S, atalhos de letras únicos | Atalhos fixos (não remapeáveis), sem acesso rápido personalizável, sem repetir último comando |
| Opções da ferramenta ativa tipadas | ◐ | Campos escalares gerados + JSON editável ao lado | Entrada complexa continua JSON cru; usuário de clube precisa editar JSON (ver roteiro) |
| Múltiplas vistas abertas, vista 3D navegável (órbita/caixa de corte) | ○ | Uma viewport 2D (planta) | Sem 3D na tela, sem corte/elevação desenhados, sem vistas lado a lado |
| Ocultar/isolar/revelar por elemento/categoria na vista | ◐ | Fantasma por disciplina + filtro fase/opção | Sem isolar seleção, sem ocultar elemento, sem subjacência de outro pavimento |
| Template de projeto, novo/abrir/salvar arquivo do usuário | ◐/⛔ | Salvar/recarregar ensaio em memória com hash idêntico | Sem projeto novo em branco, sem template, sem download/upload de arquivo na tela, sem autossave/backup; dado real é gate |

### 2.2 Famílias paramétricas

| Convenção genérica | Estado | Evidência Aurion | Lacuna real |
|---|---|---|---|
| Categoria → família → tipo → instância | ● | 10 famílias próprias com tipos e faixas; duplicar tipo; parâmetro de tipo muda todas as instâncias; trocar tipo propaga largura | Catálogo de tela é pequeno (parede, porta, janela, pilar, viga, luminária, quadro, vaso, árvore, bancada) |
| Inserir instância no ponto, hospedeiro vivo | ●/◐ | Porta/janela exigem parede contendo o ponto (recusa nomeada), mover parede leva hospedados | Inserção sempre no nível térreo (sem parâmetro de nível), sem rotação de inserção, sem arrastar da biblioteca |
| Famílias de sistema em camadas (parede/piso/forro/telhado com montagem e material) | ◐ | Parede tem espessura/altura; kernels de paginação/prancha calculam camadas fora da tela | Sem editor de montagem em camadas na tela; piso/forro/telhado/escada/guarda-corpo/cortina não são objetos desenháveis |
| Editor visual de família (geometria + parâmetros + fórmulas + restrições) | ○ | Família nasce em código; Biblioteca/E10 tem catálogo com proveniência via kernel | **Lacuna nomeada já no relatório**: editor visual de família não existe |
| Parâmetro compartilhado p/ tag/tabela, fórmula entre parâmetros, material com hachura/aparência | ○/◐ | Parâmetro aparece na tabela por categoria | Sem fórmula declarativa, sem parâmetro compartilhado, sem biblioteca de materiais ligada ao elemento |
| Famílias do programa clube (piscina, quadra, vestiário, vaga, arquibancada, rampa, elevador) | ○ na tela | Existem como elementos da semente (piscina/deck/quadra mini/muro) e como kernels Naiade/Stadium/Muros | Não são famílias inseríveis/paramétricas na tela; clube entra por JSON/kernel, não por inserção |

### 2.3 Vistas, folhas, tabelas, tags

| Convenção genérica | Estado | Evidência Aurion | Lacuna real |
|---|---|---|---|
| Planta/corte/elevação/3D como vistas do mesmo modelo | ◐ | Vistas são objetos (criar/duplicar/renomear); abrir vista recalcula ids visíveis (planta por nível, corte por plano y) | **A viewport não desenha a vista aberta**: desenha sempre a planta completa, todos os níveis sobrepostos; elevação/3D listam todos os elementos; seletor de vista na tela não está ligado ao desenho |
| Escala, faixa de vista, template de vista, detalhe | ◐ | Escala é texto da vista (1:50) | Sem faixa de corte, profundidade, template reutilizável, vista de detalhe desenhada |
| Folha com vistas posicionadas, selo, lista, revisão | ◐ | Montar folha, adicionar vista (revisão da folha incrementa), exportar SVG real com selo honesto | SVG desenha **todos os elementos do modelo** em retângulos, ignorando quais vistas estão na folha, escala e posição; sem nuvem de revisão, sem viewport arrastável |
| Tabela viva por categoria, editar célula muda o modelo | ●/◐ | Portas/ambientes/paredes com quantitativo real; editar via tabela muda o elemento e relê | Sem escolha de campos, filtro, agrupar/classificar, fórmula, total formatado, levantamento de material por camada ligado à tela |
| Tag que lê parâmetro, numeração ligada à tabela | ◐ | Etiquetar gera texto `id · família tipo` + etiqueta de ambiente com área | Tag não é objeto persistente posicionado na vista/folha; sem tipo de tag editável, sem chamada (leader) |
| Ambiente com nome/número/área/perímetro automáticos | ◐ | Criar/editar ambiente retangular, área/perímetro/etiqueta recalculam | Ambiente é retângulo declarado (sempre térreo), não detecta contorno das paredes; sem área bruta/líquida por pavimento do clube |

### 2.4 Fases, opções, worksets

| Convenção genérica | Estado | Evidência Aurion | Lacuna real |
|---|---|---|---|
| Fases existente/novo/demolir com filtro por vista | ◐ | Fase por elemento, atribuir fase, filtro fase na viewport, tabela exclui demolição | Uma fase só por elemento (sem fase de criação × demolição), filtro não é salvo por vista, sem fases nomeadas pelo usuário |
| Opções de projeto A/B no mesmo modelo, comparar e aceitar | ●/◐ | Opção por elemento, comparador (elementos/área/exclusivos), aceitar promove e descarta a outra | Um conjunto global A/B (sem conjuntos por área — ex.: salão × quadra independentes); comparador sem custo; aceitar apaga a outra opção (só desfazer salva) |
| Worksets com reserva/conflito | ● em ensaio | Reservar/liberar com conflito 409 nomeado para segundo dono | Reserva é do conjunto inteiro, em memória de um servidor; sem empréstimo por elemento, sem descarregar conjunto p/ desempenho |

### 2.5 Colaboração

| Convenção genérica | Estado | Evidência Aurion | Lacuna real |
|---|---|---|---|
| Modelo central, sincronizar, conflito por revisão | ◐ | Central local de ensaio com hash/revisão e recusa se a base diverge | Sem usuários/autenticação, sem cópia local por pessoa, sem histórico quem-mudou-o-quê |
| Vínculos externos (outra disciplina/CAD) com recarga, copiar/monitorar datum | ◐ | Importar IFC subset insere candidatos; kernels federados/BCF existem no inventário | Sem vínculo vivo na tela, sem recarga, sem monitoramento de nível/eixo entre modelos |
| Comentários/tópicos ancorados no elemento (BCF) | ◐ | Tópicos BCF e clash via kernel Mercurio | Sem tópico clicável ancorado no elemento da viewport |
| Colaboração de produção com dado de cliente | ⛔ | Fail-closed declarado | Gate de decisão separado (dado real/cliente/billing), não é só código |

### 2.6 Anotação

| Convenção genérica | Estado | Evidência Aurion | Lacuna real |
|---|---|---|---|
| Medir, cota associativa | ◐ | Medir devolve distância/dx/dy/ângulo; cota entre dois elementos recalcula ao mover | Cota só mede diferença de x entre origens; sem cota alinhada/linear completa, angular, radial, de nível, símbolo de inclinação |
| Texto, chamada, legenda, detalhe 2D/hachura sobre a vista | ○/◐ | Detalhe rufos/calhas gera SVG próprio (DET-COB-01) | Sem anotar texto/chamada/legenda na vista do usuário, sem região de detalhe desenhada |
| Avisos do modelo | ● | Hospedeiro ausente, parâmetro fora da faixa, demolição pendente, workset reservado | Sem duplicado/sobreposição/ambiente aberto; aviso não seleciona o elemento ao clicar |

### 2.7 Exportação e interoperabilidade

| Convenção genérica | Estado | Evidência Aurion | Lacuna real |
|---|---|---|---|
| Folha em PDF/DXF/SVG do conjunto do usuário | ◐ | SVG da folha + kernels Normas de conjunto PDF/DXF/prancha sobre ensaio | PDF/DXF **da vista/folha que o usuário montou** não sai da tela; SVG é esquemático (retângulos + ids) |
| IFC importar/exportar, BCF | ◐ | Importar IFC: parser STEP próprio (subset), entidades contadas, candidatos inseridos como retângulos; exportação/BCF nos kernels do inventário | Sem exportar IFC do modelo vivo da tela, sem matriz de round-trip por categoria com perda declarada, geometria importada não é a geometria real |
| Planilha de quantitativo/orçamento | ●/◐ | Saturno/E8 e XLS de auditoria SINAPI via kernel | Tabela da tela não exporta CSV/XLSX direto |
| Imagem/render da vista | ◐ | Render devolve pacote Colab com hash do modelo, sem fingir imagem | Render não executado na tela (regra da casa: Colab); sem região de teste, sem câmera salva na vista |
| Imprimir com configuração salva, conjuntos por fase de entrega | ○ | — | Sem diálogo/conjunto de emissão (preliminar/executivo/aprovação) na tela |

### 2.8 Ferramentas/features de disciplina (o que o clube exige)

| Frente | Estado | Evidência | Lacuna real p/ o clube |
|---|---|---|---|
| Arquitetura (Vesta/Lares) | ◐ | Parede/porta/janela desenháveis; paginação, áreas, luz/ventilação por kernel | Escada/rampa/elevador, forro, telhado por perímetro, cortina, guarda-corpo, marcenaria arrastável: só kernel/JSON |
| Estrutura (Vulcano) | ◐ | Pilar/viga/laje/fundação na semente; cálculo forte (pórtico, 2ª ordem, steel/wood, fábrica) por kernel | Lançar grelha/pilar/viga do clube na tela e ver analítico sobre o modelo: não; eixos só verticais (x), sem eixos horizontais |
| Elétrica (Jupiter) / Hidráulica (Netuno) | ◐ | Sistema vivo mínimo: circuito soma cargas/corrente, rede lista pontos; dimensionamento por kernel | Traçar eletroduto/tubo com declividade na tela, quadro/unifilar a partir do modelo desenhado: não |
| Massa/terreno (Topos/Flora/Naiade/Stadium/Muros) | ◐ | Massa caixa → 4 paredes + laje; terreno por pontos com corte/aterro por grade; piscina/quadra/deck na semente | Massa só caixa ortogonal; terreno sem TIN desenhável; contorno de piscina/quadra não desenhável; grade de corte/aterro fixa no lote 200 m² |
| Solar/render (Apolo) | ◐ | Norte verdadeiro, FV, aberturas por kernel; painel FV na semente | Estudo de sombra sobre o modelo desenhado e render da vista: não na tela |
| Orçamento (Saturno) | ◐ | Quantitativo da tabela + SINAPI por UF com quarentena via kernel | Orçar ao editar o elemento desenhado (tabela → SINAPI → total) num gesto só: não; confirmado RT 0/147 ⛔ |
| IA/cliente (Minerva/Hermes) | ◐/⛔ | Visibilidade por disciplina; conta/intake em ensaio | Assistente sobre a seleção e conta real: gate/ensaio |

---

## 3. Lacunas reais priorizadas para a noite do prédio-clube

O clube do teste de 27/12 é placa premissa 20,00 × 17,65 m, 3 pavimentos
(1.059 m²) + subsolo de 15 vagas + rooftop. Contra isso, em ordem de impacto:

**P0 — sem isto a simulação trava ou mente na tela**

1. **Viewport sem filtro de nível/vista e grade fixa 10×20.** O desenho ignora
   o seletor de vista e sobrepõe todos os níveis; grade, norte e barra de
   escala são fixos no lote Lavras. Subsolo + térreo + aquático + esporte +
   rooftop viram uma sopa de retângulos. É a lacuna nº 1 da noite.
2. **Semente é a casa Lavras 10×20, sem template/projeto novo e sem importar o
   programa clube.** Não há "novo projeto clube" nem carga dos 59 elementos do
   teste de 27/12 na tela; começar do zero exige JSON comando a comando.
3. **Elemento novo nasce sempre no térreo.** Desenhar parede, inserir família e
   criar ambiente não aceitam nível; ambiente é fixo no térreo. Modelar o 1º
   aquático e o 2º esporte como pavimentos próprios não fecha.
4. **Disciplina não lê nem escreve o modelo vivo.** Os 134 kernels calculam
   sobre JSON de ensaio; o resultado não volta como elemento. A "simulação
   completa" é uma sequência guiada de ensaios coerentes, não um modelo único
   que dimensiona a si mesmo. Precisa ser dito assim na demo, sem inflar.
5. **Folha exportada não é a folha montada.** O SVG ignora vistas/escala e
   desenha tudo; PDF/DXF do conjunto do usuário não sai da tela. A entrega da
   noite é esquemática + relatórios de kernel, não conjunto emitível.

**P1 — completa o fluxo profissional**

6. Editor visual de família + famílias do clube inseríveis (piscina, quadra,
   vaga, vestiário, arquibancada, rampa) com tipos e parâmetros.
7. Geometria além do retângulo: parede diagonal/curva desenhada como forma
   (hoje vira caixa envolvente), telhado por perímetro, escada/rampa, forro,
   piso em camadas, guarda-corpo por caminho.
8. Vistas de verdade: corte/elevação/3D desenhados do modelo, faixa de vista,
   template de vista, ocultar/isolar, subjacência, detalhe 2D.
9. Tabelas com campos/filtro/agrupamento/fórmula e material por camada;
   tag persistente na vista; ambiente por contorno de parede.
10. Anotação completa: cotas alinhada/angular/radial/nível/inclinação, texto,
    chamada, legenda, revisão com nuvem.
11. Fases com criação × demolição e filtro salvo por vista; opções em
    conjuntos por área com custo no comparador.
12. Exportar IFC do modelo vivo + round-trip declarado; CSV da tabela;
    download/upload do arquivo do projeto; template do escritório.

**P2 / gates — não prometer na noite**

13. Colaboração de produção (usuários, central real, vínculos, BCF ancorado):
    ensaio local existe; produção é decisão separada. ⛔
14. Render fotorrealista: pacote Colab pronto, execução fora da tela. ◐
15. RT/selo/prefeitura, SINAPI confirmado 0/147, zoneamento/uso do clube,
    AVCB/acessibilidade em loco: fora do software. ⛔

**Preparo mínimo sugerido antes de rodar a simulação** (ordem, sem prazo
inventado): (a) ligar seletor de vista/nível ao desenho e grade dinâmica pelo
tamanho do projeto; (b) aceitar `nivel` em desenhar parede/inserir
família/criar ambiente; (c) semente clube importável (placa, níveis
subsolo/térreo/1º/2º/rooftop, ambientes do programa) ou botão "novo projeto"
com níveis; (d) download/upload do JSON do modelo; (e) SVG da folha respeitar
as vistas da folha. Com (a)–(c) a noite vira modelagem por pavimento; sem
eles, vale o roteiro com contornos da seção 4.

---

## 4. Roteiro do usuário — simulação completa do prédio-clube, todos os módulos

Premissas do ensaio (declaradas, do teste de 27/12): placa 20,00 × 17,65 m
(premissa que fecha 353 m² × 3 = 1.059 m² anunciados), pé-direito 3,20 m,
subsolo 15 vagas e rooftop fora da soma, programa com recepção/salão/café/
administração no térreo, piscinas/vestiários/academia no 1º, quadra reduzida/
ginástica/Pilates/lounge no 2º. Fonte × premissa nunca se mistura; ausência
declarada não vira número.

Como usar a tela hoje: abas = módulos; ribbon = comandos; clique em comando
preenche a entrada de ensaio (edite os campos/JSON); **Executar comando**
roda o kernel real; resultado aparece à direita; viewport desenha o modelo.
⚠ = contorno por lacuna P0/P1. Guarde o hash a cada ato (`ger.salvar`).

### Ato 0 — Abrir e provar o fluxo (5 min de tela)

1. Abrir a interface, módulo **Vesta**. Conferir selos: RT vazio, prefeitura
   NÃO APROVADO, SINAPI MG (trocar a UF no ensaio quando o clube for SP —
   preço sempre da UF do projeto, sem média).
2. Executar `ger.projeto-completo` — resposta "sim, com limites nomeados",
   fluxo terreno→arquitetura→estrutura→elétrica→hidro/pluvial→exterior→
   clash→folhas/tabelas→SINAPI→salvar. É o mapa da noite.
3. `ger.arvore`, `ger.avisos`, `vista.listar` — inventário do que existe.
4. ⚠ Declarar em voz alta o contorno: hoje a viewport é planta única sem
   filtro de pavimento; a simulação roda **um pavimento por vez** (filtros de
   fase/opção + disciplina em fantasma) e os kernels de disciplina recebem os
   números do clube por JSON. Nada disso é escondido.

### Ato 1 — Terreno, norte e implantação (Topos · Apolo · Muros)

5. **Topos**: `modelo.datum` listar; criar níveis do clube via JSON
   (`{"acao":"criar_nivel","id":"N-SUB","nome":"Subsolo","cota_m":-3.2}` e
   idem térreo 0, 1º 3,2, 2º 6,4, rooftop 9,6) e eixos da malha premissa
   5,00 × 4,41 m (`criar_eixo`). ⚠ Eixo só vertical; nível novo não filtra a
   viewport (P0-1/3).
6. `modelo.terreno` editar pontos/plataforma e movimentação — ⚠ grade de
   corte/aterro é do lote de 200 m²; para o clube, usar o kernel Topos de
   disciplina com a área da placa e rotular premissa.
7. Ferramentas Topos de disciplina (zoneamento, DAP/checklist, vias/vagas):
   rodar com o programa clube e registrar ausência: terreno, recuos, TO/CA e
   uso clube em SP são certidão, não software. ⛔
8. **Apolo**: norte verdadeiro e aberturas luz/ventilação por kernel com a
   orientação premissa declarada; painel FV/coletores do rooftop entram como
   premissa (aquecimento solar consta numa das fontes do anúncio).
9. **Muros**: vagas/vias cotadas e fechamentos por kernel — subsolo de 15
   vagas como quantitativo e desenho esquemático, sem prometer geometria de
   rampa que não consta.

### Ato 2 — Massa e arquitetura por pavimento (Vesta · Biblioteca · Lares)

10. `modelo.massa` com a placa do clube (`largura_m:20, profundidade_m:17.65,
    altura_m:9.6`) → volume/pisos; `modelo.massa-elementos` gera perímetro +
    laje. ⚠ Massa é caixa; placa maior que a grade 10×20 pede zoom-out/pan.
11. **Vesta** térreo: desenhar paredes do salão/recepção/café/administração
    com o modo **Desenhar parede** (dois cliques com snap) ou
    `modelo.desenhar-parede` por JSON; inserir portas/janelas pelos modos da
    viewport (hospedeiro exigido, recusa nomeada sem parede).
12. `anot.criar-ambiente` para cada ambiente do programa com área premissa;
    `anot.ambientes` + `anot.areas` conferem soma × placa. ⚠ Ambiente nasce
    no térreo: simular 1º e 2º em rodadas separadas, salvando o JSON de cada
    rodada (`ger.salvar`) antes de `ger.reset`. É o contorno P0-3.
13. **Biblioteca**: `modelo.familias` lista as 10 famílias; duplicar tipo
    (`modelo.duplicar-tipo`) p/ porta do salão, parâmetro de tipo
    (`modelo.parametro-tipo`) muda todas, parâmetro de instância
    (`modelo.editar-parametro`) muda uma — provar tipo × instância ao vivo.
    ⚠ Piscina/quadra/vaga não são famílias inseríveis (P1-6): entram como
    ambiente + kernel Naiade/Stadium.
14. **Lares**: cozinha/bar/café e vestiários como marcenaria/áreas molhadas
    por kernel (módulo, explosão, plano de corte); declarar não-aplicação
    onde o programa não pede, sem fingir função.
15. Fases/opções do clube: `ger.atribuir-fase-opcao` marca existente (prédio
    atual) × nova (adaptação) × demolição; opção A = salão de eventos,
    opção B = quadra ampliada; `ger.comparar-opcoes` compara área/elementos;
    **não** aceitar opção na demo sem salvar antes (aceitar apaga a outra).

### Ato 3 — Estrutura (Vulcano)

16. Lançar pilares/vigas da malha premissa inserindo família Pilar e editando
    parâmetros; `mod.matriz` repete pilar no passo da malha; `modelo.restricao`
    alinha ao eixo; `mod.travar` pina o que não pode mover.
17. Kernels Vulcano de disciplina com as cargas do clube — destaque honesto:
    água da piscina principal ≈ 14 kN/m² só de água sobre a laje do 1º
    (física, premissa de profundidade declarada). Fundação/reforço sem
    projeto existente = ausência, não escolha. Veredito é do RT. ⛔
18. Cobertura/rooftop: `cob.rufos-calhas` com tipo platibanda e intensidade
    declarada → calha auto-dimensionada, condutor, extravasor, rufos, corte
    de chapa; `cob.rufos-calhas-detalhe` gera o DET-COB-01. Conferir
    declividade mínima recusada sem clamp se baixar de 0,5%.

### Ato 4 — Instalações e água (Jupiter · Netuno · Naiade)

19. **Jupiter**: inserir luminárias/quadro, `ger.sistemas`
    `criar_circuito` soma cargas e corrente; kernel de disciplina dimensiona
    demanda premissa (≈31,1 kW no teste, fator declarado), climatização
    premissa e proteções como ausência de entrada real. ⚠ Sem traçar
    eletroduto na tela (P1).
20. **Netuno**: `ger.sistemas` `criar_rede` liga pontos; kernel dimensiona
    consumo/reserva premissa (11.600 L/dia; reserva 17.400 L + incêndio à
    parte CB/RT) e pluvial dos rufos/calhas do Ato 3. Esgoto/pluvial
    existentes = ausência.
21. **Naiade**: 3 piscinas por kernel (volume premissa 141 m³, filtro
    23,5 m³/h com renovação declarada, ozônio/aquecimento constam sem
    potência); deck e borda como quantitativo. ⚠ Contorno da piscina não é
    desenhável; ambiente + kernel contam a história.

### Ato 5 — Exterior e esporte (Flora · Stadium · Apolo)

22. **Flora**: rooftop paisagístico (180 m² úteis premissa) por kernel de
    canteiros/hardscape; carga do jardim volta como premissa para o Vulcano;
    alerta de folhas/entupimento nas calhas.
23. **Stadium**: quadra reduzida 14×8 m recreativa (não oficial, não consta
    no anúncio — adaptação declarada) + recuo/arquibancada por kernel.
24. **Apolo**: estudo solar/FV do rooftop por kernel com orientação premissa;
    `vista.render` devolve pacote Colab com hash — apresentar como pacote,
    nunca como render pronto.

### Ato 6 — Compatibilização e colaboração (Mercurio · Minerva · Hermes)

25. `ger.clash` sobre o modelo desenhado (pares entre disciplinas com
    sobreposição) + kernel Mercurio de clash/BCF com os alertas do clube
    (condutor × esquadria, calha × platibanda, descida × deck/piscina,
    piscina × estrutura). ⚠ Clash da tela é retângulo 2D entre disciplinas.
26. `ger.worksets` reservar arquitetura/estrutura/instalações/exterior com
    donos de ensaio; segundo dono recebe conflito 409 nomeado;
    `ger.sincronizar-central` sincroniza a central local com revisão/hash.
    Declarar: produção multiusuário é gate. ⛔
27. `ger.importar-ifc` com o subset de ensaio mostra o caminho de
    interoperabilidade e a perda declarada (candidatos viram retângulos).
28. **Minerva**: visibilidade por disciplina para revisar pavimento a
    pavimento; corpus normativo real = 0 declarado, sem fingir resposta.
29. **Hermes**: intake/conta em ensaio; envio/billing bloqueados declarados,
    Asaas desligado. Nenhum contato com anunciante/cliente na simulação.

### Ato 7 — Documentação (Normas · Vista/Anotar)

30. Criar vistas do clube (`vista.criar-planta` por nível, `vista.criar-corte`,
    `vista.criar-elevacao`), duplicar/renomear, `vista.abrir` recalcula
    visíveis. ⚠ A viewport não desenha corte/elevação (P1-8): a prova é a
    lista de elementos da vista + kernels de prancha.
31. `anot.etiquetar` (portas + ambientes), `anot.cota` entre eixos/paredes,
    `anot.medir` conferindo a placa. ⚠ Cota é diferença de x (P1-10).
32. Tabelas: `vista.tabela-portas`, `vista.tabela-ambientes`,
    `vista.tabela-paredes`, `vista.criar-tabela` p/ elétrica/hidráulica;
    `vista.editar-tabela` muda um valor e a tabela relê — provar tabela viva.
33. **Normas**: `vista.montar-folha` + `vista.folha-adicionar` +
    `vista.exportar-folha` (SVG esquemático com selo honesto) e kernels de
    pranchas/documentação para o conjunto de ensaio. ⚠ PDF/DXF da folha do
    usuário não sai da tela (P0-5); selo RT vazio e NÃO APROVADO em tudo.

### Ato 8 — Quantitativo, orçamento e fechamento (Saturno)

34. **Saturno**: quantitativos das tabelas + kernels SINAPI por UF do projeto
    (SP p/ o clube, regime/data-base declarados, seleção em quarentena,
    confirmado RT 0/147 → preço ausente declarado, nunca R$ 0 disfarçado).
    Locação/IPTU do anúncio são dado de mercado do teste, não orçamento.
35. `ger.avisos` final, `ger.salvar` com hash, `ger.carregar` recarrega
    idêntico; `ger.desfazer`/`ger.refazer` provam histórico.
36. Fechar com o informativo honesto: o que a simulação provou (programa
    federado, dimensionamentos premissa, documentação esquemática), o que
    falta (P0-1 a P0-5), e os gates fora do software (levantamento,
    zoneamento/uso, AVCB, RT). Sem subir % por simulação.

**Pronto quando (critério da noite):** cada ato executou comando real com
resultado conferido, nenhum número sem premissa/fonte, nenhuma ausência
disfarçada, hash salvo por rodada de pavimento, e a lista P0/P1 acima
apresentada como fila — não como defeito escondido.

---

## 5. Resumo para decisão

- A base familiar (ribbon própria, árvore, propriedades tipo×instância,
  snaps, fases/opções/worksets, tabelas/tags, massa/terreno/sistemas/clash,
  rufos/calhas) **existe e executa** — 21/21 testes conferidos nesta checagem.
- A distância para a convenção genérica completa está concentrada em:
  **multi-pavimento na viewport, nível nos elementos novos, disciplina
  ligada ao modelo vivo, editor/famílias do programa, vistas desenhadas e
  emissão PDF/DXF/IFC do modelo do usuário**.
- Para a noite do prédio-clube, o roteiro da seção 4 simula tudo com
  contornos nomeados; os cinco preparos P0 da seção 3 transformam a
  simulação em modelagem por pavimento de verdade.
- Nada foi copiado de concorrente: convenções genéricas, vocabulário,
  módulos, identidade e kernels próprios do Aurion.
