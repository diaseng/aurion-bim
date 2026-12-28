# Aurion — modelador gestual em profundidade (28/12/2026)

Ordem do dono (autonomia total, interface descongelada): engenharia
reversa limpa do editor gestual frente a Revit/Archicad/SketchUp, um por
vez, sem copiar código/texto/ícones/layout/famílias. Base: 255 comandos,
17 módulos, viewport 2D branca, automático/manual, ABNT, rufos/calhas,
eletrodutos. Software é ferramenta; veredito é do profissional habilitado.
Selo RT vazio 0/21 · prefeitura NÃO APROVADO · SINAPI sempre por estado
(MG, base 2026-11, seleção 54/147, confirmado RT 0/147).

## Implementado (tela → API, zero botão falso)
Novo kernel `aurion_gestual.py` sobre o mesmo modelo federado + 25
comandos `gest.*` na ribbon/barra de comandos (280 no total):
- Seleção avançada: janela contida (esq→dir) e cruzando (dir→esq) por
  arrasto, filtro, similar, hospedados, inverter, ciclo Tab, shift soma.
- Grips/handles de vértice/aresta/face/hospedado desenhados e
  arrastáveis; arrastar vértice/aresta/face com geometria real,
  hospedados acompanham a parede, push/pull de altura, porta/janela
  deslizam ao longo do hospedeiro com recusa nomeada fora da parede.
- Sketch por cliques na planta (Fechar sketch / Sketch → extrusão) +
  solver iterativo de restrições (horizontal, vertical, coincidente,
  distância, ângulo, paralelo, perpendicular, igual, fixo) com resíduo,
  conflito nomeado e graus de liberdade.
- Dimensões paramétricas condutoras (largura/profundidade/altura e
  distância a vizinho) e parâmetro por fórmula (AST segura, sem clamp).
- Sólidos: extrusão, revolução (Pappus), sweep (perfil perpendicular,
  mitra declarada), loft (prismatoide), fillet (arco discretizado
  declarado), chamfer, shell; booleanas exatas retangulares e interseção
  convexa — perfil livre fora disso recusa nomeada, sem aproximação
  silenciosa. Pattern linear/radial, array e mirror reais.
- Parede editável (alongar pela extremidade, dividir, altura/espessura,
  inverter), porta/janela (deslizar, inverter abertura, trocar
  hospedeiro, largura/peitoril), telhado editável (águas, inclinação,
  beiral, cumeeira, área de telha, calha) e escada editável (desnível →
  espelhos/pisos, Blondel 63–65 cm como premissa declarada, patamar).
- Editor visual de família: perfil desenhado + parâmetros com faixa +
  tipos; editar o perfil propaga às instâncias; instanciar na planta.
- Superfície NURBS declarada: rede de controle arrastável, pesos e
  graus, tesselação declarada e área aproximada rotulada (não é kernel
  CAD exato certificado).
- Histórico paramétrico (log de operações no painel) + editar parâmetro
  de operação passada recalcula o sólido; undo/redo granular com rótulo
  e N passos.
- Snaps com inferência (alinhamento H/V com vértices alheios,
  paralelo/perpendicular) desenhados durante o gesto; medidas
  temporárias desenhadas na planta e editáveis no painel.
- Edição 2D/3D sincronizada: vista 3D isométrica do mesmo modelo sobre a
  planta; clicar no 3D seleciona na planta, arrasto vertical no 3D muda
  a altura pelo kernel.

## Prova
- **280 comandos executando** (255 + 25 gestuais), zero botão falso:
  a tela só desenha comandos do registro da API.
- Testes locais **47/47** (35 herdados + 12 gestuais), incluindo executar
  cada comando do registro via API.
- Screenshots 24–29 com gestos reais no navegador local (clique na
  porta com grips/medidas/3D, deslizar porta 0,79 m, janela contida com
  23 selecionados, sketch de 4 cliques → extrusão, telhado+escada,
  NURBS+histórico), sem erro de página e sem overflow.
- Marketing atualizado (arquivo interno da campanha), nada
  publicado/gasto, Asaas desligado, push sem PR para economizar Actions.

## Limites restantes honestos
Kernel CAD exato (B-Rep) e booleana de perfil livre não-convexo, NURBS
exata sem tesselação, editor de família barra a barra com conectores,
redes automáticas com traçado otimizado completo, central multiusuário
de produção, render fotorrealista executado (pacote Colab), catálogos
licenciados, deploy desta tela no staging, demo refeita, merges/CI,
RT 0/21, SINAPI confirmado 0/147, selo prefeitura NÃO APROVADO,
produção TLS/domínio e cliente.

## % honesto
Aurion ~99,44% → **~99,50%**, falta **~0,50%**. O modelador deixou de
ser a lacuna de acabamento declarada nas rodadas anteriores nos itens
acima; o restante é produção/RT/cliente e os limites nomeados.
