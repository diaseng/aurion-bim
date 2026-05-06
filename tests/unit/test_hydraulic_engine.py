from __future__ import annotations

import importlib.util
import os
import uuid
from pathlib import Path

from fastapi.testclient import TestClient


def _load_app(tmpdir: Path):
    project_root = Path(__file__).resolve().parents[2]
    os.environ["AURION_DATA_DIR"] = str(tmpdir)

    module_name = f"hydraulic_revision_orchestrator_{uuid.uuid4().hex}"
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
            "name": "Hydraulic Revision Unit",
            "description": "revision aware hydraulic test",
        },
    )
    assert response.status_code == 200

    revision = client.post(
        f"/projects/{project_id}/revisions/create",
        json={"description": "bootstrap hydraulic", "created_by": "unit-test"},
    )
    assert revision.status_code == 200
    return revision.json()["revision_id"]


def test_hydraulic_revision_engine_network_analysis(monkeypatch, tmp_path):
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
    client = TestClient(_load_app(tmp_path))
    revision_id = _create_revision(client, "HYDRAULIC_REVISION_UNIT")

    response = client.post(
        f"/projects/HYDRAULIC_REVISION_UNIT/revisions/{revision_id}/hydraulic/network",
        json={
            "id": "HYD_01",
            "network_type": "cold_water",
            "segments": [
                {
                    "id": "PIPE_01",
                    "start": [0.0, 0.0, 0.0],
                    "end": [6.0, 0.0, 0.0],
                    "diameter_mm": 32.0,
                    "flow_lpm": 12.0,
                }
            ],
            "reservoirs": [{"id": "RES_01", "position": [0.0, 0.0, 3.0], "capacity_l": 1500.0, "elevation_m": 3.0}],
            "pumps": [{"id": "PUMP_01", "position": [0.0, 0.0, 0.0], "flow_rate_m3h": 2.5, "head_m": 14.0, "power_kw": 0.75}],
            "fixtures": [{"id": "FXT_01", "fixture_type": "tap", "position": [6.0, 0.0, 0.0], "flow_lpm": 12.0}],
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["summary"]["count"] == 1
    assert payload["networks"][0]["analysis"]["demand_lpm"] == 12.0
    assert payload["networks"][0]["analysis"]["total_pipe_length_m"] == 6.0
    assert payload["networks"][0]["analysis"]["available_pressure_m"] > payload["networks"][0]["analysis"]["required_pressure_m"]

    snapshot = client.get(
        f"/projects/HYDRAULIC_REVISION_UNIT/revisions/{revision_id}/hydraulic/network"
    )
    assert snapshot.status_code == 200
    snapshot_payload = snapshot.json()
    assert snapshot_payload["summary"]["latest_network_id"] == "HYD_01"
