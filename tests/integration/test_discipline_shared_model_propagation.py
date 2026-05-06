import importlib.util
import os
import uuid
from pathlib import Path

from fastapi.testclient import TestClient

from apps.core.project_model import create_project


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


def test_shared_model_propagates_to_structural_electrical_and_hydraulic(monkeypatch, tmp_path):
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
    project = create_project("DISC_PROPAGATION", "Discipline Propagation")

    vesta_app = _load_app(tmp_path, "apps/vesta/engine_vesta_app.py", "engine_vesta_app")
    core_app = _load_app(tmp_path, "apps/core/core_app.py", "core_app")

    vesta_client = TestClient(vesta_app)
    core_client = TestClient(core_app)

    for payload in (
        {
            "id": "W1",
            "level_id": "L1",
            "x1": 0,
            "y1": 0,
            "x2": 6,
            "y2": 0,
            "height_m": 2.8,
            "thickness_m": 0.15,
            "material": "Concrete Block",
            "sinapi_code": "",
        },
        {
            "id": "W2",
            "level_id": "L1",
            "x1": 6,
            "y1": 0,
            "x2": 6,
            "y2": 4,
            "height_m": 2.8,
            "thickness_m": 0.15,
            "material": "Concrete Block",
            "sinapi_code": "",
        },
    ):
        response = vesta_client.post("/vesta/walls", json=payload)
        assert response.status_code == 200

    publish_response = vesta_client.post(f"/vesta/projects/{project.project_id}/publish")
    assert publish_response.status_code == 200
    revision_id = publish_response.json()["revision_id"]

    structural_response = core_client.post(
        "/structural/project/from_reference",
        json={"project_id": project.project_id, "revision_id": revision_id, "level_id": "L1"},
    )
    assert structural_response.status_code == 200
    structural_snapshot = structural_response.json()["snapshot"]
    assert structural_snapshot["summary"]["shared_model_status"] == "linked"
    assert structural_snapshot["summary"]["linked_shared_elements"] >= 2

    electrical_response = core_client.post(
        "/electrical/project/create",
        json={"project_id": project.project_id, "revision_id": revision_id, "level_id": "L1"},
    )
    assert electrical_response.status_code == 200
    electrical_snapshot = electrical_response.json()["snapshot"]
    assert electrical_snapshot["summary"]["shared_model_status"] == "linked"
    assert "wall" in electrical_snapshot["summary"]["reference_counts"]

    hydraulic_response = core_client.post(
        "/hydraulic/project/create",
        json={"project_id": project.project_id, "revision_id": revision_id, "level_id": "L1"},
    )
    assert hydraulic_response.status_code == 200
    hydraulic_snapshot = hydraulic_response.json()["snapshot"]
    assert hydraulic_snapshot["summary"]["shared_model_status"] == "linked"
    assert hydraulic_snapshot["summary"]["compliance_status"] in {"baseline_enforced", "baseline_mapped"}

    propagation_response = core_client.get(f"/core/propagation/{project.project_id}", params={"revision_id": revision_id})
    assert propagation_response.status_code == 200
    propagation_payload = propagation_response.json()
    assert propagation_payload["ok"] is True
    assert propagation_payload["project_id"] == project.project_id
    assert propagation_payload["revision_id"] == revision_id
    assert propagation_payload["relationship_count"] >= 2
    assert propagation_payload["discipline_status"]["structural"]["shared_model_status"] == "linked"
    assert propagation_payload["discipline_status"]["electrical"]["shared_model_status"] == "linked"
    assert propagation_payload["discipline_status"]["hydraulic"]["shared_model_status"] == "linked"
