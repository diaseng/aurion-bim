from __future__ import annotations

import importlib.util
import os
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


def test_topos_urban_flora_product_flow(monkeypatch, tmp_path):
  monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
  project = create_project(
    "ENVIRONMENT_FLOW",
    "Environment Flow",
    metadata={"site_area": 900.0, "scenario": "district"},
  )

  topos_app = _load_app(tmp_path, "apps/topos/engine_topos_app.py", "engine_topos_app")
  flora_app = _load_app(tmp_path, "apps/flora/engine_flora_app.py", "engine_flora_app")
  orchestrator_app = _load_app(tmp_path, "apps/orchestrator/orchestrator_app.py", "orchestrator_app")

  topos_client = TestClient(topos_app)
  flora_client = TestClient(flora_app)
  orchestrator_client = TestClient(orchestrator_app)

  terrain_response = topos_client.post(
    "/topos/terrain",
    json={
      "id": "TOPO_FLOW",
      "points": [
        {"id": "P1", "position": [0, 0, 0], "elevation": 0},
        {"id": "P2", "position": [8, 0, 0.5], "elevation": 0.5},
        {"id": "P3", "position": [0, 8, 0.2], "elevation": 0.2},
        {"id": "P4", "position": [8, 8, 0.8], "elevation": 0.8},
      ],
      "triangles": [[0, 1, 3], [0, 3, 2]],
      "area_m2": 64.0,
    },
  )
  assert terrain_response.status_code == 200

  excavation_response = topos_client.post(
    "/topos/excavation",
    json={
      "id": "EXC_FLOW",
      "cut_volume": 36.0,
      "fill_volume": 12.0,
      "net_volume": -24.0,
      "sinapi_code": "SINAPI_ESC",
    },
  )
  assert excavation_response.status_code == 200

  plant_response = flora_client.post(
    "/flora/plants",
    json={
      "id": "PLANT_FLOW",
      "species": "palmeira",
      "position": [4.0, 5.0, 0.0],
      "height": 6.0,
      "canopy_radius": 1.6,
      "sinapi_code": "SINAPI_PLANT",
    },
  )
  assert plant_response.status_code == 200

  irrigation_response = flora_client.post(
    "/flora/irrigation",
    json={
      "id": "IRR_FLOW",
      "type": "drip",
      "coverage_area": 48.0,
      "flow_rate": 1.1,
      "sinapi_code": "SINAPI_IRR",
    },
  )
  assert irrigation_response.status_code == 200

  landscape_response = flora_client.post(
    "/flora/terrain",
    json={
      "id": "LAND_FLOW",
      "type": "mulch",
      "area": 18.0,
      "thickness": 0.08,
      "sinapi_code": "SINAPI_MULCH",
    },
  )
  assert landscape_response.status_code == 200

  city_model_response = orchestrator_client.get(
    "/simulation/city-model",
    params={"project_id": project.project_id},
  )
  assert city_model_response.status_code == 200
  city_model_payload = city_model_response.json()
  assert city_model_payload["status"] == "generated"
  assert city_model_payload["city_model"]["project_id"] == project.project_id
  assert len(city_model_payload["city_model"]["plots"]) >= 1
  assert len(city_model_payload["city_model"]["buildings"]) >= 1

  metrics_response = orchestrator_client.post(
    "/simulation/urban-metrics",
    json={
      "project_id": project.project_id,
      "city_model": city_model_payload["city_model"],
    },
  )
  assert metrics_response.status_code == 200
  metrics_payload = metrics_response.json()
  assert metrics_payload["density"] > 0
  assert metrics_payload["floor_area_ratio"] > 0
  assert 0 <= metrics_payload["open_space_ratio"] <= 1

  energy_response = orchestrator_client.post(
    "/simulation/energy-district",
    json={
      "project_id": project.project_id,
      "buildings": city_model_payload["city_model"]["buildings"],
    },
  )
  assert energy_response.status_code == 200
  energy_payload = energy_response.json()
  assert energy_payload["energy_demand"] > 0
  assert energy_payload["peak_load"] > 0

  assert topos_client.get("/topos/terrain").json()["terrain"][0]["id"] == "TOPO_FLOW"
  assert flora_client.get("/flora/plants").json()["plants"][0]["id"] == "PLANT_FLOW"
