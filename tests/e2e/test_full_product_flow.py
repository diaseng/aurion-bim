import importlib
import os
import sys
import uuid
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from apps.core.analysis_contracts import router as analysis_router
from apps.core.collaboration_contracts import router as collaboration_router
from apps.core.coordination_contracts import router as coordination_router
from apps.core.element_contracts import router as element_router
from apps.core.module_registry import router as module_registry_router
from apps.core.project_model import create_project, get_project
from apps.core.review_contracts import router as review_router
from apps.core.revision_discipline_contracts import router as revision_discipline_router
from apps.core.revisions import get_latest_revision, list_revisions
from apps.core.federation import build_federation_surface

def _load_app(module_import_path: str, tmpdir: Path):
    os.environ["AURION_DATA_DIR"] = str(tmpdir)
    importlib.invalidate_caches()
    if module_import_path in sys.modules:
        mod = importlib.reload(sys.modules[module_import_path])
    else:
        mod = importlib.import_module(module_import_path)
    return mod.app


def _build_gateway_app() -> FastAPI:
    app = FastAPI(title="Aurion Sprint72 E2E Gateway")
    app.include_router(collaboration_router)
    app.include_router(coordination_router)
    app.include_router(analysis_router)
    app.include_router(element_router)
    app.include_router(review_router)
    app.include_router(revision_discipline_router)
    app.include_router(module_registry_router)

    @app.post("/projects")
    def projects_create(payload: dict):
        return create_project(
            str(payload.get("project_id") or payload.get("id") or "").strip() or f"prj_{uuid.uuid4().hex[:12]}",
            str(payload.get("name") or "Novo Projeto"),
            str(payload.get("description") or ""),
            payload.get("metadata") if isinstance(payload.get("metadata"), dict) else {},
        )

    @app.get("/projects/{project_id}/latest")
    def projects_latest(project_id: str):
        project = get_project(project_id)
        if not project:
            raise HTTPException(status_code=404, detail=f"Project {project_id} not found")
        latest_revision = get_latest_revision(project_id)
        if not latest_revision:
            raise HTTPException(status_code=404, detail=f"No revisions found for project {project_id}")
        return {
            "project": project,
            "latest_revision": latest_revision,
            "revision_id": latest_revision.revision_id,
        }

    @app.get("/projects/{project_id}/revisions")
    def projects_revisions(project_id: str):
        project = get_project(project_id)
        if not project:
            raise HTTPException(status_code=404, detail=f"Project {project_id} not found")
        return list_revisions(project_id)

    @app.get("/projects/{project_id}/federation")
    def projects_federation(project_id: str, revision_id: str | None = None):
        project = get_project(project_id)
        if not project:
            raise HTTPException(status_code=404, detail=f"Project {project_id} not found")
        try:
            return build_federation_surface(project_id, revision_id=revision_id)
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    return app


def _build_clients(tmpdir: Path) -> dict[str, TestClient]:
    modules = {
        "vesta": "apps.vesta.engine_vesta_app",
        "saturno": "apps.saturno.engine_saturno_app",
        "atlas": "apps.atlas.engine_atlas_app",
        "chronos": "apps.chronos.engine_chronos_app",
        "hermes": "apps.hermes.engine_hermes_app",
        "gaia": "apps.gaia.engine_gaia_app",
        "hephaestus": "apps.hephaestus.engine_hephaestus_app",
    }
    clients = {
        name: TestClient(_load_app(module_import_path, tmpdir))
        for name, module_import_path in modules.items()
    }
    clients["orchestrator"] = TestClient(_build_gateway_app())
    return clients


def _assert_ok(response):
    assert response.status_code == 200, response.text
    return response.json()


def _create_rectangular_vesta_model(vesta: TestClient, project_id: str):
    _assert_ok(vesta.post("/vesta/scene/default", json={"project_id": project_id, "reset_existing": True}))

    walls = [
        {"id": "W1", "level_id": "L1", "x1": 0.0, "y1": 0.0, "x2": 8.0, "y2": 0.0, "height_m": 2.8, "thickness_m": 0.15},
        {"id": "W2", "level_id": "L1", "x1": 8.0, "y1": 0.0, "x2": 8.0, "y2": 6.0, "height_m": 2.8, "thickness_m": 0.15},
        {"id": "W3", "level_id": "L1", "x1": 8.0, "y1": 6.0, "x2": 0.0, "y2": 6.0, "height_m": 2.8, "thickness_m": 0.15},
        {"id": "W4", "level_id": "L1", "x1": 0.0, "y1": 6.0, "x2": 0.0, "y2": 0.0, "height_m": 2.8, "thickness_m": 0.15},
    ]
    for wall in walls:
        payload = _assert_ok(vesta.post("/vesta/walls", json=wall))
        assert payload["item"]["id"] == wall["id"]

    slab = _assert_ok(vesta.post("/vesta/slabs/auto", json={"level_id": "L1", "id": "S_L1_AUTO"}))
    assert slab["item"]["id"] == "S_L1_AUTO"

    room = _assert_ok(
        vesta.post(
            "/vesta/rooms",
            json={
                "id": "ROOM_01",
                "level_id": "L1",
                "name": "Living Room",
                "polygon": [[0.0, 0.0], [8.0, 0.0], [8.0, 6.0], [0.0, 6.0]],
                "height_m": 2.8,
            },
        )
    )
    assert room["item"]["id"] == "ROOM_01"

    validation = _assert_ok(vesta.post("/vesta/validate", json={"project_id": project_id, "selected_wall_id": "W1"}))
    assert validation["ok"] is True

    summary_response = _assert_ok(vesta.get("/vesta/scene/summary"))
    scene = summary_response.get("scene") if isinstance(summary_response.get("scene"), dict) else summary_response
    assert scene["counts"]["walls"] >= 4
    assert scene["counts"]["rooms"] >= 1
    return scene


def _submit_job(client: TestClient, module: str, payload: dict):
    response = _assert_ok(client.post(f"/{module}/jobs/submit", json=payload))
    job_id = response.get("job_id")
    assert job_id
    queue = _assert_ok(client.get(f"/{module}/jobs/queue"))
    assert any(str(job.get("job_id")) == job_id for job in queue.get("jobs", []))
    detail = _assert_ok(client.get(f"/{module}/jobs/{job_id}"))
    assert str(detail.get("job_id")) == job_id
    return detail


def test_full_product_flow(tmp_path):
    clients = _build_clients(tmp_path)
    orchestrator = clients["orchestrator"]
    vesta = clients["vesta"]
    saturno = clients["saturno"]

    project = _assert_ok(orchestrator.post("/projects", json={"name": "Sprint 72 E2E"}))
    project_id = project["project_id"]
    assert project_id

    scene = _create_rectangular_vesta_model(vesta, project_id)

    publish = _assert_ok(vesta.post(f"/vesta/projects/{project_id}/publish"))
    revision_id = publish["revision_id"]
    assert revision_id

    latest = _assert_ok(orchestrator.get(f"/projects/{project_id}/latest"))
    assert latest["revision_id"] == revision_id

    structural_project = _assert_ok(
      orchestrator.post(
        "/structural/project/from_reference",
        json={"project_id": project_id, "revision_id": revision_id, "level_id": "L1"},
      )
    )
    assert structural_project["ok"] is True

    placed_column = _assert_ok(
      orchestrator.post(
        "/structural/columns/place",
        json={
          "project_id": project_id,
          "revision_id": revision_id,
          "level_id": "L1",
          "position": [2.0, 2.0, 0.0],
          "width_m": 0.3,
          "depth_m": 0.3,
          "height_m": 3.0,
        },
      )
    )
    column_id = placed_column["item"]["id"]
    assert column_id

    edited_column = _assert_ok(
      orchestrator.post(
        f"/projects/{project_id}/revisions/{revision_id}/elements/update",
        json={
          "element_id": column_id,
          "discipline": "structural",
          "position": [2.5, 2.0, 0.0],
          "dimensions": [0.35, 0.35, 3.0],
          "parameters": {"material_class": "C30"},
        },
      )
    )
    assert edited_column["element"]["id"] == column_id

    atlas_detail = _submit_job(
        clients["atlas"],
        "atlas",
        {"kind": "federation_sync", "payload": {"project_id": project_id, "revision_id": revision_id}},
    )
    assert atlas_detail["status"] in {"queued", "running", "done"}

    chronos_detail = _submit_job(
        clients["chronos"],
        "chronos",
        {"kind": "schedule_refresh", "payload": {"project_id": project_id, "revision_id": revision_id}},
    )
    assert chronos_detail["status"] in {"queued", "running", "done"}

    hermes_detail = _submit_job(
        clients["hermes"],
        "hermes",
        {"kind": "event_projection", "payload": {"project_id": project_id, "revision_id": revision_id}},
    )
    assert hermes_detail["status"] in {"queued", "running", "done"}

    gaia_detail = _submit_job(
        clients["gaia"],
        "gaia",
        {"kind": "dataset_provenance", "payload": {"project_id": project_id, "revision_id": revision_id}},
    )
    assert gaia_detail["status"] in {"queued", "running", "done"}

    hephaestus_submit = _assert_ok(
        clients["hephaestus"].post(
            "/hephaestus/jobs/submit",
            json={
                "model_data": {"project_id": project_id, "revision_id": revision_id, "element_count": scene["counts"]["walls"]},
                "detail_types": ["plans", "sections"],
                "scale": "1:100",
                "format": "pdf",
                "include_dimensions": True,
                "include_annotations": True,
            },
        )
    )
    hephaestus_job_id = hephaestus_submit["job_id"]
    hephaestus_detail = _assert_ok(clients["hephaestus"].get(f"/hephaestus/jobs/{hephaestus_job_id}"))
    assert hephaestus_detail["job_id"] == hephaestus_job_id

    budget = _assert_ok(
        saturno.post(
            "/saturno/budget/from_vesta",
            json={"project_id": project_id, "scene": scene, "uf": "SP", "month": "2026-03"},
        )
    )
    assert budget["ok"] is True
    assert "items" in budget

    project_cost = _assert_ok(
        saturno.post(
            "/saturno/cost/estimate/from-project",
            json={"project_id": project_id, "revision_id": revision_id, "uf": "SP", "month": "2026-03"},
        )
    )
    assert project_cost["ok"] is True
    assert project_cost["project_id"] == project_id

    saturno_publish = _assert_ok(saturno.post(f"/saturno/projects/{project_id}/publish"))
    assert saturno_publish["discipline"] == "saturno"

    federation = _assert_ok(orchestrator.get(f"/projects/{project_id}/federation"))
    assert federation["project_id"] == project_id
    assert federation["merged_elements"] >= 1
    assert "vesta" in federation["disciplines"]


def test_registry_integration_contract():
    from apps.core.module_registry import build_module_registry

    registry = build_module_registry()
    internal_modules = {module["module_id"]: module for module in registry["internal_modules"]}
    for module_id in ("atlas", "chronos", "hermes", "gaia", "hephaestus"):
        assert module_id in internal_modules
        assert internal_modules[module_id]["apis"]
