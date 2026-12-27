# Rhino+Lands Design → Topos/Flora executado — Aurion ~98,53% → ~98,54% (falta ~1,46%)

Fila concorrentes lagos/praias, candidato 3, engenharia reversa limpa de
fluxo público (Asuni Lands Design / RhinoLands), nada copiado. Interface
congelada, cobertura atrás da tela. Nada publicado/contatado/gasto, sem
merge, PR #2 intocado, RT vazio, prefeitura NÃO APROVADO, SINAPI por
estado com preço fora do módulo.

## Cobertura
- Superfície suave própria (spline Catmull-Rom declarada, não NURBS
  exata): refinamento por subdivisão, suavização 0–1 recusada fora da
  faixa sem clamp, rugosidade medida, volume sobre cota.
- Importação DEM com fonte/licença/data/célula obrigatórias; Google
  Earth/Maps recusado como base comercial (só referência).
- Camadas GIS GeoJSON com atribuição ODbL obrigatória e quarentena de
  camada desconhecida, destino por módulo.
- Estação do ano no plantio: fator de copa e floração só por premissa
  fonte/data da espécie; sem premissa, ausência declarada fora do total.
- Floresta/scatter: mistura percentual soma 100, densidade, seed
  reproduzível, quotas maior resto reconciliadas.

## Prova ensaio declarado
DEM ensaio desnível 2,36 m → superfície suave grade 7×10, célula
1,3333 m, volume acima da cota 101 = 35,7467 m³. Copa de 42 ipês
(premissa ensaio): primavera 378,0 m² com floração, inverno 168,0 m².
Floresta 1.000 m² a 8/100 m²: 80 plantas (48 ipê/32 quaresmeira),
seed 42 reproduzível. **13/13 testes OK.**

## Pendentes nomeadas
NURBS exata/editável por pontos de controle ao descongelar, DEM real
com licença (ex. SRTM/ANA/IBGE com fonte), catálogo de espécies com
fatores de estação por fonte, união geométrica de copas, tela→API ao
descongelar, merge/CI/PR #2, cliente. Próximo da fila: Vectorworks
Landmark.
