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


def _publish_vesta_revision(orchestrator_client: TestClient, project_id: str, element_id: str):
  response = orchestrator_client.post(
    f"/projects/{project_id}/publish",
    json={
      "project_id": project_id,
      "discipline": "vesta",
      "delta": {
        "discipline": "vesta",
        "revision_id": "",
        "created_at": "2026-03-16T11:00:00Z",
        "created_by": "integration-test",
        "operations": [
          {
            "operation": "upsert",
            "element_id": element_id,
            "element": {
              "id": element_id,
              "discipline": "vesta",
              "element_type": "wall",
              "ifc_class": "IfcWall",
              "params": {
                "x1": 0,
                "y1": 0,
                "x2": 5,
                "y2": 0,
                "height": 2.8,
                "thickness": 0.15,
              },
              "geometry_ref": None,
              "sinapi_code": None,
              "level_id": "L1",
              "phase_id": None,
              "created_at": "2026-03-16T11:00:00Z",
              "updated_by": "integration-test",
            },
          }
        ],
      },
    },
  )
  assert response.status_code == 200
  assert response.json()["success"] is True
  return response.json()["revision_id"]


def test_collaborative_review_flow_with_highlight(monkeypatch, tmp_path):
  monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
  orchestrator_app = _load_app(tmp_path, "apps/orchestrator/orchestrator_app.py", "orchestrator_app")
  orchestrator_client = TestClient(orchestrator_app)

  create_project = orchestrator_client.post(
    "/projects",
    json={
      "project_id": "COLLAB_REVIEW_FLOW",
      "name": "Collaborative Review Flow",
      "description": "SAFE MODE review integration flow",
    },
  )
  assert create_project.status_code == 200

  revision_id = _publish_vesta_revision(orchestrator_client, "COLLAB_REVIEW_FLOW", "W_REVIEW_FLOW_001")

  comment_response = orchestrator_client.post(
    "/projects/COLLAB_REVIEW_FLOW/reviews/comments",
    json={
      "revision_id": revision_id,
      "discipline": "vesta",
      "element_id": "W_REVIEW_FLOW_001",
      "author": "alice",
      "author_name": "Alice",
      "reviewer": "bob",
      "message": "Existe conflito de compatibilizacao nesta parede.",
    },
  )
  assert comment_response.status_code == 200
  comment_payload = comment_response.json()
  assert comment_payload["comment"]["highlightable"] is True
  comment_id = comment_payload["comment"]["comment_id"]

  assign_response = orchestrator_client.post(
    "/projects/COLLAB_REVIEW_FLOW/reviews/assign",
    json={
      "revision_id": revision_id,
      "discipline": "vesta",
      "assigned_to": "coord_team",
      "reviewer": "bob",
    },
  )
  assert assign_response.status_code == 200
  assert assign_response.json()["review"]["assigned_to"] == "coord_team"

  request_changes_response = orchestrator_client.post(
    "/projects/COLLAB_REVIEW_FLOW/reviews/request-changes",
    json={
      "revision_id": revision_id,
      "discipline": "vesta",
      "reviewer": "bob",
      "reviewer_name": "Bob",
      "message": "Rever a solucao antes de aprovar.",
    },
  )
  assert request_changes_response.status_code == 200
  assert request_changes_response.json()["review"]["status"] == "changes_requested"

  resolve_response = orchestrator_client.post(
    "/projects/COLLAB_REVIEW_FLOW/reviews/comments",
    json={
      "revision_id": revision_id,
      "discipline": "vesta",
      "author": "alice",
      "action": "resolve",
      "comment_id": comment_id,
      "message": "Parede ajustada e revisada.",
    },
  )
  assert resolve_response.status_code == 200
  assert resolve_response.json()["comment"]["status"] == "resolved"

  approve_response = orchestrator_client.post(
    "/projects/COLLAB_REVIEW_FLOW/reviews/approve",
    json={
      "revision_id": revision_id,
      "discipline": "vesta",
      "reviewer": "bob",
      "reviewer_name": "Bob",
      "message": "Aprovado apos ajuste.",
    },
  )
  assert approve_response.status_code == 200
  assert approve_response.json()["review"]["status"] == "approved"

  summary_response = orchestrator_client.get("/projects/COLLAB_REVIEW_FLOW/reviews")
  assert summary_response.status_code == 200
  summary = summary_response.json()
  assert summary["review_count"] == 1
  assert summary["comment_count"] == 1
  assert summary["open_comment_count"] == 0
  assert summary["reviews"][0]["highlighted_element_ids"] == ["W_REVIEW_FLOW_001"]
  assert summary["reviews"][0]["latest_decision"]["action"] == "approve"

  project_root = Path(__file__).resolve().parents[2]
  review_api = (project_root / "frontend" / "src" / "api" / "reviews.ts").read_text(encoding="utf-8")
  workspace_text = (
    project_root / "frontend" / "src" / "modules" / "shared" / "DisciplineWorkspace.tsx"
  ).read_text(encoding="utf-8")
  viewer_text = (
    project_root / "frontend" / "src" / "components" / "viewer" / "BIMViewer.tsx"
  ).read_text(encoding="utf-8")

  assert "/projects/${projectId}/reviews/comments" in review_api
  assert "/projects/${projectId}/reviews/request-changes" in review_api
  assert "Collaborative Review" in workspace_text
  assert "Resolver" in workspace_text
  assert "highlighted_elements" in viewer_text
  assert "Highlight:" in viewer_text
