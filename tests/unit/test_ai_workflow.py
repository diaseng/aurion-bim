from __future__ import annotations

import importlib.util
import os
import time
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


def test_ai_workflow_contract_and_frontend_surface(monkeypatch, tmp_path):
  monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
  create_project("AI_UNIT_001", "AI Unit Project")

  athena_app = _load_app(tmp_path, "apps/athena/engine_athena_app.py", "engine_athena_app")
  minerva_app = _load_app(tmp_path, "apps/minerva/engine_minerva_app.py", "engine_minerva_app")
  athena_client = TestClient(athena_app)
  minerva_client = TestClient(minerva_app)

  athena_response = athena_client.post(
    "/athena/jobs/submit",
    json={
      "design_problem": "Review imported IFC and propose safe BIM corrections",
      "constraints": {
        "project_id": "AI_UNIT_001",
        "wall_count": 1,
        "door_count": 0,
        "window_count": 0,
      },
      "objectives": ["performance", "constructability"],
      "model_type": "optimization",
      "iterations": 12,
      "population_size": 10,
    },
  )
  assert athena_response.status_code == 200
  athena_submit = athena_response.json()
  assert athena_submit["status"] == "queued"

  athena_job = _poll_athena_job(athena_client, athena_submit["job_id"])
  assert athena_job["status"] == "done"
  assert athena_job["results"]["algorithm_used"] in {"genetic_algorithm", "neural_network"}
  assert len(athena_job["results"]["design_recommendations"]) >= 1

  minerva_response = minerva_client.post(
    "/minerva/jobs/submit",
    json={
      "kind": "ai_review",
      "data": {
        "project_id": "AI_UNIT_001",
        "import_id": "IMP_AI_UNIT",
        "manifest": {
          "import_id": "IMP_AI_UNIT",
          "entities_count": {"IfcWall": 1, "IfcSlab": 1, "IfcDoor": 0, "IfcWindow": 0},
        },
        "snapshot": {
          "walls": [{"id": "W_AI_001", "x1": 0.0, "y1": 0.0, "x2": 2.4, "y2": 0.0, "height_m": 2.8}],
          "slabs": [{"id": "S_AI_001"}],
          "doors": [],
          "windows": [],
        },
        "scene_summary": {"counts": {"walls": 1, "slabs": 1, "doors": 0, "windows": 0}},
        "athena_results": athena_job["results"],
      },
    },
  )
  assert minerva_response.status_code == 200
  minerva_submit = minerva_response.json()
  assert minerva_submit["ok"] is True

  minerva_job_response = minerva_client.get(f"/minerva/jobs/{minerva_submit['job_id']}")
  assert minerva_job_response.status_code == 200
  minerva_job = minerva_job_response.json()
  assert minerva_job["status"] == "done"
  assert minerva_job["manifest"]["issue_count"] >= 1
  assert minerva_job["manifest"]["suggestion_count"] >= 1
  assert minerva_job["results"]["summary"]["actionable_suggestions"] >= 1
  assert minerva_job["results"]["suggestions"][0]["kind"] == "update_wall"
  assert "apply_payload" in minerva_job["results"]["suggestions"][0]

  project_root = Path(__file__).resolve().parents[2]
  ai_module = (project_root / "frontend" / "src" / "modules" / "AIModule.tsx").read_text(encoding="utf-8")
  router_text = (project_root / "frontend" / "src" / "app" / "ModuleRouter.tsx").read_text(encoding="utf-8")
  sidebar_text = (project_root / "frontend" / "src" / "components" / "layout" / "Sidebar.tsx").read_text(encoding="utf-8")
  hub_config = (project_root / "frontend" / "src" / "modules" / "productHubConfig.ts").read_text(encoding="utf-8")
  modules_index = (project_root / "frontend" / "src" / "modules" / "index.ts").read_text(encoding="utf-8")
  api_text = (project_root / "frontend" / "src" / "api" / "ai.ts").read_text(encoding="utf-8")
  scene_text = (project_root / "frontend" / "src" / "modules" / "shared" / "environmentScene.ts").read_text(encoding="utf-8")

  assert "export const AIModule" in ai_module
  assert "/athena/jobs/submit" in api_text
  assert "/minerva/jobs/submit" in api_text
  assert "/vesta/walls/update" in api_text
  assert "buildAIWorkflowViewerScene" in ai_module
  assert "case 'athena'" in router_text
  assert "id: 'athena'" not in sidebar_text
  assert "AI Workflow" not in sidebar_text
  assert "targetModule: 'athena'" not in hub_config
  assert "export { AIModule }" in modules_index
  assert "buildAIWorkflowViewerScene" in scene_text
