from __future__ import annotations

import importlib
import os
import sys
import uuid
from pathlib import Path

from fastapi.testclient import TestClient


def _load_backend_app(tmpdir: Path):
    os.environ["AURION_DATA_DIR"] = str(tmpdir)

    for module_name in (
        "apps.backend_orchestrator.app",
        "apps.backend_orchestrator.proxy_vesta",
        "apps.core.project_model",
        "apps.core.core_app",
        "apps.core.revisions",
        "apps.core.federation",
    ):
        sys.modules.pop(module_name, None)

    module = importlib.import_module("apps.backend_orchestrator.app")
    module.projects_db.clear()
    return module.app


def test_backend_orchestrator_exposes_template_examples(tmp_path, monkeypatch):
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
    client = TestClient(_load_backend_app(tmp_path))

    listing = client.get("/templates/examples")
    assert listing.status_code == 200
    listing_payload = listing.json()
    assert listing_payload["ok"] is True
    assert listing_payload["count"] >= 1
    assert any(item["template_id"] == "casa_moderna" for item in listing_payload["items"])

    detail = client.get("/templates/examples/casa_moderna")
    assert detail.status_code == 200
    detail_payload = detail.json()
    assert detail_payload["ok"] is True
    assert detail_payload["item"]["template_id"] == "casa_moderna"
    assert isinstance(detail_payload["item"].get("walls"), list)


def test_backend_orchestrator_project_entry_routes_are_canvas_safe(tmp_path, monkeypatch):
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
    client = TestClient(_load_backend_app(tmp_path))

    project_id = f"hub_entry_{uuid.uuid4().hex[:10]}"
    create_response = client.post(
        "/projects",
        json={
            "project_id": project_id,
            "name": "Sprint 78 Hub Entry",
            "description": "Product Hub browser-first contract",
            "metadata": {"source": "browser_e2e"},
        },
    )
    assert create_response.status_code == 200
    payload = create_response.json()
    assert payload["project_id"] == project_id
    assert payload["project"]["project_id"] == project_id

    stored_project = client.get(f"/projects/{project_id}")
    assert stored_project.status_code == 200
    assert stored_project.json()["project_id"] == project_id

    revisions = client.get(f"/projects/{project_id}/revisions")
    assert revisions.status_code == 200
    assert revisions.json() == []

    federation = client.get(f"/projects/{project_id}/federation")
    assert federation.status_code == 200
    federation_payload = federation.json()
    assert federation_payload["project_id"] == project_id
    assert federation_payload["central_model"]["metadata"]["status"] == "empty"

    propagation = client.get(f"/core/propagation/{project_id}")
    assert propagation.status_code == 200
    propagation_payload = propagation.json()
    assert propagation_payload["project_id"] == project_id
    assert propagation_payload["ok"] is False
    assert propagation_payload["error"] == "no revisions found"


def test_backend_orchestrator_exposes_ifc_export_in_safe_mode(tmp_path, monkeypatch):
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
    client = TestClient(_load_backend_app(tmp_path))

    project_id = f"hub_export_{uuid.uuid4().hex[:10]}"
    create_response = client.post(
        "/projects",
        json={
            "project_id": project_id,
            "name": "Sprint 80 IFC Export",
            "description": "SAFE mode IFC export parity",
            "metadata": {"source": "integration_test"},
        },
    )
    assert create_response.status_code == 200

    from apps.core.contracts import DisciplineDelta, DisciplinePublishRequest, DeltaOperation, Element
    from apps.core.federation import publish_discipline_delta
    from apps.core.project_model import utc_now_iso

    timestamp = utc_now_iso()
    publish_discipline_delta(
        DisciplinePublishRequest(
            project_id=project_id,
            discipline="vesta",
            delta=DisciplineDelta(
                discipline="vesta",
                revision_id="",
                created_at=timestamp,
                created_by="test",
                operations=[
                    DeltaOperation(
                        operation="upsert",
                        element_id="W_TEST_001",
                        element=Element(
                            id="W_TEST_001",
                            discipline="vesta",
                            element_type="wall",
                            ifc_class="IfcWall",
                            params={"name": "Wall Test 001", "height_m": 3.0, "thickness_m": 0.15},
                            level_id="L1",
                            created_at=timestamp,
                            updated_by="vesta",
                        ),
                    )
                ],
            ),
        )
    )

    export_response = client.post(
        f"/projects/{project_id}/export-ifc",
        json={
            "project_id": project_id,
            "disciplines": ["vesta"],
            "include_geometry": True,
            "schema_version": "IFC4",
        },
    )
    assert export_response.status_code == 200
    payload = export_response.json()
    assert payload["success"] is True
    assert payload["project_id"] == project_id
    assert payload["elements_exported"] >= 1

    ifc_path = Path(payload["ifc_path"])
    assert ifc_path.exists()
    content = ifc_path.read_text(encoding="utf-8")
    assert "FILE_SCHEMA(('IFC4'))" in content
    assert "IFCWALL" in content
