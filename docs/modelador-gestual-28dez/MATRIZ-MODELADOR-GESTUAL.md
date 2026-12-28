# Matriz clean-room — modelador gestual (28/12/2026)

Método: convenções genéricas de modelagem direta observadas um concorrente
por vez (Revit, Archicad, SketchUp) como referência funcional de categoria.
Nenhum código, texto, ícone, layout, família ou arquivo de concorrente
copiado; nomes, glifos e interface são do Aurion (17 módulos, viewport 2D
branca, grafite/aço/âmbar).

| Capacidade genérica | Aurion nesta rodada | Estado |
|---|---|---|
| Seleção janela contida/cruzando, filtro, similar, ciclo Tab, shift soma | `gest.selecionar-avancado` + arrasto no vazio + Tab | real |
| Grips/handles vértice/aresta/face/hospedado | desenhados na planta, arrastáveis, prioridade deslizar>face>vértice>aresta | real |
| Arrastar vértice/aresta/face, push/pull | `gest.arrastar` geometria real, hospedados acompanham | real |
| Sketch + solver de restrições | horizontal/vertical/coincidente/distância/ângulo/paralelo/perpendicular/igual/fixo, resíduo e graus de liberdade | real |
| Dimensões paramétricas condutoras + fórmula | largura/profundidade/altura/distância a vizinho; fórmula AST segura | real |
| Extrusão/revolução/sweep/loft | volume real (Pappus, prismatoide, área×caminho declarado) | real |
| Booleanas | exata retangular + interseção convexa; fora disso recusa nomeada | real com limite declarado |
| Fillet/chamfer/shell | perfil recalculado; arco discretizado declarado | real |
| Pattern linear/radial, array, mirror | cópias reais no modelo | real |
| Parede/porta/janela editáveis | alongar/dividir/inverter/deslizar/trocar hospedeiro/peitoril | real |
| Telhado/escada editáveis | águas/inclinação/beiral/cumeeira/calha; espelho/piso Blondel declarado | real, RT decide |
| Editor visual de família | perfil desenhado + parâmetros/faixas/tipos, propaga instâncias | real |
| Superfície NURBS | rede de controle arrastável, pesos/graus, tesselação e área aproximada rotuladas | declarada |
| Histórico paramétrico editável | log de operações + editar altura de operação passada recalcula sólido | real |
| Undo/redo granular | rótulo da operação, N passos | real |
| Snaps + inferência | alinhamento H/V, paralelo/perpendicular, snap declarado | real |
| Medidas temporárias | desenhadas e editáveis no painel | real |
| Edição 2D/3D sincronizada | vista 3D isométrica do mesmo modelo; clique seleciona na planta, arrasto vertical muda altura | real |

Limites honestos restantes do modelador: kernel CAD exato (B-Rep) e
booleana de perfil livre não-convexo, NURBS exata sem tesselação, edição
de família barra a barra com conectores, central multiusuário de produção.
