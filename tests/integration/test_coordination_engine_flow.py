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


def test_coordination_engine_flow_with_review_and_frontend_contract(monkeypatch, tmp_path):
  monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
  orchestrator_app = _load_app(tmp_path, "apps/orchestrator/orchestrator_app.py", "coordination_orchestrator")
  client = TestClient(orchestrator_app)

  project_id = "COORDINATION_FLOW_001"
  create_project = client.post(
    "/projects",
    json={
      "project_id": project_id,
      "name": "Coordination Flow",
      "description": "SAFE MODE clash detection",
    },
  )
  assert create_project.status_code == 200

  revision = client.post(
    f"/projects/{project_id}/revisions/create",
    json={"description": "coordination bootstrap", "created_by": "integration-test"},
  )
  assert revision.status_code == 200
  revision_id = revision.json()["revision_id"]

  structural = client.post(
    f"/projects/{project_id}/revisions/{revision_id}/structural/analysis",
    json={
      "id": "STR_COORD",
      "floor": "L1",
      "columns": [{"id": "COL_COORD", "position": [0, 0, 0], "width_m": 0.3, "depth_m": 0.3, "height_m": 3}],
      "beams": [{"id": "BEAM_COORD", "start": [0, 0, 2.6], "end": [4, 0, 2.6], "width_m": 0.3, "height_m": 0.45}],
      "foundations": [],
    },
  )
  assert structural.status_code == 200

  electrical = client.post(
    f"/projects/{project_id}/revisions/{revision_id}/electrical/condutos",
    json={
      "id": "CDT_COORD",
      "floor": "L1",
      "start": [0, 0, 2.6],
      "end": [4, 0, 2.6],
      "diameter_mm": 32,
      "circuit_id": "CIR_COORD",
    },
  )
  assert electrical.status_code == 200

  hydraulic = client.post(
    f"/projects/{project_id}/revisions/{revision_id}/hydraulic/network",
    json={
      "id": "HYD_COORD",
      "floor": "L1",
      "segments": [{"id": "PIPE_COORD", "start": [0, 0, 2.6], "end": [4, 0, 2.6], "diameter_mm": 40, "flow_lpm": 12}],
      "fixtures": [{"id": "FXT_COORD", "fixture_type": "tap", "position": [4, 0, 2.6], "flow_lpm": 12}],
      "reservoirs": [],
      "pumps": [],
    },
  )
  assert hydraulic.status_code == 200

  coordination_run = client.post(
    f"/projects/{project_id}/revisions/{revision_id}/coordination/run",
    json={"requested_by": "coord_lead"},
  )
  assert coordination_run.status_code == 200
  run_payload = coordination_run.json()
  assert run_payload["clash_count"] >= 2
  assert "electrical" in run_payload["snapshot_counts"]
  assert "structural" in run_payload["snapshot_counts"]

  clashes_response = client.get(
    f"/projects/{project_id}/revisions/{revision_id}/coordination/clashes"
  )
  assert clashes_response.status_code == 200
  clashes_payload = clashes_response.json()
  assert clashes_payload["clash_count"] >= 2

  electrical_clash = next(
    clash
    for clash in clashes_payload["clashes"]
    if clash["source_element_id"] == "CDT_COORD" and clash["target_element_id"] == "BEAM_COORD"
  )
  hydraulic_clash = next(
    clash
    for clash in clashes_payload["clashes"]
    if clash["source_element_id"] == "PIPE_COORD" and clash["target_element_id"] == "BEAM_COORD"
  )

  review_response = client.post(
    f"/projects/{project_id}/revisions/{revision_id}/coordination/clashes/{electrical_clash['clash_id']}/review",
    json={
      "author": "alice",
      "author_name": "Alice",
      "reviewer": "coord",
      "assigned_to": "coord_team",
      "message": "Abrir issue de compatibilizacao para este clash.",
    },
  )
  assert review_response.status_code == 200
  review_payload = review_response.json()
  assert review_payload["clash"]["status"] == "reviewed"
  assert review_payload["review"]["discipline"] == "coordination"
  assert review_payload["comment"]["element_id"] == "CDT_COORD"

  resolve_response = client.post(
    f"/projects/{project_id}/revisions/{revision_id}/coordination/clashes/{electrical_clash['clash_id']}/resolve",
    json={
      "actor": "alice",
      "actor_name": "Alice",
      "message": "Desvio aplicado no conduto.",
    },
  )
  assert resolve_response.status_code == 200
  assert resolve_response.json()["clash"]["status"] == "resolved"
  assert resolve_response.json()["comment"]["status"] == "resolved"

  ignore_response = client.post(
    f"/projects/{project_id}/revisions/{revision_id}/coordination/clashes/{hydraulic_clash['clash_id']}/ignore",
    json={
      "actor": "coord",
      "actor_name": "Coordinator",
      "message": "Ignorado por interferencia aceitavel em SAFE MODE.",
    },
  )
  assert ignore_response.status_code == 200
  assert ignore_response.json()["clash"]["status"] == "ignored"

  final_summary = client.get(
    f"/projects/{project_id}/revisions/{revision_id}/coordination/clashes"
  )
  assert final_summary.status_code == 200
  final_payload = final_summary.json()
  assert final_payload["status_counts"]["resolved"] >= 1
  assert final_payload["status_counts"]["ignored"] >= 1

  review_summary = client.get(f"/projects/{project_id}/reviews")
  assert review_summary.status_code == 200
  review_summary_payload = review_summary.json()
  assert review_summary_payload["review_count"] >= 1
  assert review_summary_payload["reviews"][0]["discipline"] == "coordination"

  project_root = Path(__file__).resolve().parents[2]
  coordination_api = (project_root / "frontend" / "src" / "api" / "coordination.ts").read_text(encoding="utf-8")
  workspace_text = (
    project_root / "frontend" / "src" / "modules" / "shared" / "DisciplineWorkspace.tsx"
  ).read_text(encoding="utf-8")
  viewer_text = (
    project_root / "frontend" / "src" / "components" / "viewer" / "BIMViewer.tsx"
  ).read_text(encoding="utf-8")

  assert "/projects/${projectId}/revisions/${revisionId}/coordination/clashes" in coordination_api
  assert "/projects/${projectId}/revisions/${revisionId}/coordination/run" in coordination_api
  assert "Coordination / Clashes" in workspace_text
  assert "Open in Review" in workspace_text
  assert "Run Coordination" in workspace_text
  assert "coordination?" in viewer_text
  assert "colorForCoordinationHighlight" in viewer_text
