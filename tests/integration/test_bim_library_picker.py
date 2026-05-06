import importlib.util
import os
import uuid
from pathlib import Path

from fastapi.testclient import TestClient


def _load_vesta_app(tmpdir: Path):
  project_root = Path(__file__).resolve().parents[2]
  os.environ["AURION_DATA_DIR"] = str(tmpdir)

  module_name = f"engine_vesta_app_{uuid.uuid4().hex}"
  spec = importlib.util.spec_from_file_location(module_name, str(project_root / "apps" / "vesta" / "engine_vesta_app.py"))
  if spec is None or spec.loader is None:
    raise RuntimeError("Unable to load Vesta app")
  module = importlib.util.module_from_spec(spec)
  spec.loader.exec_module(module)
  return module.app


def test_bim_library_catalog_and_placements(monkeypatch, tmp_path):
  monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
  app = _load_vesta_app(tmp_path)
  client = TestClient(app)

  catalog_response = client.get("/vesta/library/catalog")
  assert catalog_response.status_code == 200
  catalog_payload = catalog_response.json()
  assert catalog_payload["ok"] is True
  assert catalog_payload["count"] >= 9

  categories = {item["category"] for item in catalog_payload["items"]}
  assert {"doors", "windows", "stairs", "beams", "columns", "pumps", "lights", "outlets", "pools"} <= categories

  selected_item = next(item for item in catalog_payload["items"] if item["category"] == "doors")
  placement_response = client.post(
    "/vesta/library/placements",
    json={
      "id": "LIB_DOOR_1",
      "asset_id": selected_item["asset_id"],
      "discipline": selected_item["discipline"],
      "category": selected_item["category"],
      "profile": "proxy",
      "project_id": "LIBRARY_FLOW",
      "display_name": selected_item["display_name"],
      "x": 1.0,
      "y": 2.0,
      "z": 0.0,
      "rotation_deg": 0.0,
      "scale": 1.0,
    },
  )
  assert placement_response.status_code == 200
  placement_payload = placement_response.json()["item"]
  assert placement_payload["asset_url"].startswith("/vesta/library/assets/")

  asset_response = client.get(placement_payload["asset_url"])
  assert asset_response.status_code == 200
  assert asset_response.content

  placements_response = client.get("/vesta/library/placements?project_id=LIBRARY_FLOW")
  assert placements_response.status_code == 200
  placements_payload = placements_response.json()
  assert placements_payload["count"] == 1
  assert placements_payload["items"][0]["id"] == "LIB_DOOR_1"

  delete_response = client.delete("/vesta/library/placements/LIB_DOOR_1")
  assert delete_response.status_code == 200
  assert delete_response.json()["deleted"] == "LIB_DOOR_1"
