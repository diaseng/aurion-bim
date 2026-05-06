# Aurion BIM - Performance and Resource Report (Sprint 25)

Data: 2026-03-11
Modo: SAFE MODE

## 1. Escopo auditado

Fluxos criticos revisados:

- abrir Product Hub
- onboarding
- criar projeto
- importar IFC (Mercurio)
- abrir cena no Vesta/viewer
- navegar viewer 3D
- rodar simulation urbana
- abrir marketplace/plugins

Arquivos analisados:

- `frontend/src/components/viewer/*`
- `apps/mercurio/engine_mercurio_app.py`
- `apps/vesta/engine_vesta_app.py`
- `tools/blender_worker.py`
- `tools/blender_job_runner.py`

## 2. Gargalos encontrados

### Viewer frontend

- loop de animacao sem cancelamento explicito no unmount.
- descarte parcial de objetos (geometry/material/texture) ao trocar cena.
- `Scene3D` renderizava com camera temporaria por frame (`new PerspectiveCamera()`), aumentando custo de CPU/memoria.
- ausencia de fallback automatico de qualidade para cenas pesadas.

### Pipeline 3D

- ausencia de naming convention padrao para perfis de ativo (`proxy/full/hero`).
- assets existentes majoritariamente sem sufixo de perfil.

## 3. Analises executadas

### 3.1 CPU/memoria offline

Comando:

```bash
python tools/performance_resource_audit.py --iterations 3
```

Saidas:

- `out/performance/performance_resource_audit.json`
- `out/performance/performance_resource_audit.md`

Resumo:

- maiores tempos: `project_crud`, `ifc_parse_medium`, `ifc_parse_small`
- maior pico de memoria: `ifc_parse_medium` (baseline offline)

### 3.2 Catalogo de assets 3D

Comando:

```bash
python tools/analyze_3d_assets.py
```

Saidas:

- `out/performance/asset_catalog_analysis.json`
- `out/performance/asset_catalog_analysis.md`

Resumo:

- assets detectados: 18
- todos classificados como `unknown` no naming atual (sem `_proxy/_full/_hero`)
- recomendacao por tamanho atual: majoritariamente `proxy`

## 4. Otimizacoes aplicadas

### 4.1 Viewer hardening (frontend)

Arquivos:

- `frontend/src/components/viewer/BIMViewer.tsx`
- `frontend/src/components/viewer/Scene3D.tsx`
- `frontend/src/components/viewer/Camera.tsx`
- `frontend/src/components/viewer/Grid.tsx`

Melhorias:

- cancelamento de `requestAnimationFrame` no cleanup.
- descarte de geometria/material/textura para reduzir leaks.
- `ResizeObserver` + resize seguro para viewport.
- fallback de qualidade (`high|balanced|low`) por densidade de cena.
- pixel ratio cap para reduzir consumo de GPU.
- uso de `InstancedMesh` para proxies de elementos repetitivos.
- pausa de render efetivo quando aba/documento estiver oculto.

### 4.2 Ferramental de auditoria

Arquivos novos:

- `tools/performance_resource_audit.py`
- `tools/analyze_3d_assets.py`
- `tests/unit/test_performance_resource_audit.py`
- `tests/unit/test_analyze_3d_assets.py`

## 5. Limites conhecidos

- viewer ainda nao possui sistema completo de LOD com streaming.
- pipeline Blender nao foi reescrito; ajustes foram de hardening e politica.
- sem benchmark de GPU real por hardware heterogeneo neste sprint.

## 6. Recomendacoes de hardware (baseline local/demo)

- CPU: 6 cores (minimo), 8+ recomendado
- RAM: 16 GB minimo, 32 GB recomendado para cenas maiores
- GPU: 6 GB VRAM minimo para navegacao full; 8+ GB recomendado
- SSD para cache/artifacts e cargas IFC/GLB

## 7. Proximos incrementos sugeridos

- adotar naming profile em toda exportacao de asset novo.
- adicionar LOD progressivo por distancia no viewer principal.
- criar metricas de frame time e draw calls por fluxo de cena.
- introduzir budget gate para tamanho de GLB por categoria/perfil.

## 8. Sprint 26 - Observability + Final Benchmarks

### 8.1 Viewer observability delivered

Arquivos:

- `frontend/src/components/viewer/viewerMetrics.ts`
- `frontend/src/components/viewer/ViewerMetricsOverlay.tsx`
- `frontend/src/components/viewer/BIMViewer.tsx`

Metrica coletada (dev-only):

- frame time medio
- FPS medio
- draw calls
- object count / mesh count / instanced mesh count
- quality level ativo

### 8.2 Final benchmark suite

Comando:

```bash
python tools/final_benchmark_suite.py --iterations 3
```

Saidas:

- `out/performance/final_benchmark_suite.json`
- `out/performance/final_benchmark_suite.md`

Resumo de baseline:

- `project_crud`: 62.361 ms (avg_wall_ms)
- `ifc_parse_small`: 1.383 ms
- `ifc_parse_medium`: 6.306 ms
- `viewer_init`: 0.386 ms
- `scene_render_baseline`: 2.343 ms

### 8.3 Asset gate and naming enforcement

Comando:

```bash
python tools/analyze_3d_assets.py
```

Status atual:

- quality_status: `fail`
- budget_status: `ok`
- naming_status: `fail`
- missing naming suffix entries: 18

Observacao:

- Falha atual e esperada para ativos legados sem sufixo `_proxy|_full|_hero`.

### 8.4 Consolidated quality gate

Comando:

```bash
python tools/check_performance_budgets.py
```

Saidas:

- `out/performance/performance_budget_gate.json`
- `out/performance/performance_budget_gate.md`

Resultado atual:

- overall_status: `fail`
- falha concentrada em naming policy de assets legados
- budgets de desempenho e tamanho por categoria permanecem dentro do limite base

## 9. Limites conhecidos (atualizado)

- Naming migration completa de assets legados ainda pendente.
- Gate final ainda bloqueia release totalmente automatizado enquanto naming legado nao for saneado.
- Observabilidade atual e local/dev-only; sem pipeline distribuido nesta etapa.
