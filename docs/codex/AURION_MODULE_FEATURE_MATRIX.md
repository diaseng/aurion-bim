# AURION MODULE FEATURE MATRIX — FACTUAL AUDIT v2

Atualizado por auditoria técnica via GitHub API e leitura direta de arquivos reais.

## Limitação da auditoria
A busca indexada do GitHub connector retornou vazio para o repo, então esta versão usa leitura direta de arquivos confirmados.

## Arquivos lidos nesta rodada
- package.json
- frontend/package.json
- frontend/src/modules/shared/vestaParametricCore.test.ts
- frontend/src/modules/shared/vestaDocumentationEngine.test.ts
- frontend/src/modules/LaresModule.tsx
- frontend/src/modules/NaiadeModule.tsx
- frontend/src/modules/SaturnoModule.tsx
- frontend/src/modules/ToposModule.tsx
- frontend/src/modules/MercurioModule.tsx
- frontend/src/modules/JupiterModule.tsx
- frontend/src/modules/NetunoModule.tsx
- frontend/src/modules/VulcanoModule.tsx

## Matriz geral por módulo

| Módulo | Missão | Status factual v2 | Evidência | Próxima auditoria |
|---|---|---|---|---|
| Vesta | Arquitetura / núcleo BIM | IMPLEMENTADO AVANÇADO | testes reais parametric/documentation | Ler `VestaModule.tsx`, canvas e store real |
| Lares | Interiores | PARCIAL IMPLEMENTADO | `LaresModule.tsx` com furniture/layouts, endpoints, metrics e viewer scene | Ler `InteriorModule` e backend/API |
| Naiade | Externo/piscina/lazer | PARCIAL IMPLEMENTADO | `NaiadeModule.tsx` com pools/spas/water-features, hooks Netuno/Jupiter/Saturno e scene | Ler backend/API e testes |
| Topos | Terreno/topografia/GEO | PARCIAL IMPLEMENTADO AVANÇADO | `ToposModule.tsx` com terrain mesh, excavation, OSM, terrain import, environment detection, solar/shadow | Ler API Topos/backend |
| Flora | Paisagismo | NÃO AUDITADO NESTA RODADA | Menções indiretas em Topos convertTrees | Ler `FloraModule.tsx` |
| Jupiter | Elétrica/SPDA | PARCIAL IMPLEMENTADO | `JupiterModule.tsx` com conduits/cables/panels/outlets/lights/SPDA | Ler `ElectricalModule` e backend/API |
| Netuno | Hidráulica | PARCIAL IMPLEMENTADO | `NetunoModule.tsx` com pipes/reservoirs/pumps/connections | Ler `HydraulicModule` e backend/API |
| Vulcano | Estrutura | PARCIAL IMPLEMENTADO | `VulcanoModule.tsx` com columns/beams/foundations | Ler `StructuralModule` e backend/API |
| Saturno | Orçamento/SINAPI | PARCIAL IMPLEMENTADO AVANÇADO | `SaturnoModule.tsx` com Vesta scene, budget, SINAPI search, compositions, fallback non-zero | Ler `saturnoAPI` e backend |
| Mercurio | IFC/interoperabilidade | PARCIAL IMPLEMENTADO AVANÇADO | `MercurioModule.tsx` com import, GLB conversion, preview, federation, export IFC | Ler `mercurioAPI` e backend |
| Stadium | Esportivo | NÃO AUDITADO | não lido nesta rodada | Ler `StadiumModule.tsx` |
| Apolo | Energia/solar | NÃO AUDITADO | não lido nesta rodada | Ler `ApoloModule.tsx` |

## Lares — confirmado
- Resource `furniture` endpoint `/lares/furniture`.
- Resource `layouts` endpoint `/lares/ergonomics`.
- Campos para posição, dimensões, material, ergonomia e recomendações.
- Metrics: móveis, layouts, área ocupada, circulação média, recomendações.
- Viewer scene por `buildLaresViewerScene`.
- Se houver `currentProject.id`, roteia para `InteriorModule`; caso contrário usa `LegacyLaresWorkspace`.

## Naiade — confirmado
- Resources: `pools`, `spas`, `waterFeatures`.
- Endpoints: `/naiade/pools`, `/naiade/spas`, `/naiade/water-features`.
- Campos para dimensões, tipo, deck, impermeabilização, hooks hidráulicos/elétricos.
- Integração prevista com Netuno, Jupiter e Saturno via hooks/categorias.
- Scene usa asset ou box fallback.
- Water tool cria espelho d’água inicial via API.

## Topos — confirmado
- Terrain mesh procedural com points/triangles/area.
- Excavation com cut/fill/net volume e SINAPI code.
- Integração OSM, satélite/tile, importação de terreno, detecção ambiental.
- Conversão de árvores detectadas para Flora.
- Conversão de corpos d’água para Naiade.
- Estudo solar/shadow/orientation.
- Project anchor e rotação.

## Jupiter — confirmado
- Resources: conduits, cables, panels, outlets, lights, SPDA.
- Endpoints `/jupiter/*`.
- Scene com segment/box elements.
- Metrics: eletrodutos, cabos, quadros, carga instalada, SPDA.
- Roteia para `ElectricalModule` quando há projeto ativo.

## Netuno — confirmado
- Resources: pipes, reservoirs, pumps, connections.
- Endpoints `/netuno/*`.
- Scene com tubulações, reservatórios e bombas.
- Metrics: tubos, reservatórios, bombas, comprimento, capacidade.
- Roteia para `HydraulicModule` quando há projeto ativo.

## Vulcano — confirmado
- Resources: columns, beams, foundations.
- Endpoints `/vulcano/*`.
- Scene com pilares, vigas e fundações.
- Metrics: pilares, vigas, fundações, volume estrutural.
- Roteia para `StructuralModule` quando há projeto ativo.

## Saturno — confirmado
- Usa `fetchVestaSceneSnapshot` e `useProjectStore`.
- Gera budget a partir de cena Vesta.
- Possui fallback realista para impedir custo zero.
- Busca SINAPI.
- Busca/computa composições.
- Publica/carrega contexto de projeto.
- Calcula drivers e sugestões Minerva-like.

## Mercurio — confirmado
- Importa IFC/DWG/DXF/DWF/SKP/RVT.
- Gera preview de manifest.
- Converte IFC para GLB.
- Abre import no viewer/Vesta scene.
- Trabalha com federation surface.
- Export IFC via project.
- Mostra readiness/editability/readonly/drawing-base.

## Vesta — confirmado por testes
- Normalização paramétrica.
- Family/Type/Instance.
- Propagação de Type para Instances.
- Overrides.
- Constraints.
- DependencyGraph.
- Event bus.
- Aberturas hospedadas.
- Cascata ao deletar parede.
- Movimento de parede com dependentes.
- Floors/Roofs derivados.
- Recalculo.
- Validação.

## Documentation Engine — confirmado
- Planta 1.20m.
- Paredes com espessura e polygon.
- Porta com arco.
- Janela no corte.
- Cotas.
- Seções.
- Elevações.
- Quantitativos.
- Views derivadas.
- Sheets A3.
- Consistência com `VIEW INCONSISTENCY`.

## Núcleo transversal
| Feature | Status factual v2 |
|---|---|
| Workspace root npm | IMPLEMENTADO |
| Frontend React/Vite | IMPLEMENTADO |
| TypeScript build | IMPLEMENTADO |
| Vitest | IMPLEMENTADO |
| Playwright script | IMPLEMENTADO |
| HF package script | IMPLEMENTADO |
| Zustand | DEPENDÊNCIA CONFIRMADA |
| Three.js | DEPENDÊNCIA CONFIRMADA |
| DisciplineWorkspace | USADO EM MÚLTIPLOS MÓDULOS |
| Backend | PARCIALMENTE INFERIDO POR ENDPOINTS, NÃO LIDO |
| Colab scripts | NÃO AUDITADO NESTA RODADA |
| HF deploy real | NÃO AUDITADO NESTA RODADA |

## Critério de uso
Itens confirmados aqui têm evidência de arquivo lido. Backend e comportamento runtime ainda exigem auditoria dos clientes API, rotas e testes.