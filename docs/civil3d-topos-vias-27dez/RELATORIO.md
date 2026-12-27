# Civil 3D -> Topos/vias/Naiade executado — Aurion ~98,55% -> ~98,56% (falta ~1,44%)
Fila concorrentes lagos/praias candidato 5, engenharia reversa limpa.
Interface congelada, atras da tela. Nada publicado/contatado/gasto,
sem merge, PR #2 intocado, RT vazio, prefeitura NAO APROVADO,
SINAPI por estado com preco fora do modulo.
## Cobertura
TIN Delaunay Bowyer-Watson proprio, breaklines densificadas com
pontos inseridos nomeados, volume corte/aterro por triangulo com
recorte na cota, stage-storage volume x cota lago de detencao,
grading pad com talude so por premissa fonte/data, corredor
eixo/estacoes/secoes/volume prismoidal por premissa.
## Prova ensaio declarado
11 pontos (6 de breakline), 14 triangulos, area 100 m2.
Cota 100,5: corte 31,855 m3, aterro 21,855 m3, saldo +10,0 m3.
Stage-storage: 99,5->0,818; 100->6,5441; 100,5->21,855; 101->50,4233 m3.
Corredor 20 m, volume prismoidal 70 m3. **12/12 testes OK.**
## Pendentes nomeadas
Constrained Delaunay completo, secao transversal real do corredor,
hidrologia/IDF/norma RT, superficie existente x proposta completa,
tela->API ao descongelar, merge/CI/PR #2, cliente.
Proximo: SketchUp/VizTerra/Arcadium, depois Promob.
