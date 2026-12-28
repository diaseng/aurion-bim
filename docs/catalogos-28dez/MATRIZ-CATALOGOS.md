# Matriz dor → solução — catálogos Aurion (28/12/2026)

Clean-room: pesquisa pública um concorrente por vez (Revit, Archicad,
AltoQi, Edificius, Promob, SketchUp) + SINAPI. Nenhuma biblioteca,
layout, ícone ou texto copiado; só a dor funcional vira solução própria.
Software é ferramenta; veredito é do profissional habilitado.

| Dor (fonte pública) | Solução Aurion implementada | Prova |
|---|---|---|
| Revit: achar família exige saber a pasta; busca só por nome de arquivo, tipo/categoria invisíveis; duplicar sem saber o que já está no projeto | Busca sem acento por token/prefixo em nome/módulo/categoria/tags/id + filtros módulo/licença/peso/favoritos; favoritos ★ e recentes ↺ no painel e no Ctrl+K | `cat.buscar`, screenshot 36/39, teste busca/filtro |
| Revit: família pesada (detalhe até parafuso, malha importada) trava vista e sincronização | LOD declarado: proxy 24 tri/6–9 KB na viewport, detalhe 1.200–2.400 tri só no render, mesma versão/hash; filtro por peso proxy; proxy >240 tri é família quebrada | `lod` em cada família, teste LOD, detalhe screenshot 37 |
| Revit/Archicad: versão nova não abre na antiga; peça some/migra e vira ponto difuso sem nome | Versão + hash sha256 do conteúdo, histórico, conflito de base nomeado (409), hash adulterado detectado; família ausente/quebrada é recusada com motivo, nunca some em silêncio | `cat.nova-versao`, `validar_familia`, teste versão/conflito |
| Archicad: biblioteca duplicada/consolidação e migração apagam rastro | Promoção da quarentena recusa id já existente ("versione em vez de duplicar"); histórico preserva versão/hash anteriores | `cat.promover`, teste quarentena |
| AltoQi: cadastro de peças cresce por release; peça nativa indesejada polui; simbologia/fabricante sem rastro de origem | Catálogo próprio por módulo/disciplina (68 famílias, 4×17), metadados fonte/licença/data obrigatórios em cada família, auditoria lista quebradas/quarentena/fabricantes | `cat.auditar` (decisão RT vazia), screenshot 40 |
| Edificius: biblioteca online gigante de fabricante; baixar é fácil, saber licença/origem nem sempre | Fabricante só com autorização registrada ou CC0, com fonte/data/registro; sem registro, recusa nomeada. Hoje: 0 fabricantes reais autorizados (ausência nomeada, só ensaio declarado) | `cat.fabricante`, teste fabricante |
| Promob: biblioteca de fabricante exige autorização da marca; tabela desatualizada vira prejuízo; versão errada custa caro | Autorização como pré-condição de registro/promoção; preço nunca embutido na família (validador recusa); preço só SINAPI exato | validador anti-preço, teste quebrada |
| SketchUp Warehouse: modelo bonito e pesado, escala errada, licença confusa, importar direto no projeto de produção | Importação IFC/CSV declarada cai em quarentena (não entra no catálogo), linhas inválidas recusadas com linha/motivo; promoção exige metadados+licença; peso proxy visível antes de inserir | `cat.importar-csv/ifc`, `cat.promover`, testes |
| Todos: importar/exportar sem declarar o que é | Exportação CSV completa e IFC declarado (subconjunto de entidades, sem alegar certificação buildingSMART), com hash da exportação | `cat.exportar-csv/ifc`, teste exportar |
| SINAPI: preço de outra UF/regime/data-base distorce orçamento; média nacional inventada | Preço só com UF=MG + regime sem_desoneracao + data-base 2026-11 exatos e linha confirmada por RT; outra UF/regime/data recusados; sem confirmação, ausência nomeada (seleção 54/147 em quarentena, confirmado 0/147) | `cat.preco-sinapi`, teste SINAPI |
| Família quebrada: parâmetro fora da faixa é "ajeitado" em silêncio (clamp) e o erro aparece na obra | Validador detecta padrão fora da faixa, min>max, NaN, licença/fonte/data ausentes, fabricante sem registro, LOD invertido, hash divergente — recusa sem clamp, na inserção e na nova versão | `cat.validar`, teste quebrada sem clamp |
| Achar rápido no meio do desenho | Ctrl+K busca comando e família na mesma paleta; clicar na família insere o proxy e registra recente | screenshot 39 |

Fontes públicas consultadas (28/12/2026):
- Revit: https://help.autodesk.com/cloudhelp/2022/ENU/Revit-Model/files/GUID-9E31B154-D562-4D90-905A-715D09830786.htm · https://www.autodesk.com/support/technical/article/caas/sfdcarticles/sfdcarticles/Slow-performance-when-loading-edited-families-in-a-project-in-Revit.html · https://bimshares.com/blog/revit-family-library/ · https://mirzasoftware.com/revit-family-library-browser.html
- Archicad: https://support.graphisoft.com/hc/en-us/articles/52110930465297-How-to-detect-and-clear-missing-Library-Parts · https://help.graphisoft.com/AC/26/INT/_AC26_Help/010_MigrationGuide/010_MigrationGuide-2.htm
- AltoQi: https://altoqi.com.br/recursos/cadastro-de-pecas-nativo · https://suporte.altoqi.com.br/hc/pt-br/novo-conhe%C3%A7a-a-atualiza%C3%A7%C3%A3o-2026-11-do-altoqi-builder
- Edificius: https://www.accasoftware.com/ptb/biblioteca-objetos-bim
- Promob: https://promob.com/promob/planos/ · https://suporte.promob.com/hc/pt-br/articles/31122062842641-Promob-Plus-Or%C3%A7amento-Cadastro-de-pre%C3%A7os
- SketchUp: https://how-to-sketchup.com/sketchup-3d-warehouse · https://sketchupwarehouse.com/blog/3d-warehouse-sketchup-download/
- SINAPI: https://buscadorsinapi.com.br/guias/como-consultar-precos-sinapi · https://www.constructus.com.br/blog/tabela-sinapi/
