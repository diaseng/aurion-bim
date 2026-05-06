# Aurion BIM - 3D Optimization Policy (SAFE MODE)

Data: 2026-03-11
Escopo: viewer React/Three.js + pipeline Vesta/GLB/IFC + Blender headless

## 1. Objetivo

Definir uma politica tecnica minima e previsivel para reduzir uso de memoria, CPU/GPU e tempo de carregamento 3D sem alterar contratos de API.

## 2. Perfis de ativo

Todo ativo 3D deve ter um perfil de uso:

- `proxy`: navegacao e viewport inicial
- `full`: edicao e revisao tecnica padrao
- `hero`: apresentacao de alta fidelidade

Naming convention padrao:

- `<asset_name>_proxy.glb`
- `<asset_name>_full.glb`
- `<asset_name>_hero.glb`

Recomendacao de output adicional:

- `<asset_name>_<profile>.json` (catalog metadata)

## 3. Regras de otimizacao obrigatorias

### 3.1 Proxies / lightweight assets

- Navegacao inicial deve priorizar `proxy`.
- Em cenas sem classificacao, aplicar fallback para `proxy`.

### 3.2 LOD

- LOD0: `proxy` (distancia longa)
- LOD1: `full` (distancia media)
- LOD2: `hero` (close-up)

Troca de LOD deve ser orientada por distancia e densidade de cena.

### 3.3 Instancing

- Objetos repetitivos (portas/janelas/componentes seriados) devem usar instancing quando a geometria base for equivalente.
- Priorizar `InstancedMesh` no viewer para reduzir draw calls.

### 3.4 Reducao de poligonos

- Proxies devem manter silhueta e proporcoes, removendo detalhe interno.
- Evitar malhas high-poly para navegacao padrao.

### 3.5 Texturas

- Preferir atlas e tamanhos de textura por perfil:
  - proxy: ate 512 px
  - full: ate 1024 px
  - hero: ate 2048 px (somente quando necessario)
- Evitar texturas duplicadas sem ganho visual.

### 3.6 Scene cleanup

- Descartar geometria/material/textura nao utilizados.
- Cancelar loops de render quando componente desmontar.
- Reduzir qualidade automaticamente em cenas pesadas.

## 4. Metas por categoria de ativo

Metas iniciais para baseline local:

| Categoria | Perfil proxy | Perfil full | Perfil hero |
| --- | --- | --- | --- |
| Arquitetura | 500-2k tris por item | 2k-15k | 15k-80k |
| Vegetacao | billboard/mesh leve | 2k-12k | 12k-60k |
| Interiores | 500-4k | 4k-20k | 20k-120k |
| Esportes | 1k-5k | 5k-30k | 30k-150k |
| Solar | 500-3k | 3k-18k | 18k-90k |

Observacao: metas sao guias operacionais e devem ser refinadas por telemetria real.

## 5. Politica de fallback no viewer

- Cenas leves: qualidade alta.
- Cenas medias: qualidade balanceada.
- Cenas pesadas: qualidade baixa, com shadows e pixel ratio reduzidos.

## 6. Auditoria automatizada

Scripts de suporte:

- `python tools/analyze_3d_assets.py`
- `python tools/performance_resource_audit.py --iterations 3`

Artefatos de saida padrao:

- `out/performance/asset_catalog_analysis.json`
- `out/performance/performance_resource_audit.json`

## 7. Limitacoes atuais

- Nao ha pipeline completo de decimation automatica neste sprint.
- Nao ha sistema LOD avancado com streaming por tile.
- Politica atual e incremental e orientada a SAFE MODE.

## 8. Observabilidade 3D (Sprint 26)

Viewer metrics disponiveis em dev mode:

- frame time medio (`frameTimeMs`)
- FPS medio (`fpsAverage`)
- draw calls (`drawCalls`)
- contagem de objetos/malhas/instancias
- quality level ativo (`high|balanced|low`)

Ativacao local:

- `VITE_VIEWER_METRICS=true`
- `VITE_VIEWER_METRICS_LOG=true`

Implementacao:

- `frontend/src/components/viewer/viewerMetrics.ts`
- `frontend/src/components/viewer/ViewerMetricsOverlay.tsx`

## 9. Asset budget policy (enforcement)

Budgets iniciais por categoria (MB):

- arquitetura: 80
- vegetacao: 40
- interiores: 50
- esportes: 50
- solar: 30

Status por categoria:

- `ok`: uso <= 85% do budget
- `warn`: uso > 85% e <= 100%
- `fail`: uso > 100%

Ferramenta:

- `python tools/analyze_3d_assets.py`

Modos estritos de gate:

- `--fail-on-budget`
- `--fail-on-naming`

## 10. Naming enforcement policy

Novo ativo deve seguir:

- `<asset_name>_proxy.glb`
- `<asset_name>_full.glb`
- `<asset_name>_hero.glb`

ou equivalente `.ifc`.

Ativos legados sem sufixo entram como violacao de naming e devem ser migrados de forma incremental.
