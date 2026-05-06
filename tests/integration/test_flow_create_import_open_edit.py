"""
Offline smoke tests for:
Create project -> Import IFC -> Open/Edit model
"""

from __future__ import annotations

import importlib.util
import os
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from apps.core.project_model import create_project


def _load_app(tmpdir: Path, rel_file: str, module_prefix: str):
    project_root = Path(__file__).resolve().parents[2]
    os.environ["AURION_DATA_DIR"] = str(tmpdir)

    module_name = f"{module_prefix}_{uuid.uuid4().hex}"
    spec = importlib.util.spec_from_file_location(module_name, str(project_root / rel_file))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module from {rel_file}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.app


def test_create_project_rejects_invalid_payload(monkeypatch, tmp_path):
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))

    with pytest.raises(ValueError, match="project_id is required"):
        create_project("", "Valid Name")

    with pytest.raises(ValueError, match="name is required"):
        create_project("FLOW_INVALID", "")


def test_smoke_create_import_open_edit_flow_offline(monkeypatch, tmp_path):
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))

    project = create_project("FLOW001", "Flow Smoke Project", "Offline flow validation")
    assert project.project_id == "FLOW001"

    mercurio_app = _load_app(tmp_path, "apps/mercurio/engine_mercurio_app.py", "engine_mercurio_app")
    mercurio_client = TestClient(mercurio_app)

    # Invalid payload should be rejected.
    invalid_import = mercurio_client.post(
        "/mercurio/importIFC",
        params={"filename": "invalid.ifc", "ifc_content": "garbage payload without signature"},
    )
    assert invalid_import.status_code == 400

    ifc_content = """ISO-10303-21;
HEADER;
FILE_DESCRIPTION(('IFC test'),2);
FILE_NAME('model','2026-03-10',('user'),(''),'Mercurio v1','');
FILE_SCHEMA(('IFC2X3'));
ENDSEC;
DATA;
#1 = IFCWALL('Wall-1',#0,#0,$,'W1');
#2 = IFCSLAB('Slab-1',#0,#0,$,'S1');
ENDSEC;
END-ISO-10303-21;
"""

    import_resp = mercurio_client.post(
        "/mercurio/importIFC",
        params={"filename": "flow_model.ifc", "ifc_content": ifc_content},
    )
    assert import_resp.status_code == 200
    import_data = import_resp.json()
    assert import_data["ok"] is True
    import_id = import_data["import_id"]
    assert import_id

    vesta_app = _load_app(tmp_path, "apps/vesta/engine_vesta_app.py", "engine_vesta_app")
    vesta_client = TestClient(vesta_app)

    open_resp = vesta_client.post(
        "/vesta/scene/from_mercurio_import",
        json={"import_id": import_id, "level_id": "L1", "project_id": project.project_id},
    )
    assert open_resp.status_code == 200
    open_data = open_resp.json()
    assert open_data["ok"] is True
    assert open_data["supported_entities"] >= 1

    walls_resp = vesta_client.get("/vesta/walls")
    assert walls_resp.status_code == 200
    walls = walls_resp.json()["items"]
    assert len(walls) >= 1

    wall = walls[0]
    wall_id = wall["id"]
    x1 = float(wall["x1"])
    y1 = float(wall["y1"])
    x2 = float(wall["x2"])
    y2 = float(wall["y2"])

    edit_resp = vesta_client.post(
        "/vesta/walls/update",
        json={
            "id": wall_id,
            "x1": x1 + 0.5,
            "y1": y1 + 0.5,
            "x2": x2 + 0.5,
            "y2": y2 + 0.5,
            "apply_snapping": False,
        },
    )
    assert edit_resp.status_code == 200
    edit_data = edit_resp.json()
    assert edit_data["ok"] is True
    assert edit_data["updated"] is True

    wall_after_resp = vesta_client.get(f"/vesta/walls/{wall_id}")
    assert wall_after_resp.status_code == 200
    wall_after = wall_after_resp.json()
    assert wall_after["x1"] == round(x1 + 0.5, 6)
    assert wall_after["y1"] == round(y1 + 0.5, 6)
