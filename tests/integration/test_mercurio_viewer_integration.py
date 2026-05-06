from __future__ import annotations

import importlib.util
import os
import uuid
from pathlib import Path

from fastapi.testclient import TestClient

from apps.core.project_model import create_project


IFC_SAMPLE = """ISO-10303-21;
HEADER;
FILE_DESCRIPTION(('IFC test'),2);
FILE_NAME('viewer.ifc','2026-03-13',('user'),(''),'Mercurio v1','');
FILE_SCHEMA(('IFC2X3'));
ENDSEC;
DATA;
#1 = IFCWALL('Wall-1',#0,#0,$,'W1');
#2 = IFCWALL('Wall-2',#0,#0,$,'W2');
#3 = IFCSLAB('Slab-1',#0,#0,$,'S1');
#4 = IFCDOOR('Door-1',#0,#0,$,'D1');
#5 = IFCWINDOW('Window-1',#0,#0,$,'WIN1');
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


def test_mercurio_ifc_to_glb_to_vesta_viewer(monkeypatch, tmp_path):
  monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
  project = create_project("MERCURIO_VIEWER", "Mercurio Viewer")

  mercurio_app = _load_app(tmp_path, "apps/mercurio/engine_mercurio_app.py", "engine_mercurio_app")
  mercurio_client = TestClient(mercurio_app)

  import_response = mercurio_client.post(
    "/mercurio/importIFC",
    params={"filename": "viewer.ifc", "ifc_content": IFC_SAMPLE},
  )
  assert import_response.status_code == 200
  import_payload = import_response.json()

  convert_response = mercurio_client.post(
    "/tools/mercurio/convert",
    json={
      "src_path": import_payload["manifest"]["ifc_path"],
      "dst_path": import_payload["manifest"]["glb_path"],
      "fmt": "glb",
      "options": {"import_id": import_payload["import_id"]},
    },
  )
  assert convert_response.status_code == 200
  assert Path(convert_response.json()["dst_path"]).exists()

  vesta_app = _load_app(tmp_path, "apps/vesta/engine_vesta_app.py", "engine_vesta_app")
  vesta_client = TestClient(vesta_app)

  open_response = vesta_client.post(
    "/vesta/scene/from_mercurio_import",
    json={
      "import_id": import_payload["import_id"],
      "level_id": "L1",
      "project_id": project.project_id,
    },
  )
  assert open_response.status_code == 200
  open_payload = open_response.json()
  assert open_payload["ok"] is True
  assert open_payload["supported_entities"] >= 4

  walls_response = vesta_client.get("/vesta/walls")
  slabs_response = vesta_client.get("/vesta/slabs")
  doors_response = vesta_client.get("/vesta/doors")
  windows_response = vesta_client.get("/vesta/windows")
  assert walls_response.status_code == 200
  assert slabs_response.status_code == 200
  assert doors_response.status_code == 200
  assert windows_response.status_code == 200

  assert len(walls_response.json()["items"]) >= 1
  assert len(slabs_response.json()["items"]) >= 1
  assert len(doors_response.json()["items"]) >= 1
  assert len(windows_response.json()["items"]) >= 1
