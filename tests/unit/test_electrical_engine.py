from __future__ import annotations

import importlib.util
import os
import uuid
from pathlib import Path

from fastapi.testclient import TestClient


def _load_app(tmpdir: Path):
    project_root = Path(__file__).resolve().parents[2]
    os.environ["AURION_DATA_DIR"] = str(tmpdir)

    module_name = f"electrical_revision_orchestrator_{uuid.uuid4().hex}"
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
            "name": "Electrical Revision Unit",
            "description": "revision aware electrical test",
        },
    )
    assert response.status_code == 200

    revision = client.post(
        f"/projects/{project_id}/revisions/create",
        json={"description": "bootstrap electrical", "created_by": "unit-test"},
    )
    assert revision.status_code == 200
    return revision.json()["revision_id"]


def test_electrical_revision_engine_dimensioning_and_materials(monkeypatch, tmp_path):
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
    client = TestClient(_load_app(tmp_path))
    revision_id = _create_revision(client, "ELECTRICAL_REVISION_UNIT")

    assert client.post(
        f"/projects/ELECTRICAL_REVISION_UNIT/revisions/{revision_id}/electrical/circuits",
        json={
            "id": "CIR_01",
            "floor": "L1",
            "panel_id": "PANEL_MAIN",
            "voltage_v": 127,
            "power_factor": 0.92,
            "demand_factor": 0.85,
            "path_start": [0.0, 0.0, 2.6],
            "path_end": [4.0, 0.0, 2.6],
        },
    ).status_code == 200

    assert client.post(
        f"/projects/ELECTRICAL_REVISION_UNIT/revisions/{revision_id}/electrical/points",
        json={
            "id": "PNT_01",
            "floor": "L1",
            "point_type": "outlet",
            "position": [1.0, 0.0, 0.3],
            "power_w": 180.0,
            "voltage_v": 127.0,
            "circuit_id": "CIR_01",
        },
    ).status_code == 200

    assert client.post(
        f"/projects/ELECTRICAL_REVISION_UNIT/revisions/{revision_id}/electrical/condutos",
        json={
            "id": "CDT_01",
            "floor": "L1",
            "start": [0.0, 0.0, 2.6],
            "end": [4.0, 0.0, 2.6],
            "diameter_mm": 25.0,
            "circuit_id": "CIR_01",
        },
    ).status_code == 200

    dimensioning = client.post(
        f"/projects/ELECTRICAL_REVISION_UNIT/revisions/{revision_id}/electrical/dimensioning",
        json={},
    )
    assert dimensioning.status_code == 200
    payload = dimensioning.json()
    assert payload["summary"]["counts"] == {"circuits": 1, "points": 1, "conduits": 1}
    assert len(payload["dimensioning_runs"]) == 1
    run = payload["dimensioning_runs"][0]
    assert run["circuit_id"] == "CIR_01"
    assert run["installed_power_w"] == 180.0
    assert run["breaker_a"] >= 10
    assert run["conductor_section_mm2"] >= 1.5

    materials = client.get(
        f"/projects/ELECTRICAL_REVISION_UNIT/revisions/{revision_id}/electrical/materials"
    )
    assert materials.status_code == 200
    materials_payload = materials.json()
    assert materials_payload["materials"]["installed_power_w"] == 180.0
    assert materials_payload["materials"]["conduit_length_m"] == 4.0
