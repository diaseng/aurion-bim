# Flora/exterior inteligente — Aurion ~98,48% -> ~98,49%
Falta ~1,51% interno, fora de legenda. E8 orcamento em andamento em
paralelo (soma final coordenada). Interface congelada, atras da tela.
Ordem do dono 27/12 20:17: decks, pergolados e estruturas exteriores
com ferramentas inteligentes, escadas no terreno, pedras decorativas e
grandes para lagos/piscinas artificiais.

## Concorrentes pesquisados (engenharia reversa limpa, um por vez)
Fontes publicas consultadas 27/12/2026, nada copiado de tela/texto/
dataset/biblioteca:
1. DeckBuild (deckbuild.com): contorno -> estrutura automatica
   (pilares/vigas/barrotes), takeoff tabua a tabua, prancha. Fluxo
   adaptado: contorno -> tabuas por largura util -> pecas comerciais.
2. Realtime Landscaping Pro/Architect (Idea Spectrum): Rock object
   pedras pequenas/grandes, Rock Borders fileiras automaticas, Deck
   Wizard, patio steps em declive, pond/waterfall. Fluxo adaptado:
   pedras area/caminho/borda com seed, escada por desnivel.
3. Edificius/ACCA (ja na fila E1-E10): exterior/paisagismo integrado.
4. Chief Architect / SketchUp Pro: deck/patio no residencial.
Fila seguinte um por vez: DeckBuild estrutura completa -> Realtime
rock border/cascata -> Chief deck escada/guarda-corpo.

## Implementado (aurion_flora_exterior.py)
1. Deck: contorno poligonal, tabuas por largura util (tabua+junta),
   pecas comerciais por comprimento com perda declarada, barrotes
   lineares por espacamento (premissa geometrica declarada).
2. Pergolado parametrico: vigas por espacamento, longitudinais,
   pilares, madeira linear reconciliada, sombra so premissa.
3. Escada de terreno: degraus por desnivel (espelho real reconcilia
   o desnivel), patamar a cada k degraus declarado, desenvolvimento,
   Blondel 2e+p como numero, sem veredito normativo inventado.
4. Pedras decorativas/grandes: distribuicao area (densidade),
   caminho e borda de lago/piscina (espacamento), mistura de tamanhos
   percentual quotas maior resto, rotacao/escala seed reproduzivel
   (mesma seed = mesmo hash), volume esfera equivalente declarado,
   peso so com densidade premissa fonte/data; sem densidade ausencia
   declarada. Integra Naiade (borda lago), hardscape (caminho),
   Topos (terreno).
Premissa sem fonte/data = recusa nomeada. RT vazio, prefeitura
NAO APROVADO, SINAPI por estado preco fora do modulo.

## Prova ensaio declarado
Deck 6x4=24 m2: tabuas 165,5172 m lineares, 61 pecas comerciais de
3 m com perda 10% declarada, barrotes 60 m. Pergolado 4x6 h2,6:
11 vigas, 44 m vigas + 12 m longitudinais + 10,4 m pilares.
Escada desnivel 2,36 m (Topos E1): 14 degraus espelho 0,1686 m,
1 patamar, desenvolvimento 3,92 m. Pedras borda lago Naiade
33,245 m a cada 1 m: 34 pedras (17/10/7 por tamanho 0,3/0,6/1,0 m),
seed 42 hash 9e3584168630fc50, volume 5,173 m3, peso 13.449,82 kg
com densidade premissa ensaio 2600 kg/m3. 20/20 testes OK.

Pendentes nomeadas: estrutura deck dimensionada RT (viga/pilar/
fundacao), guarda-corpo/escada norma citada RT, catalogo pedras/
madeira fonte/data, posicoes 3D no contorno real ao descongelar,
merge/CI/PR #2, cliente.
