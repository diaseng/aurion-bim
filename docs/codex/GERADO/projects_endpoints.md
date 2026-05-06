# PROJECTS endpoints

Generated at: 2026-04-10T13:06:36.629233+00:00
Total unique endpoints: 58

| Method | Path | Module | Source file | Occurrences |
|---|---|---|---|---|
| GET | `/projects` | projects | `apps/backend_orchestrator/app.py:639` | 2 |
| POST | `/projects` | projects | `apps/backend_orchestrator/app.py:592` | 3 |
| DELETE | `/projects/{project_id}` | projects | `apps/backend_orchestrator/app.py:821` | 1 |
| GET | `/projects/{project_id}` | projects | `apps/backend_orchestrator/app.py:649` | 3 |
| PATCH | `/projects/{project_id}` | projects | `apps/orchestrator_app.py:1128` | 1 |
| PUT | `/projects/{project_id}` | projects | `apps/backend_orchestrator/app.py:812` | 1 |
| GET | `/projects/{project_id}/collaboration` | projects | `apps/core/collaboration_contracts.py:40` | 1 |
| DELETE | `/projects/{project_id}/collaboration/lock` | projects | `apps/core/collaboration_contracts.py:102` | 1 |
| POST | `/projects/{project_id}/collaboration/lock` | projects | `apps/core/collaboration_contracts.py:92` | 1 |
| POST | `/projects/{project_id}/collaboration/locks` | projects | `apps/core/collaboration_contracts.py:87` | 1 |
| DELETE | `/projects/{project_id}/collaboration/locks/{element_id}` | projects | `apps/core/collaboration_contracts.py:97` | 1 |
| POST | `/projects/{project_id}/collaboration/session` | projects | `apps/core/collaboration_contracts.py:45` | 1 |
| DELETE | `/projects/{project_id}/collaboration/session/{user_id}` | projects | `apps/core/collaboration_contracts.py:56` | 1 |
| GET | `/projects/{project_id}/constraints` | projects | `apps/kernel/endpoints_parametric.py:293` | 1 |
| POST | `/projects/{project_id}/constraints/solve` | projects | `apps/kernel/endpoints_parametric.py:328` | 1 |
| GET | `/projects/{project_id}/disciplines/{discipline}/elements` | projects | `apps/kernel/endpoints_parametric.py:393` | 1 |
| GET | `/projects/{project_id}/disciplines/{discipline}/quantities` | projects | `apps/kernel/endpoints_parametric.py:422` | 1 |
| POST | `/projects/{project_id}/disciplines/{discipline}/validate` | projects | `apps/kernel/endpoints_parametric.py:444` | 1 |
| GET | `/projects/{project_id}/elements` | projects | `apps/kernel/endpoints_parametric.py:104` | 1 |
| POST | `/projects/{project_id}/elements` | projects | `apps/kernel/endpoints_parametric.py:134` | 1 |
| DELETE | `/projects/{project_id}/elements/{element_id}` | projects | `apps/kernel/endpoints_parametric.py:245` | 1 |
| PUT | `/projects/{project_id}/elements/{element_id}` | projects | `apps/kernel/endpoints_parametric.py:187` | 1 |
| POST | `/projects/{project_id}/export-ifc` | projects | `apps/backend_orchestrator/app.py:754` | 2 |
| GET | `/projects/{project_id}/federation` | projects | `apps/backend_orchestrator/app.py:711` | 2 |
| GET | `/projects/{project_id}/latest` | projects | `apps/backend_orchestrator/app.py:659` | 2 |
| POST | `/projects/{project_id}/load` | projects | `apps/orchestrator/orchestrator_app.py:882` | 1 |
| POST | `/projects/{project_id}/publish` | projects | `apps/orchestrator/orchestrator_app.py:894` | 1 |
| GET | `/projects/{project_id}/quantities` | projects | `apps/kernel/endpoints_parametric.py:353` | 1 |
| GET | `/projects/{project_id}/reviews` | projects | `apps/core/review_contracts.py:55` | 1 |
| POST | `/projects/{project_id}/reviews/approve` | projects | `apps/core/review_contracts.py:86` | 1 |
| POST | `/projects/{project_id}/reviews/assign` | projects | `apps/core/review_contracts.py:120` | 1 |
| POST | `/projects/{project_id}/reviews/comments` | projects | `apps/core/review_contracts.py:63` | 1 |
| POST | `/projects/{project_id}/reviews/request-changes` | projects | `apps/core/review_contracts.py:103` | 1 |
| GET | `/projects/{project_id}/revisions` | projects | `apps/backend_orchestrator/app.py:679` | 2 |
| POST | `/projects/{project_id}/revisions/create` | projects | `apps/backend_orchestrator/app.py:689` | 2 |
| GET | `/projects/{project_id}/revisions/{revision_id}/analysis/electrical` | projects | `apps/core/analysis_contracts.py:25` | 1 |
| GET | `/projects/{project_id}/revisions/{revision_id}/analysis/hydraulic` | projects | `apps/core/analysis_contracts.py:30` | 1 |
| GET | `/projects/{project_id}/revisions/{revision_id}/analysis/interior` | projects | `apps/core/analysis_contracts.py:40` | 1 |
| GET | `/projects/{project_id}/revisions/{revision_id}/analysis/structural` | projects | `apps/core/analysis_contracts.py:35` | 1 |
| GET | `/projects/{project_id}/revisions/{revision_id}/coordination/clashes` | projects | `apps/core/coordination_contracts.py:31` | 1 |
| POST | `/projects/{project_id}/revisions/{revision_id}/coordination/clashes/{clash_id}/ignore` | projects | `apps/core/coordination_contracts.py:62` | 1 |
| POST | `/projects/{project_id}/revisions/{revision_id}/coordination/clashes/{clash_id}/resolve` | projects | `apps/core/coordination_contracts.py:47` | 1 |
| POST | `/projects/{project_id}/revisions/{revision_id}/coordination/clashes/{clash_id}/review` | projects | `apps/core/coordination_contracts.py:77` | 1 |
| POST | `/projects/{project_id}/revisions/{revision_id}/coordination/run` | projects | `apps/core/coordination_contracts.py:36` | 1 |
| GET | `/projects/{project_id}/revisions/{revision_id}/electrical/circuits` | projects | `apps/core/revision_discipline_contracts.py:1489` | 1 |
| POST | `/projects/{project_id}/revisions/{revision_id}/electrical/circuits` | projects | `apps/core/revision_discipline_contracts.py:1494` | 1 |
| POST | `/projects/{project_id}/revisions/{revision_id}/electrical/condutos` | projects | `apps/core/revision_discipline_contracts.py:1504` | 1 |
| POST | `/projects/{project_id}/revisions/{revision_id}/electrical/dimensioning` | projects | `apps/core/revision_discipline_contracts.py:1509` | 1 |
| GET | `/projects/{project_id}/revisions/{revision_id}/electrical/materials` | projects | `apps/core/revision_discipline_contracts.py:1514` | 1 |
| POST | `/projects/{project_id}/revisions/{revision_id}/electrical/points` | projects | `apps/core/revision_discipline_contracts.py:1499` | 1 |
| POST | `/projects/{project_id}/revisions/{revision_id}/elements/update` | projects | `apps/core/element_contracts.py:36` | 1 |
| GET | `/projects/{project_id}/revisions/{revision_id}/hydraulic/network` | projects | `apps/core/revision_discipline_contracts.py:1519` | 1 |
| POST | `/projects/{project_id}/revisions/{revision_id}/hydraulic/network` | projects | `apps/core/revision_discipline_contracts.py:1524` | 1 |
| POST | `/projects/{project_id}/revisions/{revision_id}/ifc/import` | projects | `apps/ifc/contracts.py:43` | 1 |
| GET | `/projects/{project_id}/revisions/{revision_id}/interior/layout` | projects | `apps/core/revision_discipline_contracts.py:1539` | 1 |
| POST | `/projects/{project_id}/revisions/{revision_id}/interior/layout` | projects | `apps/core/revision_discipline_contracts.py:1544` | 1 |
| GET | `/projects/{project_id}/revisions/{revision_id}/structural/analysis` | projects | `apps/core/revision_discipline_contracts.py:1529` | 1 |
| POST | `/projects/{project_id}/revisions/{revision_id}/structural/analysis` | projects | `apps/core/revision_discipline_contracts.py:1534` | 1 |

> Source of truth: code in `apps/**` extracted by `tools/extract_fastapi_endpoints.py`.
