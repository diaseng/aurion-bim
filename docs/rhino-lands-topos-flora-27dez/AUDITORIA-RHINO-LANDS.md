# Auditoria — Rhino + Lands Design (fila lagos, candidato 3)

Fontes públicas consultadas 27/12/2026: rhinolands.com (portal oficial
citado em terceiros), cadwax.co.uk/pages/landsdesign, novedge.com
(Lands Design a partir de US$779), forida.com.au. Preço anterior da
pesquisa: Rhino US$795 único + Lands; RhinoLands US$1.250/ano —
confirmar no fornecedor. Engenharia reversa limpa de fluxo: nada
copiado de tela/texto/dataset/biblioteca (base de 8.000+ espécies deles
NÃO adotada; catálogo Aurion só com fonte/data própria).

## Fluxo público → lacuna Aurion → cobertura
| Fluxo | Lacuna | Cobertura atrás da tela |
|---|---|---|
| Terreno NURBS suave de curvas/pontos/mesh | grade IDW facetada E1 | `superficie_suave` spline Catmull-Rom declarada (não é NURBS exata), suavização 0–1 sem clamp |
| Importação DEM/GIS/satélite, contexto mapa prédios/ruas | DEM sem licença entrava por intake genérico | `importar_dem` fonte/licença/data/célula obrigatórias, Google só referência recusado como base; `importar_gis` camadas ODbL com atribuição e quarentena |
| Plantio crescimento + estação do ano/floração | crescimento Realtime sem estação | `estado_estacao`/`copa_na_estacao` fator copa/floração só por premissa fonte/data da espécie; sem premissa ausência declarada fora do total |
| Forest tool scatter em área | distribuição Flora por grade/caminho | `floresta` mistura percentual, densidade, seed reproduzível, quotas maior resto |
| Listas quantitativas ligadas, 2D/3D, Grasshopper | já E8/E9/famílias | sem duplicar; preço SINAPI por estado |

Não adotado: biblioteca de espécies/objetos deles, Grasshopper como
dependência, render Enscape/V-Ray/Twinmotion deles, símbolos
proprietários. Próximo da fila: Vectorworks Landmark.
