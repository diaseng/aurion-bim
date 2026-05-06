from __future__ import annotations

import importlib.util
import os
import uuid
from pathlib import Path

from fastapi.testclient import TestClient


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


def test_collaboration_flow_with_vesta_wall_lock(monkeypatch, tmp_path):
  monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
  orchestrator_app = _load_app(tmp_path, "apps/orchestrator/orchestrator_app.py", "orchestrator_app")
  vesta_app = _load_app(tmp_path, "apps/vesta/engine_vesta_app.py", "engine_vesta_app")

  orchestrator_client = TestClient(orchestrator_app)
  vesta_client = TestClient(vesta_app)

  create_project = orchestrator_client.post(
    "/projects",
    json={
      "project_id": "COLLAB_FLOW_001",
      "name": "Collaboration Flow Project",
      "description": "Integration flow",
    },
  )
  assert create_project.status_code == 200

  create_wall = vesta_client.post(
    "/vesta/walls",
    json={
      "id": "W_FLOW_001",
      "level_id": "L1",
      "x1": 0.0,
      "y1": 0.0,
      "x2": 4.0,
      "y2": 0.0,
      "height_m": 2.8,
      "thickness_m": 0.15,
      "material": "Concrete Block",
      "sinapi_code": "",
    },
  )
  assert create_wall.status_code == 200

  session_a = orchestrator_client.post(
    "/projects/COLLAB_FLOW_001/collaboration/session",
    json={
      "user_id": "user_a",
      "user_name": "Alice",
      "active_module": "vesta",
      "active_element_id": "W_FLOW_001",
    },
  )
  assert session_a.status_code == 200

  session_b = orchestrator_client.post(
    "/projects/COLLAB_FLOW_001/collaboration/session",
    json={
      "user_id": "user_b",
      "user_name": "Bob",
      "active_module": "vesta",
    },
  )
  assert session_b.status_code == 200

  lock_a = orchestrator_client.post(
    "/projects/COLLAB_FLOW_001/collaboration/lock",
    json={
      "element_id": "W_FLOW_001",
      "element_type": "wall",
      "user_id": "user_a",
      "user_name": "Alice",
      "active_module": "vesta",
    },
  )
  assert lock_a.status_code == 200
  assert lock_a.json()["summary"]["lock_count"] == 1

  conflict_b = orchestrator_client.post(
    "/projects/COLLAB_FLOW_001/collaboration/lock",
    json={
      "element_id": "W_FLOW_001",
      "element_type": "wall",
      "user_id": "user_b",
      "user_name": "Bob",
      "active_module": "vesta",
    },
  )
  assert conflict_b.status_code == 409

  update_wall = vesta_client.post(
    "/vesta/walls/update",
    json={
      "id": "W_FLOW_001",
      "x1": 0.0,
      "y1": 0.0,
      "x2": 5.0,
      "y2": 0.0,
      "apply_snapping": True,
      "snap_to_grid": 0.1,
      "snap_vertex_tolerance": 0.05,
      "snap_edge_tolerance": 0.05,
    },
  )
  assert update_wall.status_code == 200
  assert update_wall.json()["updated"] is True

  unlock_a = orchestrator_client.delete("/projects/COLLAB_FLOW_001/collaboration/lock?element_id=W_FLOW_001&user_id=user_a")
  assert unlock_a.status_code == 200
  assert unlock_a.json()["summary"]["lock_count"] == 0

  lock_b = orchestrator_client.post(
    "/projects/COLLAB_FLOW_001/collaboration/lock",
    json={
      "element_id": "W_FLOW_001",
      "element_type": "wall",
      "user_id": "user_b",
      "user_name": "Bob",
      "active_module": "vesta",
    },
  )
  assert lock_b.status_code == 200
  assert lock_b.json()["lock"]["user_id"] == "user_b"

  summary = orchestrator_client.get("/projects/COLLAB_FLOW_001/collaboration")
  assert summary.status_code == 200
  payload = summary.json()
  assert payload["active_user_count"] == 2
  assert payload["lock_count"] == 1
  assert payload["last_editor"]["user_id"] == "user_b"
  assert payload["last_editor"]["element_id"] == "W_FLOW_001"

  wall_after = vesta_client.get("/vesta/walls/W_FLOW_001")
  assert wall_after.status_code == 200
  assert float(wall_after.json()["x2"]) >= 5.0

  leave_a = orchestrator_client.delete("/projects/COLLAB_FLOW_001/collaboration/session/user_a")
  leave_b = orchestrator_client.delete("/projects/COLLAB_FLOW_001/collaboration/session/user_b")
  assert leave_a.status_code == 200
  assert leave_b.status_code == 200
  assert leave_b.json()["active_user_count"] == 0
