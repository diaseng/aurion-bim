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


def test_lares_apolo_stadium_product_flow(monkeypatch, tmp_path):
  monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))

  lares_app = _load_app(tmp_path, "apps/lares/engine_lares_app.py", "engine_lares_app")
  apolo_app = _load_app(tmp_path, "apps/apolo/engine_apolo_app.py", "engine_apolo_app")
  stadium_app = _load_app(tmp_path, "apps/stadium/engine_stadium_app.py", "engine_stadium_app")

  lares_client = TestClient(lares_app)
  apolo_client = TestClient(apolo_app)
  stadium_client = TestClient(stadium_app)

  assert lares_client.post(
    "/lares/furniture",
    json={
      "id": "FURN_FLOW",
      "type": "table",
      "position": [1.0, 1.0, 0.0],
      "dimensions": [1.8, 0.9, 0.75],
      "material": "wood",
      "sinapi_code": "SINAPI_TABLE",
    },
  ).status_code == 200

  assert lares_client.post(
    "/lares/ergonomics",
    json={
      "id": "LAY_FLOW",
      "space_id": "DINING_01",
      "analysis_type": "visibility",
      "results": {
        "layout_origin": [0.0, 0.0, 0.0],
        "layout_width_m": 5.5,
        "layout_depth_m": 4.0,
        "circulation_clearance_m": 1.1,
      },
      "recommendations": ["Validar mesa central"],
    },
  ).status_code == 200

  assert apolo_client.post(
    "/solar-systems",
    json={
      "id": "SOLAR_FLOW",
      "name": "Solar Flow",
      "panels": [],
      "inverters": [],
      "total_capacity_kw": 0.0,
      "roof_area_m2": 120.0,
      "estimated_generation_kwh_year": 0.0,
      "created_at": "2026-03-16T12:30:00Z",
    },
  ).status_code == 200

  assert apolo_client.post(
    "/solar-systems/SOLAR_FLOW/panels",
    json={
      "id": "PANEL_FLOW",
      "type": "monocrystalline",
      "power_watts": 550.0,
      "efficiency": 0.22,
      "dimensions": {"width": 1.13, "height": 2.28, "thickness": 0.04},
      "tilt_angle": 18.0,
      "azimuth_angle": 180.0,
      "position": {"x": 0.0, "y": 0.0, "z": 0.12},
    },
  ).status_code == 200

  assert apolo_client.post(
    "/solar-systems/SOLAR_FLOW/inverters",
    json={
      "id": "INV_FLOW",
      "type": "string",
      "power_rating_kw": 8.0,
      "efficiency": 0.97,
      "mppt_channels": 2,
    },
  ).status_code == 200

  efficiency_response = apolo_client.post(
    "/solar-systems/SOLAR_FLOW/calculate-efficiency",
    json={"solar_irradiance_factor": 1.03},
  )
  assert efficiency_response.status_code == 200
  assert efficiency_response.json()["overall_efficiency"] > 0

  generation_response = apolo_client.post(
    "/solar-systems/SOLAR_FLOW/simulate-generation",
    json={
      "annual_sunlight_hours": 1550,
      "system_efficiency": 0.84,
      "annual_degradation": 0.005,
    },
  )
  assert generation_response.status_code == 200
  assert generation_response.json()["annual_generation_kwh"] > 0

  assert stadium_client.post(
    "/stadium/courts",
    json={
      "id": "COURT_FLOW",
      "sport_type": "tennis",
      "dimensions": [23.77, 10.97],
      "surface_type": "hard",
      "sinapi_code": "SINAPI_TENNIS",
    },
  ).status_code == 200

  assert stadium_client.post(
    "/stadium/equipment",
    json={
      "id": "EQP_FLOW",
      "type": "net",
      "position": [0.0, 0.0, 0.0],
      "dimensions": [12.8, 0.1, 1.07],
      "sinapi_code": "SINAPI_NET",
    },
  ).status_code == 200

  assert stadium_client.post(
    "/stadium/lighting",
    json={
      "id": "LIGHT_FLOW",
      "type": "pole",
      "position": [5.0, 5.0, 0.0],
      "power_watts": 1500.0,
      "coverage_area": 160.0,
      "sinapi_code": "SINAPI_POLE",
    },
  ).status_code == 200

  assert lares_client.get("/lares/furniture").json()["furniture"][0]["id"] == "FURN_FLOW"

  solar_system_response = apolo_client.get("/solar-systems/SOLAR_FLOW")
  assert solar_system_response.status_code == 200
  assert solar_system_response.json()["id"] == "SOLAR_FLOW"

  assert stadium_client.get("/stadium/courts").json()["courts"][0]["id"] == "COURT_FLOW"
