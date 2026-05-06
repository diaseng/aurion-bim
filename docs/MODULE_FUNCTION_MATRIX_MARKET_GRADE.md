# Module Function Matrix - Market Grade

Generated at: `2026-03-20T12:18:10.892885Z`

Canonical modules mapped: `22`
Endpoint coverage baseline used for generation: `0.4874`

## vesta

- status: `product`
- code paths: `apps/vesta/engine_vesta_app.py, apps/vesta/documentation_engine.py, apps/vesta/massing_engine.py`
- code endpoints: `54`
- dependencies: `catalog, core, orchestrator, saturno`

| function | status | endpoints | market reference | priority |
|---|---|---|---|---|
| walls multilayer | implemented | /vesta/walls<br>/vesta/walls/update<br>/vesta/walls/{wall_id} | Revit, Edificius | high |
| hosted doors/windows | implemented | /vesta/doors<br>/vesta/doors/{door_id}<br>/vesta/windows<br>/vesta/windows/{window_id} | Revit, Edificius | high |
| roofs | implemented | /vesta/roofs<br>/vesta/roofs/{roof_id} | Revit, Edificius | high |
| stairs | implemented | /vesta/stairs<br>/vesta/stairs/{stair_id} | Revit, Edificius | medium |
| levels and grids | implemented | /vesta/scene/summary | Revit | medium |
| rooms | implemented | /vesta/scene/quantities<br>/vesta/scene/summary | Revit, Edificius | high |
| massing to building | implemented | /vesta/massing/clear<br>/vesta/massing/generate-building<br>/vesta/massing/reset | Edificius, Revit | high |
| documentation generate | implemented | /vesta/documentation/generate | Revit, Edificius | high |
| library placements | implemented | /vesta/library/catalog<br>/vesta/library/placements<br>/vesta/library/placements/{placement_id} | Revit, Promob | high |

## structural

- status: `product`
- code paths: `apps/vulcano/engine_vulcano_app.py, apps/core/analysis_contracts.py, apps/core/revision_discipline_contracts.py`
- code endpoints: `29`
- dependencies: `core, orchestrator, saturno`

| function | status | endpoints | market reference | priority |
|---|---|---|---|---|
| beams columns foundations | implemented | /projects/{project_id}/revisions/{revision_id}/structural/analysis | Eberick, Edificius | high |
| pre-dimensioning | implemented | /projects/{project_id}/revisions/{revision_id}/structural/analysis | Eberick | high |
| load path explainability | implemented | /projects/{project_id}/revisions/{revision_id}/analysis/structural | Eberick | medium |
| NBR 6118 validation | implemented | /projects/{project_id}/revisions/{revision_id}/analysis/structural | Eberick | high |

## hydraulic

- status: `product`
- code paths: `apps/netuno/engine_netuno_app.py, apps/core/revision_discipline_contracts.py, apps/core/analysis_contracts.py`
- code endpoints: `32`
- dependencies: `core, orchestrator, saturno`

| function | status | endpoints | market reference | priority |
|---|---|---|---|---|
| water network | implemented | /projects/{project_id}/revisions/{revision_id}/hydraulic/network | Hydros, Edificius | high |
| sewage and rain separation | implemented | /projects/{project_id}/revisions/{revision_id}/hydraulic/network | Hydros | high |
| pressure and slope hints | implemented | /projects/{project_id}/revisions/{revision_id}/analysis/hydraulic | Hydros | high |
| fixture presets brasileiros | partial | /catalog/items<br>/lares/furniture | Hydros, Promob | medium |

## electrical

- status: `product`
- code paths: `apps/jupiter/engine_jupiter_app.py, apps/core/revision_discipline_contracts.py, apps/core/analysis_contracts.py`
- code endpoints: `39`
- dependencies: `core, orchestrator, saturno`

| function | status | endpoints | market reference | priority |
|---|---|---|---|---|
| points circuits conduits | implemented | /projects/{project_id}/revisions/{revision_id}/electrical/circuits<br>/projects/{project_id}/revisions/{revision_id}/electrical/condutos<br>/projects/{project_id}/revisions/{revision_id}/electrical/points | Lumine, Edificius | high |
| circuit auto-design | implemented | /projects/{project_id}/revisions/{revision_id}/electrical/circuits | Lumine | high |
| cable sizing and breaker suggestions | implemented | /projects/{project_id}/revisions/{revision_id}/electrical/dimensioning | Lumine | high |
| NBR 5410 issue messages | implemented | /projects/{project_id}/revisions/{revision_id}/analysis/electrical | Lumine | high |

## interior

- status: `product`
- code paths: `apps/lares/engine_lares_app.py, apps/core/revision_discipline_contracts.py`
- code endpoints: `18`
- dependencies: `catalog, core, orchestrator`

| function | status | endpoints | market reference | priority |
|---|---|---|---|---|
| furniture placement | partial | /catalog/items<br>/lares/furniture | Promob, Revit | high |
| room presets | partial | /lares/ergonomics | Promob | high |
| kitchen bathroom bedroom office templates | partial | /lares/ergonomics | Promob | high |

## topos

- status: `product`
- code paths: `apps/topos/engine_topos_app.py, apps/topos/osm_provider.py, apps/topos/terrain_provider.py, apps/topos/environment_detection.py`
- code endpoints: `15`
- dependencies: `flora, naiade, core`

| function | status | endpoints | market reference | priority |
|---|---|---|---|---|
| osm context terrain import | implemented | /topos/terrain<br>/topos/terrain/import | Edificius | high |
| environment detect | implemented | /topos/environment/detect | Edificius | high |
| geo anchoring and geoSession persistence | partial | /topos/geosession | Edificius | high |
| cut fill hooks | implemented | /topos/excavation | Civil workflow | medium |

## flora

- status: `product`
- code paths: `apps/flora/engine_flora_app.py`
- code endpoints: `13`
- dependencies: `topos, catalog`

| function | status | endpoints | market reference | priority |
|---|---|---|---|---|
| plant database and groups | implemented | /flora/plants | Landscape workflow | high |
| irrigation grouping | implemented | /flora/irrigation | Landscape workflow | medium |
| terrain integration | implemented | /flora/terrain | Edificius | medium |

## naiade

- status: `product`
- code paths: `apps/naiade/engine_naiade_app.py`
- code endpoints: `17`
- dependencies: `hydraulic, topos, saturno`

| function | status | endpoints | market reference | priority |
|---|---|---|---|---|
| pools spas lakes | implemented | /naiade/water-features<br>/naiade/water-features/{{feature_id}} | Edificius | high |
| hydraulic and topos integration | implemented | /naiade/water-features<br>/naiade/water-features/{{feature_id}} | Edificius | high |
| waterproofing cost hooks | partial | /saturno/cost/estimate/from-project | 5D workflow | medium |

## saturno

- status: `product`
- code paths: `apps/saturno/engine_saturno_app.py, apps/saturno/mapping_engine.py, apps/saturno/sinapi_table.json`
- code endpoints: `35`
- dependencies: `catalog, core, vesta`

| function | status | endpoints | market reference | priority |
|---|---|---|---|---|
| cost estimate from project | implemented | /saturno/cost/estimate/from-project | SINAPI, 5D | high |
| by-family sinapi mapping | implemented | /saturno/sinapi/by-family<br>/saturno/sinapi/families | SINAPI | high |
| coverage and missing mapping hints | implemented | /saturno/sinapi/coverage/report | SINAPI | high |
| scene and vesta estimation | implemented | /saturno/budget/from_scene<br>/saturno/budget/from_vesta | 5D | high |

## catalog

- status: `product`
- code paths: `apps/catalog/catalog_contracts.py, apps/catalog/catalog_registry.py, apps/catalog/blender_pipeline.py, catalog/catalog.json`
- code endpoints: `3`
- dependencies: `saturno, knowledge`

| function | status | endpoints | market reference | priority |
|---|---|---|---|---|
| family search and filters | implemented | /catalog/items<br>/catalog/items/{item_id}<br>/catalog/marketplace | Revit, Promob | high |
| technical sheet rendering | implemented | /catalog/items/{item_id} | Revit, Marketplace | high |
| marketplace presentation | implemented | /catalog/marketplace | Marketplace | medium |

## ifc

- status: `platform`
- code paths: `apps/ifc/contracts.py, apps/mercurio/engine_mercurio_app.py`
- code endpoints: `17`
- dependencies: `orchestrator, vesta`

| function | status | endpoints | market reference | priority |
|---|---|---|---|---|
| engine surface and integration | implemented | /capabilities<br>/ifc/capabilities<br>/ifc/health<br>/ifc/import/ifc<br>/ifc/importIFC<br>/ifc/imports/{{import_id}}<br>/ifc/imports/{{import_id}}/manifest<br>/ifc/info<br>/ifc/jobs/queue<br>/ifc/jobs/submit<br>/ifc/jobs/{{job_id}}<br>/ifc/version<br>/mercurio/projects/{project_id}/load<br>/mercurio/projects/{project_id}/publish<br>/projects/{project_id}/revisions/{revision_id}/ifc/import<br>/tools/mercurio/convert<br>/tools/mercurio/status | Revit, Edificius, OpenBIM | medium |

## core

- status: `platform`
- code paths: `apps/core/core_app.py, apps/core/module_registry.py, apps/core/collaboration_contracts.py, apps/core/coordination_contracts.py, apps/core/review_contracts.py, apps/core/element_contracts.py, apps/core/revision_discipline_contracts.py`
- code endpoints: `28`
- dependencies: ``

| function | status | endpoints | market reference | priority |
|---|---|---|---|---|
| engine surface and integration | implemented | /capabilities<br>/health<br>/projects/{project_id}/collaboration<br>/projects/{project_id}/collaboration/lock<br>/projects/{project_id}/collaboration/locks<br>/projects/{project_id}/collaboration/locks/{element_id}<br>/projects/{project_id}/collaboration/session<br>/projects/{project_id}/collaboration/session/{user_id}<br>/projects/{project_id}/reviews<br>/projects/{project_id}/reviews/approve<br>/projects/{project_id}/reviews/assign<br>/projects/{project_id}/reviews/comments<br>/projects/{project_id}/reviews/request-changes<br>/projects/{project_id}/revisions/{revision_id}/coordination/clashes<br>/projects/{project_id}/revisions/{revision_id}/coordination/clashes/{clash_id}/ignore<br>/projects/{project_id}/revisions/{revision_id}/coordination/clashes/{clash_id}/resolve<br>/projects/{project_id}/revisions/{revision_id}/coordination/clashes/{clash_id}/review<br>/projects/{project_id}/revisions/{revision_id}/coordination/run<br>/projects/{project_id}/revisions/{revision_id}/electrical/circuits<br>/projects/{project_id}/revisions/{revision_id}/electrical/condutos<br>/projects/{project_id}/revisions/{revision_id}/electrical/dimensioning<br>/projects/{project_id}/revisions/{revision_id}/electrical/materials<br>/projects/{project_id}/revisions/{revision_id}/electrical/points<br>/projects/{project_id}/revisions/{revision_id}/elements/update<br>/projects/{project_id}/revisions/{revision_id}/hydraulic/network<br>/projects/{project_id}/revisions/{revision_id}/interior/layout<br>/projects/{project_id}/revisions/{revision_id}/structural/analysis<br>/system/modules | Revit cloud coordination, SaaS workspace | medium |

## orchestrator

- status: `platform`
- code paths: `apps/orchestrator/orchestrator_app.py, apps/backend_orchestrator/app.py`
- code endpoints: `39`
- dependencies: `core, catalog, ifc, knowledge, ai`

| function | status | endpoints | market reference | priority |
|---|---|---|---|---|
| engine surface and integration | implemented | /api/health/engines<br>/capabilities<br>/engine/{engine_name}/{path:path}<br>/engines<br>/health<br>/jobs/submit<br>/jobs/{job_id}<br>/jobs/{job_id}/cancel<br>/legal/accept<br>/legal/commercial<br>/legal/privacy<br>/legal/product-spec<br>/legal/terms<br>/plugins/execute<br>/plugins/install<br>/plugins/list<br>/projects<br>/projects/{project_id}<br>/projects/{project_id}/export-ifc<br>/projects/{project_id}/federation<br>/projects/{project_id}/latest<br>/projects/{project_id}/load<br>/projects/{project_id}/publish<br>/projects/{project_id}/revisions<br>/projects/{project_id}/revisions/create<br>/registry<br>/registry/health<br>/simulation/city-model<br>/simulation/energy-district<br>/simulation/urban-metrics<br>/system/health<br>/system/integrity<br>/system/metrics/basic<br>/system/metrics/history<br>/system/ready<br>/tools/blender/run<br>/tools/mercurio/convert<br>/tools/mercurio/status<br>/{module}/{path:path} | SaaS integration | medium |

## knowledge

- status: `platform`
- code paths: `apps/knowledge/contracts.py, apps/knowledge/service.py`
- code endpoints: `2`
- dependencies: `catalog, ai`

| function | status | endpoints | market reference | priority |
|---|---|---|---|---|
| engine surface and integration | implemented | /knowledge/presets<br>/knowledge/summary | Knowledge base, Prompted assistance | medium |

## ai

- status: `platform`
- code paths: `apps/athena/engine_athena_app.py, apps/minerva/engine_minerva_app.py, apps/ai/materials/contracts.py`
- code endpoints: `10`
- dependencies: `knowledge, orchestrator`

| function | status | endpoints | market reference | priority |
|---|---|---|---|---|
| engine surface and integration | implemented | /ai/artifacts/{{filename}}<br>/ai/capabilities<br>/ai/health<br>/ai/info<br>/ai/jobs/queue<br>/ai/jobs/submit<br>/ai/jobs/{{job_id}}<br>/ai/materials/library<br>/ai/version<br>/capabilities | AI co-pilot | medium |

## stadium

- status: `internal`
- code paths: `apps/stadium/engine_stadium_app.py`
- code endpoints: `11`
- dependencies: `catalog, orchestrator`

| function | status | endpoints | market reference | priority |
|---|---|---|---|---|
| engine surface and integration | implemented | /capabilities<br>/stadium/capabilities<br>/stadium/courts<br>/stadium/equipment<br>/stadium/health<br>/stadium/info<br>/stadium/jobs/queue<br>/stadium/jobs/submit<br>/stadium/jobs/{{job_id}}<br>/stadium/lighting<br>/stadium/version | Sports layout workflow | medium |

## apolo

- status: `internal`
- code paths: `apps/apolo/engine_apolo_app.py`
- code endpoints: `8`
- dependencies: `catalog, orchestrator`

| function | status | endpoints | market reference | priority |
|---|---|---|---|---|
| engine surface and integration | implemented | /capabilities<br>/health<br>/solar-systems<br>/solar-systems/{system_id}<br>/solar-systems/{system_id}/calculate-efficiency<br>/solar-systems/{system_id}/inverters<br>/solar-systems/{system_id}/panels<br>/solar-systems/{system_id}/simulate-generation | Solar workflow | medium |

## athena

- status: `internal`
- code paths: `apps/athena/engine_athena_app.py`
- code endpoints: `6`
- dependencies: `ai, knowledge, orchestrator`

| function | status | endpoints | market reference | priority |
|---|---|---|---|---|
| engine surface and integration | implemented | /athena/artifacts/{{filename}}<br>/athena/capabilities<br>/athena/health<br>/athena/jobs/queue<br>/athena/jobs/submit<br>/athena/jobs/{{job_id}} | AI analysis | medium |

## minerva

- status: `internal`
- code paths: `apps/minerva/engine_minerva_app.py`
- code endpoints: `8`
- dependencies: `ai, knowledge, orchestrator`

| function | status | endpoints | market reference | priority |
|---|---|---|---|---|
| engine surface and integration | implemented | /capabilities<br>/minerva/capabilities<br>/minerva/health<br>/minerva/info<br>/minerva/jobs/queue<br>/minerva/jobs/submit<br>/minerva/jobs/{{job_id}}<br>/minerva/version | AI review | medium |

## apollo

- status: `internal`
- code paths: `apps/apollo/engine_apollo_app.py`
- code endpoints: `6`
- dependencies: `catalog, orchestrator`

| function | status | endpoints | market reference | priority |
|---|---|---|---|---|
| engine surface and integration | implemented | /apollo/artifacts/{{filename}}<br>/apollo/capabilities<br>/apollo/health<br>/apollo/jobs/queue<br>/apollo/jobs/submit<br>/apollo/jobs/{{job_id}} | Rendering workflow | medium |

## poseidon

- status: `internal`
- code paths: `apps/poseidon/engine_poseidon_app.py`
- code endpoints: `6`
- dependencies: `structural, orchestrator`

| function | status | endpoints | market reference | priority |
|---|---|---|---|---|
| engine surface and integration | implemented | /poseidon/artifacts/{{filename}}<br>/poseidon/capabilities<br>/poseidon/health<br>/poseidon/jobs/queue<br>/poseidon/jobs/submit<br>/poseidon/jobs/{{job_id}} | Structural compute | medium |

## hephaestus

- status: `internal`
- code paths: `apps/hephaestus/engine_hephaestus_app.py`
- code endpoints: `6`
- dependencies: `catalog, orchestrator, vesta`

| function | status | endpoints | market reference | priority |
|---|---|---|---|---|
| engine surface and integration | implemented | /hephaestus/artifacts/{{filename}}<br>/hephaestus/capabilities<br>/hephaestus/health<br>/hephaestus/jobs/queue<br>/hephaestus/jobs/submit<br>/hephaestus/jobs/{{job_id}} | Constructive workflow | medium |
