from __future__ import annotations

import importlib.util
import os
import time
import uuid
from pathlib import Path

from fastapi.testclient import TestClient

from apps.core.project_model import create_project


IFC_SAMPLE = """ISO-10303-21;
HEADER;
FILE_DESCRIPTION(('IFC AI test'),2);
FILE_NAME('ai.ifc','2026-03-16',('user'),(''),'Mercurio v1','');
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


def _poll_athena_job(client: TestClient, job_id: str, timeout_seconds: float = 12.0):
  deadline = time.time() + timeout_seconds
  last_payload = None
  while time.time() < deadline:
    response = client.get(f"/athena/jobs/{job_id}")
    assert response.status_code == 200
    last_payload = response.json()
    if last_payload["status"] in {"done", "failed"}:
      return last_payload
    time.sleep(0.35)
  raise AssertionError(f"Athena job {job_id} did not complete in time. Last payload: {last_payload}")


def test_ai_project_flow_from_ifc_to_apply(monkeypatch, tmp_path):
  monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
  project = create_project("AI_FLOW_001", "AI Flow Project", "Workflow validation")

  mercurio_app = _load_app(tmp_path, "apps/mercurio/engine_mercurio_app.py", "engine_mercurio_app")
  vesta_app = _load_app(tmp_path, "apps/vesta/engine_vesta_app.py", "engine_vesta_app")
  athena_app = _load_app(tmp_path, "apps/athena/engine_athena_app.py", "engine_athena_app")
  minerva_app = _load_app(tmp_path, "apps/minerva/engine_minerva_app.py", "engine_minerva_app")

  mercurio_client = TestClient(mercurio_app)
  vesta_client = TestClient(vesta_app)
  athena_client = TestClient(athena_app)
  minerva_client = TestClient(minerva_app)

  import_response = mercurio_client.post(
    "/mercurio/importIFC",
    params={"filename": "ai_flow.ifc", "ifc_content": IFC_SAMPLE},
  )
  assert import_response.status_code == 200
  import_payload = import_response.json()
  import_id = import_payload["import_id"]

  open_response = vesta_client.post(
    "/vesta/scene/from_mercurio_import",
    json={
      "import_id": import_id,
      "level_id": "L1",
      "project_id": project.project_id,
    },
  )
  assert open_response.status_code == 200
  assert open_response.json()["ok"] is True

  walls_response = vesta_client.get("/vesta/walls")
  slabs_response = vesta_client.get("/vesta/slabs")
  doors_response = vesta_client.get("/vesta/doors")
  windows_response = vesta_client.get("/vesta/windows")
  summary_response = vesta_client.get("/vesta/scene/summary")
  assert walls_response.status_code == 200
  assert slabs_response.status_code == 200
  assert summary_response.status_code == 200

  walls = walls_response.json()["items"]
  first_wall = walls[0]
  original_length = abs(float(first_wall["x2"]) - float(first_wall["x1"]))

  athena_response = athena_client.post(
    "/athena/jobs/submit",
    json={
      "design_problem": f"Review IFC import {import_id} for project {project.project_id}",
      "constraints": {
        "project_id": project.project_id,
        "import_id": import_id,
        "wall_count": len(walls),
        "slab_count": len(slabs_response.json()["items"]),
        "door_count": len(doors_response.json()["items"]),
        "window_count": len(windows_response.json()["items"]),
      },
      "objectives": ["performance", "constructability", "sustainability"],
      "model_type": "optimization",
      "iterations": 16,
      "population_size": 12,
    },
  )
  assert athena_response.status_code == 200
  athena_job = _poll_athena_job(athena_client, athena_response.json()["job_id"])
  assert athena_job["status"] == "done"

  minerva_submit = minerva_client.post(
    "/minerva/jobs/submit",
    json={
      "kind": "ai_review",
      "data": {
        "project_id": project.project_id,
        "import_id": import_id,
        "manifest": import_payload["manifest"],
        "snapshot": {
          "walls": walls,
          "slabs": slabs_response.json()["items"],
          "doors": doors_response.json()["items"],
          "windows": windows_response.json()["items"],
        },
        "scene_summary": summary_response.json(),
        "athena_results": athena_job["results"],
      },
    },
  )
  assert minerva_submit.status_code == 200
  minerva_job_response = minerva_client.get(f"/minerva/jobs/{minerva_submit.json()['job_id']}")
  assert minerva_job_response.status_code == 200
  minerva_job = minerva_job_response.json()
  assert minerva_job["status"] == "done"
  assert minerva_job["results"]["summary"]["issue_count"] >= 1

  actionable = [item for item in minerva_job["results"]["suggestions"] if item.get("apply_payload")]
  assert actionable
  apply_payload = actionable[0]["apply_payload"]

  apply_response = vesta_client.post("/vesta/walls/update", json=apply_payload)
  assert apply_response.status_code == 200
  assert apply_response.json()["updated"] is True

  wall_after_response = vesta_client.get(f"/vesta/walls/{apply_payload['id']}")
  assert wall_after_response.status_code == 200
  wall_after = wall_after_response.json()
  updated_length = abs(float(wall_after["x2"]) - float(wall_after["x1"]))

  assert updated_length >= original_length
  assert updated_length >= 3.19
