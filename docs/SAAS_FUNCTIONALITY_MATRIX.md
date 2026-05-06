# AURION BIM - MARKET FUNCTIONALITY MATRIX

Generated at: `2026-03-20T12:18:11.170835Z`

- endpoint coverage before: `0.4874`
- endpoint coverage after: `0.4874`
- expanded SINAPI families: `283`
- catalog technical enrichment ratio: `1.0`

| module | implemented | partial | missing | legacy | code endpoints |
|---|---|---|---|---|---|
| vesta | 9 | 0 | 0 | 0 | 54 |
| structural | 4 | 0 | 0 | 0 | 29 |
| hydraulic | 3 | 1 | 0 | 0 | 32 |
| electrical | 4 | 0 | 0 | 0 | 39 |
| interior | 0 | 3 | 0 | 0 | 18 |
| topos | 3 | 1 | 0 | 0 | 15 |
| flora | 3 | 0 | 0 | 0 | 13 |
| naiade | 2 | 1 | 0 | 0 | 17 |
| saturno | 4 | 0 | 0 | 0 | 35 |
| catalog | 3 | 0 | 0 | 0 | 3 |
| ifc | 1 | 0 | 0 | 0 | 17 |
| core | 1 | 0 | 0 | 0 | 28 |
| orchestrator | 1 | 0 | 0 | 0 | 39 |
| knowledge | 1 | 0 | 0 | 0 | 2 |
| ai | 1 | 0 | 0 | 0 | 10 |
| stadium | 1 | 0 | 0 | 0 | 11 |
| apolo | 1 | 0 | 0 | 0 | 8 |
| athena | 1 | 0 | 0 | 0 | 6 |
| minerva | 1 | 0 | 0 | 0 | 8 |
| apollo | 1 | 0 | 0 | 0 | 6 |
| poseidon | 1 | 0 | 0 | 0 | 6 |
| hephaestus | 1 | 0 | 0 | 0 | 6 |

## Endpoint Registry

### vesta

- `/capabilities`
- `/health`
- `/vesta/capabilities`
- `/vesta/constraints`
- `/vesta/constraints/add`
- `/vesta/constraints/remove`
- `/vesta/demo/metrics`
- `/vesta/documentation/generate`
- `/vesta/doors`
- `/vesta/doors/{door_id}`
- `/vesta/families`
- `/vesta/families/{family_id}`
- `/vesta/grids`
- `/vesta/grids/{grid_id}`
- `/vesta/health`
- `/vesta/hooks/build`
- `/vesta/icon.svg`
- `/vesta/info`
- `/vesta/jobs/queue`
- `/vesta/jobs/submit`
- `/vesta/jobs/{job_id}`
- `/vesta/levels`
- `/vesta/levels/{level_id}`
- `/vesta/library/catalog`
- `/vesta/library/placements`
- `/vesta/library/placements/{placement_id}`
- `/vesta/massing/clear`
- `/vesta/massing/generate-building`
- `/vesta/massing/reset`
- `/vesta/phases`
- `/vesta/phases/{phase_id}`
- `/vesta/projects/{project_id}/load`
- `/vesta/projects/{project_id}/publish`
- `/vesta/roofs`
- `/vesta/roofs/{roof_id}`
- `/vesta/rooms`
- `/vesta/rooms/{room_id}`
- `/vesta/scene/from_mercurio_import`
- `/vesta/scene/graph`
- `/vesta/scene/ifc`
- `/vesta/scene/quantities`
- `/vesta/scene/summary`
- `/vesta/slabs`
- `/vesta/slabs/auto`
- `/vesta/slabs/auto_from_walls`
- `/vesta/slabs/{slab_id}`
- `/vesta/stairs`
- `/vesta/stairs/{stair_id}`
- `/vesta/version`
- `/vesta/walls`
- `/vesta/walls/update`
- `/vesta/walls/{wall_id}`
- `/vesta/windows`
- `/vesta/windows/{window_id}`

### structural

- `/`
- `/projects/{project_id}/revisions/{revision_id}/analysis/electrical`
- `/projects/{project_id}/revisions/{revision_id}/analysis/hydraulic`
- `/projects/{project_id}/revisions/{revision_id}/analysis/interior`
- `/projects/{project_id}/revisions/{revision_id}/analysis/structural`
- `/projects/{project_id}/revisions/{revision_id}/electrical/circuits`
- `/projects/{project_id}/revisions/{revision_id}/electrical/condutos`
- `/projects/{project_id}/revisions/{revision_id}/electrical/dimensioning`
- `/projects/{project_id}/revisions/{revision_id}/electrical/materials`
- `/projects/{project_id}/revisions/{revision_id}/electrical/points`
- `/projects/{project_id}/revisions/{revision_id}/hydraulic/network`
- `/projects/{project_id}/revisions/{revision_id}/interior/layout`
- `/projects/{project_id}/revisions/{revision_id}/structural/analysis`
- `/structural/artifacts/{{filename}}`
- `/structural/beams`
- `/structural/beams/{{beam_id}}`
- `/structural/capabilities`
- `/structural/columns`
- `/structural/columns/{{column_id}}`
- `/structural/foundations`
- `/structural/foundations/{{foundation_id}}`
- `/structural/fundacoes`
- `/structural/health`
- `/structural/integration/vesta_geometry`
- `/structural/jobs/submit`
- `/structural/jobs/{{job_id}}`
- `/structural/pilares`
- `/structural/structural/summary`
- `/structural/vigas`

### hydraulic

- `/`
- `/hydraulic/artifacts/{{filename}}`
- `/hydraulic/bombas`
- `/hydraulic/capabilities`
- `/hydraulic/conexoes`
- `/hydraulic/connections`
- `/hydraulic/connections/{{connection_id}}`
- `/hydraulic/health`
- `/hydraulic/hydraulic/summary`
- `/hydraulic/integration/water_features`
- `/hydraulic/jobs/submit`
- `/hydraulic/jobs/{{job_id}}`
- `/hydraulic/pipes`
- `/hydraulic/pipes/{{pipe_id}}`
- `/hydraulic/pumps`
- `/hydraulic/pumps/{{pump_id}}`
- `/hydraulic/reservatorios`
- `/hydraulic/reservoirs`
- `/hydraulic/reservoirs/{{reservoir_id}}`
- `/hydraulic/tubulacoes`
- `/projects/{project_id}/revisions/{revision_id}/analysis/electrical`
- `/projects/{project_id}/revisions/{revision_id}/analysis/hydraulic`
- `/projects/{project_id}/revisions/{revision_id}/analysis/interior`
- `/projects/{project_id}/revisions/{revision_id}/analysis/structural`
- `/projects/{project_id}/revisions/{revision_id}/electrical/circuits`
- `/projects/{project_id}/revisions/{revision_id}/electrical/condutos`
- `/projects/{project_id}/revisions/{revision_id}/electrical/dimensioning`
- `/projects/{project_id}/revisions/{revision_id}/electrical/materials`
- `/projects/{project_id}/revisions/{revision_id}/electrical/points`
- `/projects/{project_id}/revisions/{revision_id}/hydraulic/network`
- `/projects/{project_id}/revisions/{revision_id}/interior/layout`
- `/projects/{project_id}/revisions/{revision_id}/structural/analysis`

### electrical

- `/capabilities`
- `/electrical/cables`
- `/electrical/cables/{{cable_id}}`
- `/electrical/cabos`
- `/electrical/capabilities`
- `/electrical/conduits`
- `/electrical/conduits/{{conduit_id}}`
- `/electrical/electrical/summary`
- `/electrical/eletrodutos`
- `/electrical/health`
- `/electrical/info`
- `/electrical/integration/water_areas`
- `/electrical/jobs/queue`
- `/electrical/jobs/submit`
- `/electrical/jobs/{{job_id}}`
- `/electrical/lights`
- `/electrical/lights/{{light_id}}`
- `/electrical/luminarias`
- `/electrical/outlets`
- `/electrical/outlets/{{outlet_id}}`
- `/electrical/panels`
- `/electrical/panels/{{panel_id}}`
- `/electrical/quadros`
- `/electrical/spda`
- `/electrical/spda/{{spda_id}}`
- `/electrical/tomadas`
- `/electrical/version`
- `/projects/{project_id}/revisions/{revision_id}/analysis/electrical`
- `/projects/{project_id}/revisions/{revision_id}/analysis/hydraulic`
- `/projects/{project_id}/revisions/{revision_id}/analysis/interior`
- `/projects/{project_id}/revisions/{revision_id}/analysis/structural`
- `/projects/{project_id}/revisions/{revision_id}/electrical/circuits`
- `/projects/{project_id}/revisions/{revision_id}/electrical/condutos`
- `/projects/{project_id}/revisions/{revision_id}/electrical/dimensioning`
- `/projects/{project_id}/revisions/{revision_id}/electrical/materials`
- `/projects/{project_id}/revisions/{revision_id}/electrical/points`
- `/projects/{project_id}/revisions/{revision_id}/hydraulic/network`
- `/projects/{project_id}/revisions/{revision_id}/interior/layout`
- `/projects/{project_id}/revisions/{revision_id}/structural/analysis`

### interior

- `/capabilities`
- `/interior/capabilities`
- `/interior/ergonomics`
- `/interior/furniture`
- `/interior/health`
- `/interior/info`
- `/interior/jobs/queue`
- `/interior/jobs/submit`
- `/interior/jobs/{{job_id}}`
- `/interior/version`
- `/projects/{project_id}/revisions/{revision_id}/electrical/circuits`
- `/projects/{project_id}/revisions/{revision_id}/electrical/condutos`
- `/projects/{project_id}/revisions/{revision_id}/electrical/dimensioning`
- `/projects/{project_id}/revisions/{revision_id}/electrical/materials`
- `/projects/{project_id}/revisions/{revision_id}/electrical/points`
- `/projects/{project_id}/revisions/{revision_id}/hydraulic/network`
- `/projects/{project_id}/revisions/{revision_id}/interior/layout`
- `/projects/{project_id}/revisions/{revision_id}/structural/analysis`

### topos

- `/capabilities`
- `/topos/capabilities`
- `/topos/demo/metrics`
- `/topos/environment/detect`
- `/topos/excavation`
- `/topos/health`
- `/topos/info`
- `/topos/jobs/queue`
- `/topos/jobs/submit`
- `/topos/jobs/{{job_id}}`
- `/topos/map/tiles`
- `/topos/osm/context`
- `/topos/terrain`
- `/topos/terrain/import`
- `/topos/version`

### flora

- `/capabilities`
- `/flora/capabilities`
- `/flora/health`
- `/flora/info`
- `/flora/irrigation`
- `/flora/jobs/queue`
- `/flora/jobs/submit`
- `/flora/jobs/{{job_id}}`
- `/flora/plant-database`
- `/flora/plant-database/{{plant_id}}`
- `/flora/plants`
- `/flora/terrain`
- `/flora/version`

### naiade

- `/capabilities`
- `/naiade/capabilities`
- `/naiade/health`
- `/naiade/info`
- `/naiade/integration/infra`
- `/naiade/jobs/queue`
- `/naiade/jobs/submit`
- `/naiade/jobs/{{job_id}}`
- `/naiade/lakes`
- `/naiade/pools`
- `/naiade/pools/{{pool_id}}`
- `/naiade/spas`
- `/naiade/spas/{{spa_id}}`
- `/naiade/version`
- `/naiade/water-features`
- `/naiade/water-features/{{feature_id}}`
- `/naiade/water/summary`

### saturno

- `/capabilities`
- `/cost/estimate/from-project`
- `/saturno/artifacts/{{filename}}`
- `/saturno/budget/estimate`
- `/saturno/budget/from_scene`
- `/saturno/budget/from_vesta`
- `/saturno/capabilities`
- `/saturno/catalog/upsert`
- `/saturno/cost/compute`
- `/saturno/cost/estimate/from-project`
- `/saturno/estimate/from_ifc`
- `/saturno/estimate/from_scene_spec`
- `/saturno/health`
- `/saturno/info`
- `/saturno/jobs/queue`
- `/saturno/jobs/submit`
- `/saturno/jobs/{{job_id}}`
- `/saturno/pricebook`
- `/saturno/projects/{project_id}/load`
- `/saturno/projects/{project_id}/publish`
- `/saturno/sinapi/by-family`
- `/saturno/sinapi/compositions/search`
- `/saturno/sinapi/compositions/{{composition_code}}`
- `/saturno/sinapi/coverage/report`
- `/saturno/sinapi/families`
- `/saturno/sinapi/family/{{family_type}}`
- `/saturno/sinapi/ingest`
- `/saturno/sinapi/item/{{code}}`
- `/saturno/sinapi/months`
- `/saturno/sinapi/price`
- `/saturno/sinapi/reload`
- `/saturno/sinapi/search`
- `/saturno/sinapi/status`
- `/saturno/sinapi/ufs`
- `/saturno/version`

### catalog

- `/catalog/items`
- `/catalog/items/{item_id}`
- `/catalog/marketplace`

### ifc

- `/capabilities`
- `/ifc/capabilities`
- `/ifc/health`
- `/ifc/import/ifc`
- `/ifc/importIFC`
- `/ifc/imports/{{import_id}}`
- `/ifc/imports/{{import_id}}/manifest`
- `/ifc/info`
- `/ifc/jobs/queue`
- `/ifc/jobs/submit`
- `/ifc/jobs/{{job_id}}`
- `/ifc/version`
- `/mercurio/projects/{project_id}/load`
- `/mercurio/projects/{project_id}/publish`
- `/projects/{project_id}/revisions/{revision_id}/ifc/import`
- `/tools/mercurio/convert`
- `/tools/mercurio/status`

### core

- `/capabilities`
- `/health`
- `/projects/{project_id}/collaboration`
- `/projects/{project_id}/collaboration/lock`
- `/projects/{project_id}/collaboration/locks`
- `/projects/{project_id}/collaboration/locks/{element_id}`
- `/projects/{project_id}/collaboration/session`
- `/projects/{project_id}/collaboration/session/{user_id}`
- `/projects/{project_id}/reviews`
- `/projects/{project_id}/reviews/approve`
- `/projects/{project_id}/reviews/assign`
- `/projects/{project_id}/reviews/comments`
- `/projects/{project_id}/reviews/request-changes`
- `/projects/{project_id}/revisions/{revision_id}/coordination/clashes`
- `/projects/{project_id}/revisions/{revision_id}/coordination/clashes/{clash_id}/ignore`
- `/projects/{project_id}/revisions/{revision_id}/coordination/clashes/{clash_id}/resolve`
- `/projects/{project_id}/revisions/{revision_id}/coordination/clashes/{clash_id}/review`
- `/projects/{project_id}/revisions/{revision_id}/coordination/run`
- `/projects/{project_id}/revisions/{revision_id}/electrical/circuits`
- `/projects/{project_id}/revisions/{revision_id}/electrical/condutos`
- `/projects/{project_id}/revisions/{revision_id}/electrical/dimensioning`
- `/projects/{project_id}/revisions/{revision_id}/electrical/materials`
- `/projects/{project_id}/revisions/{revision_id}/electrical/points`
- `/projects/{project_id}/revisions/{revision_id}/elements/update`
- `/projects/{project_id}/revisions/{revision_id}/hydraulic/network`
- `/projects/{project_id}/revisions/{revision_id}/interior/layout`
- `/projects/{project_id}/revisions/{revision_id}/structural/analysis`
- `/system/modules`

### orchestrator

- `/api/health/engines`
- `/capabilities`
- `/engine/{engine_name}/{path:path}`
- `/engines`
- `/health`
- `/jobs/submit`
- `/jobs/{job_id}`
- `/jobs/{job_id}/cancel`
- `/legal/accept`
- `/legal/commercial`
- `/legal/privacy`
- `/legal/product-spec`
- `/legal/terms`
- `/plugins/execute`
- `/plugins/install`
- `/plugins/list`
- `/projects`
- `/projects/{project_id}`
- `/projects/{project_id}/export-ifc`
- `/projects/{project_id}/federation`
- `/projects/{project_id}/latest`
- `/projects/{project_id}/load`
- `/projects/{project_id}/publish`
- `/projects/{project_id}/revisions`
- `/projects/{project_id}/revisions/create`
- `/registry`
- `/registry/health`
- `/simulation/city-model`
- `/simulation/energy-district`
- `/simulation/urban-metrics`
- `/system/health`
- `/system/integrity`
- `/system/metrics/basic`
- `/system/metrics/history`
- `/system/ready`
- `/tools/blender/run`
- `/tools/mercurio/convert`
- `/tools/mercurio/status`
- `/{module}/{path:path}`

### knowledge

- `/knowledge/presets`
- `/knowledge/summary`

### ai

- `/ai/artifacts/{{filename}}`
- `/ai/capabilities`
- `/ai/health`
- `/ai/info`
- `/ai/jobs/queue`
- `/ai/jobs/submit`
- `/ai/jobs/{{job_id}}`
- `/ai/materials/library`
- `/ai/version`
- `/capabilities`

### stadium

- `/capabilities`
- `/stadium/capabilities`
- `/stadium/courts`
- `/stadium/equipment`
- `/stadium/health`
- `/stadium/info`
- `/stadium/jobs/queue`
- `/stadium/jobs/submit`
- `/stadium/jobs/{{job_id}}`
- `/stadium/lighting`
- `/stadium/version`

### apolo

- `/capabilities`
- `/health`
- `/solar-systems`
- `/solar-systems/{system_id}`
- `/solar-systems/{system_id}/calculate-efficiency`
- `/solar-systems/{system_id}/inverters`
- `/solar-systems/{system_id}/panels`
- `/solar-systems/{system_id}/simulate-generation`

### athena

- `/athena/artifacts/{{filename}}`
- `/athena/capabilities`
- `/athena/health`
- `/athena/jobs/queue`
- `/athena/jobs/submit`
- `/athena/jobs/{{job_id}}`

### minerva

- `/capabilities`
- `/minerva/capabilities`
- `/minerva/health`
- `/minerva/info`
- `/minerva/jobs/queue`
- `/minerva/jobs/submit`
- `/minerva/jobs/{{job_id}}`
- `/minerva/version`

### apollo

- `/apollo/artifacts/{{filename}}`
- `/apollo/capabilities`
- `/apollo/health`
- `/apollo/jobs/queue`
- `/apollo/jobs/submit`
- `/apollo/jobs/{{job_id}}`

### poseidon

- `/poseidon/artifacts/{{filename}}`
- `/poseidon/capabilities`
- `/poseidon/health`
- `/poseidon/jobs/queue`
- `/poseidon/jobs/submit`
- `/poseidon/jobs/{{job_id}}`

### hephaestus

- `/hephaestus/artifacts/{{filename}}`
- `/hephaestus/capabilities`
- `/hephaestus/health`
- `/hephaestus/jobs/queue`
- `/hephaestus/jobs/submit`
- `/hephaestus/jobs/{{job_id}}`
