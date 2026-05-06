from __future__ import annotations

import importlib.util
import os
import uuid
from pathlib import Path

from fastapi.testclient import TestClient


def _load_app(tmpdir: Path, rel_file: str, module_prefix: str):
    project_root = Path(__file__).resolve().parents[2]
    os.environ["AURION_DATA_DIR"] = str(tmpdir)

    module_name = f"{module_prefix}_{uuid.uuid4().hex}"
    spec = importlib.util.spec_from_file_location(module_name, str(project_root / rel_file))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module from {rel_file}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.app


def test_revision_aware_interior_layout_delete(monkeypatch, tmp_path):
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
    app = _load_app(tmp_path, "apps/orchestrator/orchestrator_app.py", "interior_delete")
    client = TestClient(app)

    project_id = "INTERIOR_DELETE_FLOW"
    create_project = client.post(
        "/projects",
        json={
            "project_id": project_id,
            "name": "Interior Delete Flow",
            "description": "delete revision aware layout",
        },
    )
    assert create_project.status_code == 200

    revision = client.post(
        f"/projects/{project_id}/revisions/create",
        json={"description": "bootstrap", "created_by": "integration-test"},
    )
    assert revision.status_code == 200
    revision_id = revision.json()["revision_id"]

    created = client.post(
        f"/projects/{project_id}/revisions/{revision_id}/interior/layout",
        json={
            "id": "INT_DELETE_01",
            "space_id": "LIVING_01",
            "layout_type": "furniture_layout",
            "furniture": [{"id": "SOFA_01", "type": "sofa", "position": [1.5, 1.0, 0], "dimensions": [1.8, 0.9, 0.85]}],
            "zones": [{"id": "ZONE_01", "name": "Living", "origin": [0, 0, 0], "width_m": 5, "depth_m": 4}],
        },
    )
    assert created.status_code == 200
    assert created.json()["layouts"][0]["id"] == "INT_DELETE_01"

    deleted = client.delete(f"/projects/{project_id}/revisions/{revision_id}/interior/layout/INT_DELETE_01")
    assert deleted.status_code == 200

    snapshot = client.get(f"/projects/{project_id}/revisions/{revision_id}/interior/layout")
    assert snapshot.status_code == 200
    assert snapshot.json()["layouts"] == []
