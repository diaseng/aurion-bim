from __future__ import annotations

import importlib.util
import os
import uuid
from pathlib import Path

from fastapi.testclient import TestClient


def _load_app(tmpdir: Path):
    project_root = Path(__file__).resolve().parents[2]
    os.environ["AURION_DATA_DIR"] = str(tmpdir)

    module_name = f"structural_revision_orchestrator_{uuid.uuid4().hex}"
    spec = importlib.util.spec_from_file_location(
        module_name,
        str(project_root / "apps" / "orchestrator" / "orchestrator_app.py"),
    )
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module.app


def _create_revision(client: TestClient, project_id: str) -> str:
    response = client.post(
        "/projects",
        json={
            "project_id": project_id,
            "name": "Structural Revision Unit",
            "description": "revision aware structural test",
        },
    )
    assert response.status_code == 200

    revision = client.post(
        f"/projects/{project_id}/revisions/create",
        json={"description": "bootstrap structural", "created_by": "unit-test"},
    )
    assert revision.status_code == 200
    return revision.json()["revision_id"]


def test_structural_revision_engine_analysis(monkeypatch, tmp_path):
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
    client = TestClient(_load_app(tmp_path))
    revision_id = _create_revision(client, "STRUCTURAL_REVISION_UNIT")

    response = client.post(
        f"/projects/STRUCTURAL_REVISION_UNIT/revisions/{revision_id}/structural/analysis",
        json={
            "id": "STR_01",
            "columns": [
                {"id": "COL_01", "position": [0.0, 0.0, 0.0], "width_m": 0.3, "depth_m": 0.3, "height_m": 3.0}
            ],
            "beams": [
                {"id": "BEAM_01", "start": [0.0, 0.0, 3.0], "end": [5.0, 0.0, 3.0], "width_m": 0.25, "height_m": 0.45}
            ],
            "foundations": [
                {"id": "FND_01", "position": [0.0, 0.0, -0.6], "width_m": 1.2, "depth_m": 1.2, "height_m": 0.6}
            ],
            "live_load_kn_m2": 2.0,
            "tributary_area_m2": 50.0,
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["summary"]["count"] == 1
    assert payload["analyses"][0]["analysis"]["total_structural_volume_m3"] > 0
    assert payload["analyses"][0]["analysis"]["total_load_kn"] > 0
    assert payload["analyses"][0]["analysis"]["column_axial_demand_kn"] > 0
