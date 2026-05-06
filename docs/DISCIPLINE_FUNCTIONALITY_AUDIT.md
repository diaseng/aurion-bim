# Discipline Functionality Audit

Generated at: `2026-03-20T12:18:11.172352Z`

## Product modules

### vesta

- `implemented`: walls multilayer -> /vesta/walls, /vesta/walls/update, /vesta/walls/{wall_id}
- `implemented`: hosted doors/windows -> /vesta/doors, /vesta/doors/{door_id}, /vesta/windows, /vesta/windows/{window_id}
- `implemented`: roofs -> /vesta/roofs, /vesta/roofs/{roof_id}
- `implemented`: stairs -> /vesta/stairs, /vesta/stairs/{stair_id}
- `implemented`: levels and grids -> /vesta/scene/summary
- `implemented`: rooms -> /vesta/scene/quantities, /vesta/scene/summary
- `implemented`: massing to building -> /vesta/massing/clear, /vesta/massing/generate-building, /vesta/massing/reset
- `implemented`: documentation generate -> /vesta/documentation/generate
- `implemented`: library placements -> /vesta/library/catalog, /vesta/library/placements, /vesta/library/placements/{placement_id}

### structural

- `implemented`: beams columns foundations -> /projects/{project_id}/revisions/{revision_id}/structural/analysis
- `implemented`: pre-dimensioning -> /projects/{project_id}/revisions/{revision_id}/structural/analysis
- `implemented`: load path explainability -> /projects/{project_id}/revisions/{revision_id}/analysis/structural
- `implemented`: NBR 6118 validation -> /projects/{project_id}/revisions/{revision_id}/analysis/structural

### hydraulic

- `implemented`: water network -> /projects/{project_id}/revisions/{revision_id}/hydraulic/network
- `implemented`: sewage and rain separation -> /projects/{project_id}/revisions/{revision_id}/hydraulic/network
- `implemented`: pressure and slope hints -> /projects/{project_id}/revisions/{revision_id}/analysis/hydraulic
- `partial`: fixture presets brasileiros -> /catalog/items, /lares/furniture

### electrical

- `implemented`: points circuits conduits -> /projects/{project_id}/revisions/{revision_id}/electrical/circuits, /projects/{project_id}/revisions/{revision_id}/electrical/condutos, /projects/{project_id}/revisions/{revision_id}/electrical/points
- `implemented`: circuit auto-design -> /projects/{project_id}/revisions/{revision_id}/electrical/circuits
- `implemented`: cable sizing and breaker suggestions -> /projects/{project_id}/revisions/{revision_id}/electrical/dimensioning
- `implemented`: NBR 5410 issue messages -> /projects/{project_id}/revisions/{revision_id}/analysis/electrical

### interior

- `partial`: furniture placement -> /catalog/items, /lares/furniture
- `partial`: room presets -> /lares/ergonomics
- `partial`: kitchen bathroom bedroom office templates -> /lares/ergonomics

### topos

- `implemented`: osm context terrain import -> /topos/terrain, /topos/terrain/import
- `implemented`: environment detect -> /topos/environment/detect
- `partial`: geo anchoring and geoSession persistence -> /topos/geosession
- `implemented`: cut fill hooks -> /topos/excavation

### flora

- `implemented`: plant database and groups -> /flora/plants
- `implemented`: irrigation grouping -> /flora/irrigation
- `implemented`: terrain integration -> /flora/terrain

### naiade

- `implemented`: pools spas lakes -> /naiade/water-features, /naiade/water-features/{{feature_id}}
- `implemented`: hydraulic and topos integration -> /naiade/water-features, /naiade/water-features/{{feature_id}}
- `partial`: waterproofing cost hooks -> /saturno/cost/estimate/from-project

### saturno

- `implemented`: cost estimate from project -> /saturno/cost/estimate/from-project
- `implemented`: by-family sinapi mapping -> /saturno/sinapi/by-family, /saturno/sinapi/families
- `implemented`: coverage and missing mapping hints -> /saturno/sinapi/coverage/report
- `implemented`: scene and vesta estimation -> /saturno/budget/from_scene, /saturno/budget/from_vesta

### catalog

- `implemented`: family search and filters -> /catalog/items, /catalog/items/{item_id}, /catalog/marketplace
- `implemented`: technical sheet rendering -> /catalog/items/{item_id}
- `implemented`: marketplace presentation -> /catalog/marketplace
