from __future__ import annotations

import importlib.util
import os
import uuid
from pathlib import Path

from fastapi.testclient import TestClient


def _load_stadium_app(tmpdir: Path):
  project_root = Path(__file__).resolve().parents[2]
  os.environ["AURION_DATA_DIR"] = str(tmpdir)

  module_name = f"engine_stadium_app_{uuid.uuid4().hex}"
  spec = importlib.util.spec_from_file_location(module_name, str(project_root / "apps" / "stadium" / "engine_stadium_app.py"))
  if spec is None or spec.loader is None:
    raise RuntimeError("Unable to load Stadium app")
  module = importlib.util.module_from_spec(spec)
  spec.loader.exec_module(module)
  return module.app


def test_stadium_sports_flow_and_frontend_contract(monkeypatch, tmp_path):
  monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
  app = _load_stadium_app(tmp_path)
  client = TestClient(app)

  court_response = client.post(
    "/stadium/courts",
    json={
      "id": "COURT_001",
      "sport_type": "basketball",
      "dimensions": [28.0, 15.0],
      "surface_type": "wood",
      "sinapi_code": "SINAPI_COURT",
    },
  )
  assert court_response.status_code == 200

  equipment_response = client.post(
    "/stadium/equipment",
    json={
      "id": "EQP_001",
      "type": "hoop",
      "position": [2.0, 7.5, 0.0],
      "dimensions": [1.8, 0.6, 3.05],
      "sinapi_code": "SINAPI_HOOP",
    },
  )
  assert equipment_response.status_code == 200

  lighting_response = client.post(
    "/stadium/lighting",
    json={
      "id": "LIGHT_001",
      "type": "floodlight",
      "position": [0.0, 0.0, 0.0],
      "power_watts": 1200.0,
      "coverage_area": 140.0,
      "sinapi_code": "SINAPI_LIGHT",
    },
  )
  assert lighting_response.status_code == 200

  assert client.get("/stadium/courts").json()["courts"][0]["sport_type"] == "basketball"
  assert client.get("/stadium/equipment").json()["equipment"][0]["type"] == "hoop"
  assert client.get("/stadium/lighting").json()["lighting"][0]["power_watts"] == 1200.0

  project_root = Path(__file__).resolve().parents[2]
  module_text = (project_root / "frontend" / "src" / "modules" / "StadiumModule.tsx").read_text(encoding="utf-8")
  router_text = (project_root / "frontend" / "src" / "app" / "ModuleRouter.tsx").read_text(encoding="utf-8")
  sidebar_text = (project_root / "frontend" / "src" / "components" / "layout" / "Sidebar.tsx").read_text(encoding="utf-8")
  hub_config = (project_root / "frontend" / "src" / "modules" / "productHubConfig.ts").read_text(encoding="utf-8")
  modules_index = (project_root / "frontend" / "src" / "modules" / "index.ts").read_text(encoding="utf-8")

  assert "export const StadiumModule" in module_text
  assert "/stadium/courts" in module_text
  assert "/stadium/equipment" in module_text
  assert "/stadium/lighting" in module_text
  assert "buildStadiumViewerScene" in module_text
  assert "case 'stadium'" in router_text
  assert "id: 'stadium'" in sidebar_text
  assert "targetModule: 'stadium'" in hub_config
  assert "export { StadiumModule }" in modules_index
