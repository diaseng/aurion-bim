from __future__ import annotations

import importlib.util
import os
import uuid
from pathlib import Path

from fastapi.testclient import TestClient

from apps.core.project_model import create_project
from tests.unit.test_saturno_budget_flow import _load_saturno_app, _prepare_saturno_databases


IFC_SAMPLE = """ISO-10303-21;
HEADER;
FILE_DESCRIPTION(('IFC sprint68 flow'),2);
FILE_NAME('sprint68.ifc','2026-03-25',('user'),(''),'Mercurio v1','');
FILE_SCHEMA(('IFC2X3'));
ENDSEC;
DATA;
#1 = IFCWALL('Wall-1',#0,#0,$,'W1');
#2 = IFCSLAB('Slab-1',#0,#0,$,'S1');
ENDSEC;
END-ISO-10303-21;
"""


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


def test_e2e_product_flow_sprint68(monkeypatch, tmp_path):
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
    _prepare_saturno_databases(tmp_path)
    project = create_project("SPRINT68_FLOW", "Sprint 68 Flow", "Critical product flow validation")

    vesta_app = _load_app(tmp_path, "apps/vesta/engine_vesta_app.py", "engine_vesta_app")
    mercurio_app = _load_app(tmp_path, "apps/mercurio/engine_mercurio_app.py", "engine_mercurio_app")
    orchestrator_app = _load_app(tmp_path, "apps/orchestrator/orchestrator_app.py", "orchestrator_app")
    saturno_app = _load_saturno_app(tmp_path)

    vesta_client = TestClient(vesta_app)
    mercurio_client = TestClient(mercurio_app)
    orchestrator_client = TestClient(orchestrator_app)
    saturno_client = TestClient(saturno_app)

    wall_response = vesta_client.post(
        "/vesta/walls",
        json={
            "id": "W_FLOW_001",
            "level_id": "L1",
            "x1": 0,
            "y1": 0,
            "x2": 4,
            "y2": 0,
            "height_m": 2.8,
            "thickness_m": 0.15,
            "material": "Concrete Block",
            "sinapi_code": "SINAPI_001",
        },
    )
    assert wall_response.status_code == 200

    update_response = vesta_client.post(
        "/vesta/walls/update",
        json={
            "id": "W_FLOW_001",
            "x1": 0.5,
            "y1": 0.0,
            "x2": 5.0,
            "y2": 0.0,
            "apply_snapping": True,
        },
    )
    assert update_response.status_code == 200
    assert update_response.json()["updated"] is True

    vesta_publish = vesta_client.post(f"/vesta/projects/{project.project_id}/publish")
    assert vesta_publish.status_code == 200
    assert vesta_publish.json()["revision_id"] == "r0001"

    import_response = mercurio_client.post(
        "/mercurio/importIFC",
        params={"filename": "sprint68.ifc", "ifc_content": IFC_SAMPLE},
    )
    assert import_response.status_code == 200
    import_payload = import_response.json()
    assert import_payload["ok"] is True

    open_response = vesta_client.post(
        "/vesta/scene/from_mercurio_import",
        json={
            "import_id": import_payload["import_id"],
            "level_id": "L1",
            "project_id": project.project_id,
        },
    )
    assert open_response.status_code == 200
    assert open_response.json()["ok"] is True

    mercurio_publish = mercurio_client.post(f"/mercurio/projects/{project.project_id}/publish")
    assert mercurio_publish.status_code == 200
    assert mercurio_publish.json()["revision_id"] == "r0002"

    budget_response = saturno_client.post(
        "/saturno/budget/from_vesta",
        json={
            "month": "2026-03",
            "uf": "SP",
            "project_id": project.project_id,
            "scene": {
                "walls": [{"id": "W_FLOW_001", "x1": 0.5, "y1": 0.0, "x2": 5.0, "y2": 0.0, "height_m": 2.8}],
                "slabs": [{"id": "S_FLOW_001", "polygon": [[0, 0], [5, 0], [5, 4], [0, 4]]}],
                "doors": [],
                "windows": [],
            },
        },
    )
    assert budget_response.status_code == 200
    budget_payload = budget_response.json()
    assert budget_payload["ok"] is True
    assert budget_payload["totals"]["cost_subtotal"] > 0

    saturno_publish = saturno_client.post(f"/saturno/projects/{project.project_id}/publish")
    assert saturno_publish.status_code == 200
    assert saturno_publish.json()["success"] is True

    federation_response = orchestrator_client.get(f"/projects/{project.project_id}/federation")
    assert federation_response.status_code == 200
    federation_payload = federation_response.json()
    assert federation_payload["merged_elements"] >= 1
    assert "vesta" in federation_payload["disciplines"]
    assert "mercurio" in federation_payload["disciplines"]

    revisions_response = orchestrator_client.get(f"/projects/{project.project_id}/revisions")
    assert revisions_response.status_code == 200
    revisions_payload = revisions_response.json()
    disciplines = {revision["discipline"] for revision in revisions_payload}
    assert {"vesta", "mercurio", "saturno"}.issubset(disciplines)
