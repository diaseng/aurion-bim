# Module Drift Report

Generated at: `2026-03-20T16:54:25.567162Z`

## Summary

- code endpoint count: `493`
- documented endpoint count: `485`
- coverage ratio: `0.9838`
- note: `AURION_MODULOS_E_FUNCOES.md` remains heuristic and low-trust, so endpoint coverage is scored from generated/maintained docs instead.

## Modules

### vesta

- status: `product`
- code paths: `apps/vesta/engine_vesta_app.py, apps/vesta/documentation_engine.py, apps/vesta/massing_engine.py`
- code endpoints: `67`
- documented endpoints: `125`
- undocumented endpoints: `7`
  - `/vesta/background/image`
  - `/vesta/background/images`
  - `/vesta/grid/config`
  - `/vesta/walls/angled`
  - `/vesta/walls/curved`
  - `/vesta/walls/segment`
  - `/vesta/walls/vertices/update`
- doc-only endpoints: `65`
  - `/catalog/blender_pipeline.py`
  - `/catalog/catalog_contracts.py`
  - `/catalog/catalog_registry.py`
  - `/catalog/items`
  - `/catalog/items/{item_id}`
  - `/catalog/marketplace`
  - `/engine/{engine_name}/{path:path}`
  - `/legal/accept`
  - `/legal/commercial`
  - `/legal/privacy`

### structural

- status: `product`
- code paths: `apps/vulcano/engine_vulcano_app.py, apps/core/analysis_contracts.py, apps/core/revision_discipline_contracts.py`
- code endpoints: `29`
- documented endpoints: `95`
- undocumented endpoints: `0`
- doc-only endpoints: `66`
  - `/catalog/blender_pipeline.py`
  - `/catalog/catalog_contracts.py`
  - `/catalog/catalog_registry.py`
  - `/catalog/items`
  - `/catalog/items/{item_id}`
  - `/catalog/marketplace`
  - `/engine/{engine_name}/{path:path}`
  - `/legal/accept`
  - `/legal/commercial`
  - `/legal/privacy`

### hydraulic

- status: `product`
- code paths: `apps/netuno/engine_netuno_app.py, apps/core/revision_discipline_contracts.py, apps/core/analysis_contracts.py`
- code endpoints: `32`
- documented endpoints: `102`
- undocumented endpoints: `0`
- doc-only endpoints: `70`
  - `/catalog/blender_pipeline.py`
  - `/catalog/catalog_contracts.py`
  - `/catalog/catalog_registry.py`
  - `/catalog/items`
  - `/catalog/items/{item_id}`
  - `/catalog/marketplace`
  - `/engine/{engine_name}/{path:path}`
  - `/lares/furniture`
  - `/legal/accept`
  - `/legal/commercial`

### electrical

- status: `product`
- code paths: `apps/jupiter/engine_jupiter_app.py, apps/core/revision_discipline_contracts.py, apps/core/analysis_contracts.py`
- code endpoints: `39`
- documented endpoints: `115`
- undocumented endpoints: `0`
- doc-only endpoints: `76`
  - `/catalog/blender_pipeline.py`
  - `/catalog/catalog_contracts.py`
  - `/catalog/catalog_registry.py`
  - `/catalog/items`
  - `/catalog/items/{item_id}`
  - `/catalog/marketplace`
  - `/engine/{engine_name}/{path:path}`
  - `/jupiter/cables`
  - `/jupiter/cables/{{cable_id}}`
  - `/jupiter/cabos`

### interior

- status: `product`
- code paths: `apps/lares/engine_lares_app.py, apps/core/revision_discipline_contracts.py`
- code endpoints: `18`
- documented endpoints: `81`
- undocumented endpoints: `0`
- doc-only endpoints: `63`
  - `/catalog/blender_pipeline.py`
  - `/catalog/catalog_contracts.py`
  - `/catalog/catalog_registry.py`
  - `/catalog/items`
  - `/catalog/items/{item_id}`
  - `/catalog/marketplace`
  - `/engine/{engine_name}/{path:path}`
  - `/lares/capabilities`
  - `/lares/ergonomics`
  - `/lares/furniture`

### topos

- status: `product`
- code paths: `apps/topos/engine_topos_app.py, apps/topos/osm_provider.py, apps/topos/terrain_provider.py, apps/topos/environment_detection.py`
- code endpoints: `18`
- documented endpoints: `85`
- undocumented endpoints: `0`
- doc-only endpoints: `67`
  - `/catalog/blender_pipeline.py`
  - `/catalog/catalog_contracts.py`
  - `/catalog/catalog_registry.py`
  - `/catalog/items`
  - `/catalog/items/{item_id}`
  - `/catalog/marketplace`
  - `/engine/{engine_name}/{path:path}`
  - `/legal/accept`
  - `/legal/commercial`
  - `/legal/privacy`

### flora

- status: `product`
- code paths: `apps/flora/engine_flora_app.py`
- code endpoints: `13`
- documented endpoints: `76`
- undocumented endpoints: `0`
- doc-only endpoints: `63`
  - `/catalog/blender_pipeline.py`
  - `/catalog/catalog_contracts.py`
  - `/catalog/catalog_registry.py`
  - `/catalog/items`
  - `/catalog/items/{item_id}`
  - `/catalog/marketplace`
  - `/engine/{engine_name}/{path:path}`
  - `/flora/engine_flora_app.py`
  - `/legal/accept`
  - `/legal/commercial`

### naiade

- status: `product`
- code paths: `apps/naiade/engine_naiade_app.py`
- code endpoints: `17`
- documented endpoints: `81`
- undocumented endpoints: `0`
- doc-only endpoints: `64`
  - `/catalog/blender_pipeline.py`
  - `/catalog/catalog_contracts.py`
  - `/catalog/catalog_registry.py`
  - `/catalog/items`
  - `/catalog/items/{item_id}`
  - `/catalog/marketplace`
  - `/engine/{engine_name}/{path:path}`
  - `/legal/accept`
  - `/legal/commercial`
  - `/legal/privacy`

### saturno

- status: `product`
- code paths: `apps/saturno/engine_saturno_app.py, apps/saturno/mapping_engine.py, apps/saturno/sinapi_table.json`
- code endpoints: `36`
- documented endpoints: `100`
- undocumented endpoints: `1`
  - `/saturno/sinapi/regions`
- doc-only endpoints: `65`
  - `/catalog/blender_pipeline.py`
  - `/catalog/catalog_contracts.py`
  - `/catalog/catalog_registry.py`
  - `/catalog/items`
  - `/catalog/items/{item_id}`
  - `/catalog/marketplace`
  - `/engine/{engine_name}/{path:path}`
  - `/legal/accept`
  - `/legal/commercial`
  - `/legal/privacy`

### catalog

- status: `product`
- code paths: `apps/catalog/catalog_contracts.py, apps/catalog/catalog_registry.py, apps/catalog/blender_pipeline.py, catalog/catalog.json`
- code endpoints: `3`
- documented endpoints: `63`
- undocumented endpoints: `0`
- doc-only endpoints: `60`
  - `/catalog.json`
  - `/catalog/blender_pipeline.py`
  - `/catalog/catalog_contracts.py`
  - `/catalog/catalog_registry.py`
  - `/engine/{engine_name}/{path:path}`
  - `/legal/accept`
  - `/legal/commercial`
  - `/legal/privacy`
  - `/legal/product-spec`
  - `/legal/terms`

### vulcano

- status: `legacy`
- code paths: `apps/vulcano/engine_vulcano_app.py`
- code endpoints: `17`
- documented endpoints: `80`
- undocumented endpoints: `0`
- doc-only endpoints: `63`
  - `/catalog/blender_pipeline.py`
  - `/catalog/catalog_contracts.py`
  - `/catalog/catalog_registry.py`
  - `/catalog/items`
  - `/catalog/items/{item_id}`
  - `/catalog/marketplace`
  - `/engine/{engine_name}/{path:path}`
  - `/legal/accept`
  - `/legal/commercial`
  - `/legal/privacy`

### netuno

- status: `legacy`
- code paths: `apps/netuno/engine_netuno_app.py`
- code endpoints: `20`
- documented endpoints: `83`
- undocumented endpoints: `0`
- doc-only endpoints: `63`
  - `/catalog/blender_pipeline.py`
  - `/catalog/catalog_contracts.py`
  - `/catalog/catalog_registry.py`
  - `/catalog/items`
  - `/catalog/items/{item_id}`
  - `/catalog/marketplace`
  - `/engine/{engine_name}/{path:path}`
  - `/legal/accept`
  - `/legal/commercial`
  - `/legal/privacy`

### jupiter

- status: `legacy`
- code paths: `apps/jupiter/engine_jupiter_app.py`
- code endpoints: `27`
- documented endpoints: `90`
- undocumented endpoints: `0`
- doc-only endpoints: `63`
  - `/catalog/blender_pipeline.py`
  - `/catalog/catalog_contracts.py`
  - `/catalog/catalog_registry.py`
  - `/catalog/items`
  - `/catalog/items/{item_id}`
  - `/catalog/marketplace`
  - `/engine/{engine_name}/{path:path}`
  - `/jupiter/engine_jupiter_app.py`
  - `/legal/accept`
  - `/legal/commercial`

### lares

- status: `legacy`
- code paths: `apps/lares/engine_lares_app.py`
- code endpoints: `10`
- documented endpoints: `73`
- undocumented endpoints: `0`
- doc-only endpoints: `63`
  - `/catalog/blender_pipeline.py`
  - `/catalog/catalog_contracts.py`
  - `/catalog/catalog_registry.py`
  - `/catalog/items`
  - `/catalog/items/{item_id}`
  - `/catalog/marketplace`
  - `/engine/{engine_name}/{path:path}`
  - `/lares/engine_lares_app.py`
  - `/legal/accept`
  - `/legal/commercial`

### core

- status: `platform`
- code paths: `apps/core/core_app.py, apps/core/module_registry.py, apps/core/collaboration_contracts.py, apps/core/coordination_contracts.py, apps/core/review_contracts.py, apps/core/element_contracts.py, apps/core/revision_discipline_contracts.py`
- code endpoints: `28`
- documented endpoints: `72`
- undocumented endpoints: `0`
- doc-only endpoints: `44`
  - `/catalog/blender_pipeline.py`
  - `/catalog/catalog_contracts.py`
  - `/catalog/catalog_registry.py`
  - `/catalog/items`
  - `/catalog/items/{item_id}`
  - `/catalog/marketplace`
  - `/core/analysis_contracts.py`
  - `/core/collaboration_contracts.py`
  - `/core/coordination_contracts.py`
  - `/core/core_app.py`

### orchestrator

- status: `platform`
- code paths: `apps/orchestrator/orchestrator_app.py, apps/backend_orchestrator/app.py`
- code endpoints: `39`
- documented endpoints: `77`
- undocumented endpoints: `0`
- doc-only endpoints: `38`
  - `/catalog/blender_pipeline.py`
  - `/catalog/catalog_contracts.py`
  - `/catalog/catalog_registry.py`
  - `/catalog/items`
  - `/catalog/items/{item_id}`
  - `/catalog/marketplace`
  - `/orchestrator/orchestrator_app.py`
  - `/projects/{project_id}/collaboration`
  - `/projects/{project_id}/collaboration/lock`
  - `/projects/{project_id}/collaboration/locks`

### ifc

- status: `platform`
- code paths: `apps/ifc/contracts.py, apps/mercurio/engine_mercurio_app.py`
- code endpoints: `17`
- documented endpoints: `79`
- undocumented endpoints: `0`
- doc-only endpoints: `62`
  - `/catalog/blender_pipeline.py`
  - `/catalog/catalog_contracts.py`
  - `/catalog/catalog_registry.py`
  - `/catalog/items`
  - `/catalog/items/{item_id}`
  - `/catalog/marketplace`
  - `/engine/{engine_name}/{path:path}`
  - `/ifc/contracts.py`
  - `/legal/accept`
  - `/legal/commercial`

### knowledge

- status: `platform`
- code paths: `apps/knowledge/contracts.py, apps/knowledge/service.py`
- code endpoints: `2`
- documented endpoints: `74`
- undocumented endpoints: `0`
- doc-only endpoints: `72`
  - `/capabilities`
  - `/catalog/blender_pipeline.py`
  - `/catalog/catalog_contracts.py`
  - `/catalog/catalog_registry.py`
  - `/catalog/items`
  - `/catalog/items/{item_id}`
  - `/catalog/marketplace`
  - `/engine/{engine_name}/{path:path}`
  - `/knowledge/contracts.py`
  - `/knowledge/service.py`

### ai

- status: `platform`
- code paths: `apps/athena/engine_athena_app.py, apps/minerva/engine_minerva_app.py, apps/ai/materials/contracts.py`
- code endpoints: `10`
- documented endpoints: `102`
- undocumented endpoints: `0`
- doc-only endpoints: `92`
  - `/ai/materials/contracts.py`
  - `/athena/artifacts/{{filename}}`
  - `/athena/capabilities`
  - `/athena/health`
  - `/athena/jobs/queue`
  - `/athena/jobs/submit`
  - `/athena/jobs/{{job_id}}`
  - `/catalog/blender_pipeline.py`
  - `/catalog/catalog_contracts.py`
  - `/catalog/catalog_registry.py`

### stadium

- status: `internal`
- code paths: `apps/stadium/engine_stadium_app.py`
- code endpoints: `11`
- documented endpoints: `74`
- undocumented endpoints: `0`
- doc-only endpoints: `63`
  - `/catalog/blender_pipeline.py`
  - `/catalog/catalog_contracts.py`
  - `/catalog/catalog_registry.py`
  - `/catalog/items`
  - `/catalog/items/{item_id}`
  - `/catalog/marketplace`
  - `/engine/{engine_name}/{path:path}`
  - `/legal/accept`
  - `/legal/commercial`
  - `/legal/privacy`

### apolo

- status: `internal`
- code paths: `apps/apolo/engine_apolo_app.py`
- code endpoints: `8`
- documented endpoints: `71`
- undocumented endpoints: `0`
- doc-only endpoints: `63`
  - `/apolo/engine_apolo_app.py`
  - `/catalog/blender_pipeline.py`
  - `/catalog/catalog_contracts.py`
  - `/catalog/catalog_registry.py`
  - `/catalog/items`
  - `/catalog/items/{item_id}`
  - `/catalog/marketplace`
  - `/engine/{engine_name}/{path:path}`
  - `/legal/accept`
  - `/legal/commercial`

### athena

- status: `internal`
- code paths: `apps/athena/engine_athena_app.py`
- code endpoints: `6`
- documented endpoints: `69`
- undocumented endpoints: `0`
- doc-only endpoints: `63`
  - `/athena/engine_athena_app.py`
  - `/catalog/blender_pipeline.py`
  - `/catalog/catalog_contracts.py`
  - `/catalog/catalog_registry.py`
  - `/catalog/items`
  - `/catalog/items/{item_id}`
  - `/catalog/marketplace`
  - `/engine/{engine_name}/{path:path}`
  - `/legal/accept`
  - `/legal/commercial`

### minerva

- status: `internal`
- code paths: `apps/minerva/engine_minerva_app.py`
- code endpoints: `8`
- documented endpoints: `71`
- undocumented endpoints: `0`
- doc-only endpoints: `63`
  - `/catalog/blender_pipeline.py`
  - `/catalog/catalog_contracts.py`
  - `/catalog/catalog_registry.py`
  - `/catalog/items`
  - `/catalog/items/{item_id}`
  - `/catalog/marketplace`
  - `/engine/{engine_name}/{path:path}`
  - `/legal/accept`
  - `/legal/commercial`
  - `/legal/privacy`

### apollo

- status: `internal`
- code paths: `apps/apollo/engine_apollo_app.py`
- code endpoints: `6`
- documented endpoints: `69`
- undocumented endpoints: `0`
- doc-only endpoints: `63`
  - `/apollo/engine_apollo_app.py`
  - `/catalog/blender_pipeline.py`
  - `/catalog/catalog_contracts.py`
  - `/catalog/catalog_registry.py`
  - `/catalog/items`
  - `/catalog/items/{item_id}`
  - `/catalog/marketplace`
  - `/engine/{engine_name}/{path:path}`
  - `/legal/accept`
  - `/legal/commercial`

### poseidon

- status: `internal`
- code paths: `apps/poseidon/engine_poseidon_app.py`
- code endpoints: `6`
- documented endpoints: `69`
- undocumented endpoints: `0`
- doc-only endpoints: `63`
  - `/catalog/blender_pipeline.py`
  - `/catalog/catalog_contracts.py`
  - `/catalog/catalog_registry.py`
  - `/catalog/items`
  - `/catalog/items/{item_id}`
  - `/catalog/marketplace`
  - `/engine/{engine_name}/{path:path}`
  - `/legal/accept`
  - `/legal/commercial`
  - `/legal/privacy`

### hephaestus

- status: `internal`
- code paths: `apps/hephaestus/engine_hephaestus_app.py`
- code endpoints: `6`
- documented endpoints: `69`
- undocumented endpoints: `0`
- doc-only endpoints: `63`
  - `/catalog/blender_pipeline.py`
  - `/catalog/catalog_contracts.py`
  - `/catalog/catalog_registry.py`
  - `/catalog/items`
  - `/catalog/items/{item_id}`
  - `/catalog/marketplace`
  - `/engine/{engine_name}/{path:path}`
  - `/hephaestus/engine_hephaestus_app.py`
  - `/legal/accept`
  - `/legal/commercial`

