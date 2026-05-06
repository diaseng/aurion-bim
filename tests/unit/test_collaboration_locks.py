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


def test_collaboration_locks_presence_and_frontend_contract(monkeypatch, tmp_path):
  monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
  app = _load_app(tmp_path, "apps/orchestrator/orchestrator_app.py", "orchestrator_app")
  client = TestClient(app)

  create_response = client.post(
    "/projects",
    json={
      "project_id": "COLLAB_UNIT_001",
      "name": "Collaboration Unit Project",
      "description": "SAFE MODE collaboration test",
    },
  )
  assert create_response.status_code == 200

  session_a = client.post(
    "/projects/COLLAB_UNIT_001/collaboration/session",
    json={
      "user_id": "user_a",
      "user_name": "Alice",
      "active_module": "vesta",
    },
  )
  assert session_a.status_code == 200
  assert session_a.json()["active_user_count"] == 1

  session_b = client.post(
    "/projects/COLLAB_UNIT_001/collaboration/session",
    json={
      "user_id": "user_b",
      "user_name": "Bob",
      "active_module": "saturno",
    },
  )
  assert session_b.status_code == 200
  assert session_b.json()["active_user_count"] == 2

  lock_a = client.post(
    "/projects/COLLAB_UNIT_001/collaboration/lock",
    json={
      "element_id": "W_COLL_001",
      "element_type": "wall",
      "user_id": "user_a",
      "user_name": "Alice",
      "active_module": "vesta",
    },
  )
  assert lock_a.status_code == 200
  lock_payload = lock_a.json()
  assert lock_payload["ok"] is True
  assert lock_payload["lock"]["user_id"] == "user_a"
  assert lock_payload["summary"]["lock_count"] == 1
  assert lock_payload["summary"]["last_editor"]["user_id"] == "user_a"

  conflict = client.post(
    "/projects/COLLAB_UNIT_001/collaboration/lock",
    json={
      "element_id": "W_COLL_001",
      "element_type": "wall",
      "user_id": "user_b",
      "user_name": "Bob",
      "active_module": "vesta",
    },
  )
  assert conflict.status_code == 409
  assert "bloqueado" in conflict.json()["detail"].lower()

  summary = client.get("/projects/COLLAB_UNIT_001/collaboration")
  assert summary.status_code == 200
  summary_payload = summary.json()
  assert summary_payload["active_user_count"] == 2
  assert summary_payload["lock_count"] == 1
  assert {item["user_id"] for item in summary_payload["active_users"]} == {"user_a", "user_b"}

  unlock_a = client.delete("/projects/COLLAB_UNIT_001/collaboration/lock?element_id=W_COLL_001&user_id=user_a")
  assert unlock_a.status_code == 200
  assert unlock_a.json()["summary"]["lock_count"] == 0

  leave_b = client.delete("/projects/COLLAB_UNIT_001/collaboration/session/user_b")
  assert leave_b.status_code == 200
  assert leave_b.json()["active_user_count"] == 1

  project_root = Path(__file__).resolve().parents[2]
  collaboration_api = (project_root / "frontend" / "src" / "api" / "collaboration.ts").read_text(encoding="utf-8")
  workspace_text = (project_root / "frontend" / "src" / "modules" / "shared" / "DisciplineWorkspace.tsx").read_text(encoding="utf-8")
  viewer_text = (project_root / "frontend" / "src" / "components" / "viewer" / "BIMViewer.tsx").read_text(encoding="utf-8")

  assert "/projects/${projectId}/collaboration" in collaboration_api
  assert "/projects/${projectId}/collaboration/lock" in collaboration_api
  assert "handleToggleLock" in workspace_text
  assert "Bloqueado por" in workspace_text
  assert "Usuarios ativos" in viewer_text
  assert "Ultimo editor" in viewer_text
