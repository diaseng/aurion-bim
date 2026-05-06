from __future__ import annotations

import importlib.util
import os
import uuid
from pathlib import Path

from fastapi.testclient import TestClient


def _load_flora_app(tmpdir: Path):
  project_root = Path(__file__).resolve().parents[2]
  os.environ["AURION_DATA_DIR"] = str(tmpdir)

  module_name = f"engine_flora_app_{uuid.uuid4().hex}"
  spec = importlib.util.spec_from_file_location(module_name, str(project_root / "apps" / "flora" / "engine_flora_app.py"))
  if spec is None or spec.loader is None:
    raise RuntimeError("Unable to load Flora app")
  module = importlib.util.module_from_spec(spec)
  spec.loader.exec_module(module)
  return module.app


def test_flora_landscape_flow_and_safe_edit(monkeypatch, tmp_path):
  monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
  app = _load_flora_app(tmp_path)
  client = TestClient(app)

  plant_response = client.post(
    "/flora/plants",
    json={
      "id": "PLANT_001",
      "species": "ip amarelo",
      "position": [2.0, 3.0, 0.0],
      "height": 4.5,
      "canopy_radius": 1.8,
      "sinapi_code": "SINAPI_PLANT",
    },
  )
  assert plant_response.status_code == 200

  updated_plant_response = client.post(
    "/flora/plants",
    json={
      "id": "PLANT_001",
      "species": "ip amarelo",
      "position": [2.0, 3.0, 0.0],
      "height": 5.0,
      "canopy_radius": 2.0,
      "sinapi_code": "SINAPI_PLANT",
    },
  )
  assert updated_plant_response.status_code == 200

  irrigation_response = client.post(
    "/flora/irrigation",
    json={
      "id": "IRR_001",
      "type": "sprinkler",
      "coverage_area": 64.0,
      "flow_rate": 1.5,
      "sinapi_code": "SINAPI_IRR",
    },
  )
  assert irrigation_response.status_code == 200

  terrain_response = client.post(
    "/flora/terrain",
    json={
      "id": "LAND_001",
      "type": "lawn",
      "area": 30.0,
      "thickness": 0.12,
      "sinapi_code": "SINAPI_LAWN",
    },
  )
  assert terrain_response.status_code == 200

  plants_list = client.get("/flora/plants")
  assert plants_list.status_code == 200
  plants_payload = plants_list.json()
  assert len(plants_payload["plants"]) == 1
  assert plants_payload["plants"][0]["height"] == 5.0

  irrigation_list = client.get("/flora/irrigation")
  assert irrigation_list.status_code == 200
  assert irrigation_list.json()["systems"][0]["coverage_area"] == 64.0

  terrain_list = client.get("/flora/terrain")
  assert terrain_list.status_code == 200
  assert terrain_list.json()["elements"][0]["type"] == "lawn"
