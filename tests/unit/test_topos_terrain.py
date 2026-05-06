from __future__ import annotations

import importlib.util
import os
import uuid
from pathlib import Path

from fastapi.testclient import TestClient


def _load_topos_app(tmpdir: Path):
  project_root = Path(__file__).resolve().parents[2]
  os.environ["AURION_DATA_DIR"] = str(tmpdir)

  module_name = f"engine_topos_app_{uuid.uuid4().hex}"
  spec = importlib.util.spec_from_file_location(module_name, str(project_root / "apps" / "topos" / "engine_topos_app.py"))
  if spec is None or spec.loader is None:
    raise RuntimeError("Unable to load Topos app")
  module = importlib.util.module_from_spec(spec)
  spec.loader.exec_module(module)
  return module.app


def test_topos_terrain_and_excavation_safe_edit(monkeypatch, tmp_path):
  monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
  app = _load_topos_app(tmp_path)
  client = TestClient(app)

  terrain_payload = {
    "id": "TOPO_001",
    "points": [
      {"id": "P1", "position": [0, 0, 0], "elevation": 0},
      {"id": "P2", "position": [4, 0, 0.4], "elevation": 0.4},
      {"id": "P3", "position": [0, 4, 0.2], "elevation": 0.2},
      {"id": "P4", "position": [4, 4, 0.6], "elevation": 0.6},
    ],
    "triangles": [[0, 1, 3], [0, 3, 2]],
    "area_m2": 16.0,
  }

  create_response = client.post("/topos/terrain", json=terrain_payload)
  assert create_response.status_code == 200
  assert create_response.json()["mesh"]["id"] == "TOPO_001"

  updated_payload = {
    **terrain_payload,
    "area_m2": 20.0,
    "points": [
      {"id": "P1", "position": [0, 0, 0], "elevation": 0},
      {"id": "P2", "position": [5, 0, 0.5], "elevation": 0.5},
      {"id": "P3", "position": [0, 4, 0.2], "elevation": 0.2},
      {"id": "P4", "position": [5, 4, 0.7], "elevation": 0.7},
    ],
  }
  update_response = client.post("/topos/terrain", json=updated_payload)
  assert update_response.status_code == 200

  terrain_list = client.get("/topos/terrain")
  assert terrain_list.status_code == 200
  terrain_payload = terrain_list.json()
  assert len(terrain_payload["terrain"]) == 1
  assert terrain_payload["terrain"][0]["area_m2"] == 20.0
  assert terrain_payload["terrain"][0]["points"][1]["position"][0] == 5

  excavation_response = client.post(
    "/topos/excavation",
    json={
      "id": "EXC_001",
      "cut_volume": 24.0,
      "fill_volume": 8.0,
      "net_volume": -16.0,
      "sinapi_code": "SINAPI_ESC",
    },
  )
  assert excavation_response.status_code == 200

  plans_list = client.get("/topos/excavation")
  assert plans_list.status_code == 200
  plans_payload = plans_list.json()
  assert len(plans_payload["plans"]) == 1
  assert plans_payload["plans"][0]["net_volume"] == -16.0
