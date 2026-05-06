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


def test_ifc_federation_endpoints_expose_layers_compliance_and_clashes(monkeypatch, tmp_path):
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
    project = create_project("IFC_FED_ENDPOINTS", "IFC Federation Endpoints")

    vesta_app = _load_app(tmp_path, "apps/vesta/engine_vesta_app.py", "engine_vesta_app")
    orchestrator_app = _load_app(tmp_path, "apps/orchestrator/orchestrator_app.py", "orchestrator_app")

    vesta_client = TestClient(vesta_app)
    orchestrator_client = TestClient(orchestrator_app)

    wall_response = vesta_client.post(
        "/vesta/walls",
        json={
            "id": "WALL_MAIN",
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
    )
    assert wall_response.status_code == 200

    publish_response = vesta_client.post(f"/vesta/projects/{project.project_id}/publish")
    assert publish_response.status_code == 200
    revision_id = publish_response.json()["revision_id"]

    federation_response = orchestrator_client.get(f"/ifc/federation/{project.project_id}")
    assert federation_response.status_code == 200
    federation_payload = federation_response.json()
    assert federation_payload["revision_id"] == revision_id
    assert federation_payload["layers"]
    assert federation_payload["shared_coordinates"]["status"] == "ready"
    assert federation_payload["compliance_by_module"]["vesta"]["compliance_status"] in {"baseline_enforced", "baseline_mapped"}

    merge_response = orchestrator_client.post(
        "/ifc/federation/merge",
        json={
            "project_id": project.project_id,
            "run_clash_detection": True,
            "requested_by": "pytest",
        },
    )
    assert merge_response.status_code == 200
    merge_payload = merge_response.json()
    assert merge_payload["ok"] is True
    assert merge_payload["federation"]["clash_detection"]["revision_id"] == revision_id

    clash_response = orchestrator_client.get(
        f"/ifc/federation/clash-detection?project_id={project.project_id}&revision_id={revision_id}"
    )
    assert clash_response.status_code == 200
    clash_payload = clash_response.json()
    assert clash_payload["revision_id"] == revision_id
    assert "warnings" in clash_payload


def test_ifc_federation_import_linked_models_and_clash_report(monkeypatch, tmp_path):
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
    project = create_project("IFC_FED_IMPORT", "IFC Federation Import")

    orchestrator_app = _load_app(tmp_path, "apps/orchestrator/orchestrator_app.py", "orchestrator_app")
    orchestrator_client = TestClient(orchestrator_app)

    revision_response = orchestrator_client.post(
        f"/projects/{project.project_id}/revisions/create",
        json={"description": "federation import revision", "created_by": "pytest"},
    )
    assert revision_response.status_code == 200
    revision_id = revision_response.json()["revision_id"]

    wall_ifc = """ISO-10303-21;
HEADER;
FILE_DESCRIPTION(('ViewDefinition [CoordinationView]'),'2;1');
FILE_NAME('wall.ifc','2026-03-24',('pytest'),(''),'Aurion','Aurion','');
FILE_SCHEMA(('IFC4'));
ENDSEC;
DATA;
#1=IFCCARTESIANPOINT((0.,0.,0.));
#2=IFCAXIS2PLACEMENT3D(#1,$,$);
#3=IFCLOCALPLACEMENT($,#2);
#4=IFCPRODUCTDEFINITIONSHAPE($,$,$);
#5=IFCWALL('WALL-GID',$,'Wall A',$,$,#3,#4,$);
ENDSEC;
END-ISO-10303-21;"""
    door_ifc = """ISO-10303-21;
HEADER;
FILE_DESCRIPTION(('ViewDefinition [CoordinationView]'),'2;1');
FILE_NAME('door.ifc','2026-03-24',('pytest'),(''),'Aurion','Aurion','');
FILE_SCHEMA(('IFC4'));
ENDSEC;
DATA;
#1=IFCCARTESIANPOINT((1.,0.,0.));
#2=IFCAXIS2PLACEMENT3D(#1,$,$);
#3=IFCLOCALPLACEMENT($,#2);
#4=IFCPRODUCTDEFINITIONSHAPE($,$,$);
#5=IFCDOOR('DOOR-GID',$,'Door A',$,$,#3,#4,$,$);
ENDSEC;
END-ISO-10303-21;"""

    import_response = orchestrator_client.post(
        "/ifc/federation/import",
        json={
            "project_id": project.project_id,
            "revision_id": revision_id,
            "imports": [
                {
                    "filename": "wall.ifc",
                    "model_name": "Architectural link",
                    "discipline_hint": "vesta",
                    "ifc_content": wall_ifc,
                    "coordinate_system": "shared_project_base",
                },
                {
                    "filename": "door.ifc",
                    "model_name": "Hydraulic link",
                    "discipline_hint": "netuno",
                    "ifc_content": door_ifc,
                    "coordinate_system": "shared_project_base",
                },
            ],
        },
    )
    assert import_response.status_code == 200
    import_payload = import_response.json()
    assert import_payload["ok"] is True
    assert import_payload["count"] == 2

    linked_models_response = orchestrator_client.get(
        f"/ifc/federation/linked-models?project_id={project.project_id}&revision_id={revision_id}"
    )
    assert linked_models_response.status_code == 200
    linked_models_payload = linked_models_response.json()
    assert linked_models_payload["count"] == 2
    assert {item["discipline_hint"] for item in linked_models_payload["linked_models"]} == {"vesta", "netuno"}

    clash_review_response = orchestrator_client.post(
        "/ifc/federation/clash-review",
        json={"project_id": project.project_id, "revision_id": revision_id, "requested_by": "pytest"},
    )
    assert clash_review_response.status_code == 200
    clash_review_payload = clash_review_response.json()
    assert clash_review_payload["ok"] is True
    assert "summary" in clash_review_payload

    clash_report_response = orchestrator_client.get(
        f"/ifc/federation/clash-report?project_id={project.project_id}&revision_id={revision_id}"
    )
    assert clash_report_response.status_code == 200
    clash_report_payload = clash_report_response.json()
    assert clash_report_payload["project_id"] == project.project_id
    assert clash_report_payload["revision_id"] == revision_id
