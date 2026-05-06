from __future__ import annotations

import importlib.util
import uuid
from pathlib import Path

from fastapi.testclient import TestClient


def _load_apolo_app():
  project_root = Path(__file__).resolve().parents[2]
  module_name = f"engine_apolo_app_{uuid.uuid4().hex}"
  spec = importlib.util.spec_from_file_location(module_name, str(project_root / "apps" / "apolo" / "engine_apolo_app.py"))
  if spec is None or spec.loader is None:
    raise RuntimeError("Unable to load Apolo app")
  module = importlib.util.module_from_spec(spec)
  spec.loader.exec_module(module)
  return module.app


def test_apolo_solar_flow_and_frontend_contract():
  app = _load_apolo_app()
  client = TestClient(app)

  system_response = client.post(
    "/solar-systems",
    json={
      "id": "SOLAR_001",
      "name": "Solar Roof",
      "panels": [],
      "inverters": [],
      "total_capacity_kw": 0.0,
      "roof_area_m2": 140.0,
      "estimated_generation_kwh_year": 0.0,
      "created_at": "2026-03-16T12:00:00Z",
    },
  )
  assert system_response.status_code == 200

  panel_response = client.post(
    "/solar-systems/SOLAR_001/panels",
    json={
      "id": "PANEL_001",
      "type": "monocrystalline",
      "power_watts": 550.0,
      "efficiency": 0.22,
      "dimensions": {"width": 1.13, "height": 2.28, "thickness": 0.04},
      "tilt_angle": 18.0,
      "azimuth_angle": 180.0,
      "position": {"x": 0.0, "y": 0.0, "z": 0.12},
      "string_id": "STR_A",
    },
  )
  assert panel_response.status_code == 200

  inverter_response = client.post(
    "/solar-systems/SOLAR_001/inverters",
    json={
      "id": "INV_001",
      "type": "string",
      "power_rating_kw": 8.0,
      "efficiency": 0.97,
      "mppt_channels": 2,
      "group_id": "INV_GROUP_A",
      "input_string_ids": ["STR_A"],
    },
  )
  assert inverter_response.status_code == 200

  topology_response = client.get("/solar-systems/SOLAR_001/topology")
  assert topology_response.status_code == 200
  topology_payload = topology_response.json()
  assert topology_payload["cost_link"]["scope"] == "saturno"
  assert topology_payload["inverter_groups"][0]["group_id"] == "INV_GROUP_A"

  efficiency_response = client.post(
    "/solar-systems/SOLAR_001/calculate-efficiency",
    json={"solar_irradiance_factor": 1.05},
  )
  assert efficiency_response.status_code == 200
  assert efficiency_response.json()["overall_efficiency"] > 0
  assert efficiency_response.json()["string_count"] >= 1

  generation_response = client.post(
    "/solar-systems/SOLAR_001/simulate-generation",
    json={
      "annual_sunlight_hours": 1600,
      "system_efficiency": 0.85,
      "annual_degradation": 0.005,
    },
  )
  assert generation_response.status_code == 200
  assert generation_response.json()["annual_generation_kwh"] > 0

  project_root = Path(__file__).resolve().parents[2]
  api_text = (project_root / "frontend" / "src" / "api" / "apolo.ts").read_text(encoding="utf-8")
  module_text = (project_root / "frontend" / "src" / "modules" / "ApoloModule.tsx").read_text(encoding="utf-8")
  router_text = (project_root / "frontend" / "src" / "app" / "ModuleRouter.tsx").read_text(encoding="utf-8")
  sidebar_text = (project_root / "frontend" / "src" / "components" / "layout" / "Sidebar.tsx").read_text(encoding="utf-8")
  hub_config = (project_root / "frontend" / "src" / "modules" / "productHubConfig.ts").read_text(encoding="utf-8")

  assert "/solar-systems" in api_text
  assert "/topology" in api_text
  assert "getTopology" in api_text
  assert "/apolo/solar-systems" not in api_text
  assert "buildApoloViewerScene" in module_text
  assert "calculate-efficiency" in module_text
  assert "simulate-generation" in module_text
  assert "reference_module" in module_text
  assert "string_id" in module_text
  assert "case 'apolo'" in router_text
  assert "case 'apollo'" in router_text
  assert "id: 'apolo'" in sidebar_text
  assert "targetModule: 'apolo'" in hub_config
