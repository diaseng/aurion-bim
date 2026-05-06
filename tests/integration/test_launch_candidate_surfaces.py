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


def test_launch_candidate_surfaces_expose_validation_readability_solar_catalog_and_demo(monkeypatch, tmp_path):
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
    project = create_project("SPR62_LC", "Sprint 62 Launch Candidate")

    vesta_app = _load_app(tmp_path, "apps/vesta/engine_vesta_app.py", "engine_vesta_app")
    core_app = _load_app(tmp_path, "apps/core/core_app.py", "core_app")
    catalog_app = _load_app(tmp_path, "apps/catalog/catalog_app.py", "catalog_app")
    topos_app = _load_app(tmp_path, "apps/topos/engine_topos_app.py", "topos_app")
    hf_app = _load_app(tmp_path, "deploy/huggingface/app.py", "hf_app")
    orchestrator_app = _load_app(tmp_path, "apps/orchestrator/orchestrator_app.py", "orchestrator_app")

    vesta_client = TestClient(vesta_app)
    core_client = TestClient(core_app)
    catalog_client = TestClient(catalog_app)
    topos_client = TestClient(topos_app)
    hf_client = TestClient(hf_app)
    orchestrator_client = TestClient(orchestrator_app)

    wall_response = vesta_client.post(
        "/vesta/walls",
        json={
            "id": "WALL_LC",
            "level_id": "L1",
            "x1": 0,
            "y1": 0,
            "x2": 5,
            "y2": 0,
            "height_m": 2.8,
            "thickness_m": 0.15,
            "material": "Concrete Block",
            "sinapi_code": "",
        },
    )
    assert wall_response.status_code == 200

    hosted_door_response = vesta_client.post(
        "/vesta/doors",
        json={
            "id": "DOOR_ORPHAN",
            "level_id": "L1",
            "wall_id": "WALL_LC",
            "offset_m": 1.0,
            "width_m": 0.9,
            "height_m": 2.1,
            "thickness_m": 0.04,
            "frame_m": 0.06,
            "material": "Wood",
            "sinapi_code": "",
        },
    )
    assert hosted_door_response.status_code == 200

    delete_wall_response = vesta_client.delete("/vesta/walls/WALL_LC")
    assert delete_wall_response.status_code == 200

    room_response = vesta_client.post(
        "/vesta/rooms",
        json={
            "id": "ROOM_UNNAMED",
            "level_id": "L1",
            "name": "",
            "polygon": [[0, 0], [5, 0], [5, 4], [0, 4]],
        },
    )
    assert room_response.status_code == 200

    validate_response = vesta_client.post(
        "/vesta/validate",
        json={"project_id": project.project_id, "auto_fix_basic_issues": True},
    )
    assert validate_response.status_code == 200
    validate_payload = validate_response.json()
    assert validate_payload["ok"] is True
    assert len(validate_payload["broken_hosts"]) >= 1
    assert any(item["action"] == "assign_room_name" for item in validate_payload["auto_fix_applied"])
    assert len(validate_payload["highlighted_elements"]) >= 1

    publish_response = vesta_client.post(f"/vesta/projects/{project.project_id}/publish")
    assert publish_response.status_code == 200
    revision_id = publish_response.json()["revision_id"]

    readability_response = core_client.get(
        "/docs/readability/report",
        params={"project_id": project.project_id, "revision_id": revision_id},
    )
    assert readability_response.status_code == 200
    readability_payload = readability_response.json()
    assert readability_payload["ok"] is True
    assert readability_payload["clarity_score"] > 0
    assert "readability_summary" in readability_payload

    qa_response = catalog_client.get("/catalog/qa/report")
    assert qa_response.status_code == 200
    qa_payload = qa_response.json()
    assert qa_payload["count"] >= qa_payload["valid_item_count"]
    assert "coverage" in qa_payload
    assert "preview" in qa_payload["coverage"]

    assert topos_client.post(
        "/topos/site/orientation/true-north",
        json={
            "project_id": project.project_id,
            "true_north_deg": 0.0,
            "latitude": -23.5505,
            "longitude": -46.6333,
            "source": "pytest",
        },
    ).status_code == 200
    assert topos_client.post(
        "/topos/site/orientation/facade-axis",
        json={
            "project_id": project.project_id,
            "start": [0.0, 0.0],
            "end": [10.0, 0.0],
            "true_north_deg": 0.0,
            "latitude": -23.5505,
            "longitude": -46.6333,
            "source": "pytest",
        },
    ).status_code == 200

    solar_response = topos_client.get(
        "/topos/solar/report",
        params={"project_id": project.project_id, "latitude": -23.5505},
    )
    assert solar_response.status_code == 200
    solar_payload = solar_response.json()
    assert len(solar_payload["sun_path"]) == 10
    assert solar_payload["shadow_visualization"]["status"] == "hourly_preview_ready"

    sync_response = orchestrator_client.post(
        "/ifc/federation/sync",
        json={"project_id": project.project_id, "revision_id": revision_id},
    )
    assert sync_response.status_code == 200
    sync_payload = sync_response.json()
    assert sync_payload["ok"] is True
    assert sync_payload["roundtrip_status"] in {"partial", "synced"}
    assert "roundtrip_disciplines" in sync_payload

    demo_project_response = hf_client.get("/api/demo/project")
    assert demo_project_response.status_code == 200
    demo_project_payload = demo_project_response.json()
    assert demo_project_payload["project_summary"]["template_id"] == "casa_moderna"
    assert len(demo_project_payload["guided_actions"]) == 5
    assert "compliance_summary" in demo_project_payload

    assert hf_client.get("/favicon.ico").status_code == 200
    robots_response = hf_client.get("/robots.txt")
    assert robots_response.status_code == 200
    assert "Allow: /" in robots_response.text
