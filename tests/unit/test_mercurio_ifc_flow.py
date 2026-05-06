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
FILE_NAME('mercurio.ifc','2026-03-13',('user'),(''),'Mercurio v1','');
FILE_SCHEMA(('IFC2X3'));
ENDSEC;
DATA;
#1 = IFCWALL('Wall-1',#0,#0,$,'W1');
#2 = IFCSLAB('Slab-1',#0,#0,$,'S1');
#3 = IFCDOOR('Door-1',#0,#0,$,'D1');
#4 = IFCWINDOW('Window-1',#0,#0,$,'WIN1');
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


def test_mercurio_import_convert_publish_and_load(monkeypatch, tmp_path):
  monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))

  project = create_project("MERCURIO_FLOW", "Mercurio Flow")

  app = _load_app(tmp_path, "apps/mercurio/engine_mercurio_app.py", "engine_mercurio_app")
  client = TestClient(app)

  import_response = client.post(
    "/mercurio/importIFC",
    params={"filename": "mercurio.ifc", "ifc_content": IFC_SAMPLE},
  )
  assert import_response.status_code == 200
  import_payload = import_response.json()
  assert import_payload["ok"] is True
  assert import_payload["manifest"]["convert_status"] == "pending"

  manifest = import_payload["manifest"]
  convert_response = client.post(
    "/tools/mercurio/convert",
    json={
      "src_path": manifest["ifc_path"],
      "dst_path": manifest["glb_path"],
      "fmt": "glb",
      "options": {"import_id": manifest["import_id"]},
    },
  )
  assert convert_response.status_code == 200
  convert_payload = convert_response.json()
  assert convert_payload["ok"] is True
  assert convert_payload["bytes_written"] > 0
  assert convert_payload["manifest"]["convert_status"] == "done"
  assert Path(convert_payload["dst_path"]).exists()

  status_response = client.get("/tools/mercurio/status")
  assert status_response.status_code == 200
  status_payload = status_response.json()
  assert status_payload["ok"] is True
  assert any(
    item["import_id"] == import_payload["import_id"] and item["convert_status"] == "done"
    for item in status_payload["imports"]
  )

  publish_response = client.post(f"/mercurio/projects/{project.project_id}/publish")
  assert publish_response.status_code == 200
  publish_payload = publish_response.json()
  assert publish_payload["success"] is True
  assert publish_payload["revision_id"] == "r0001"
  assert publish_payload["discipline"] == "mercurio"

  load_response = client.post(f"/mercurio/projects/{project.project_id}/load")
  assert load_response.status_code == 200
  load_payload = load_response.json()
  assert load_payload["discipline"] == "mercurio"
  assert load_payload["revision_id"] == publish_payload["revision_id"]
  assert load_payload["last_delta"]["delta_payload"]["import_id"] == import_payload["import_id"]
