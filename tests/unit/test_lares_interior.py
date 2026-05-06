from __future__ import annotations

import importlib.util
import os
import uuid
from pathlib import Path

from fastapi.testclient import TestClient


def _load_lares_app(tmpdir: Path):
  project_root = Path(__file__).resolve().parents[2]
  os.environ["AURION_DATA_DIR"] = str(tmpdir)

  module_name = f"engine_lares_app_{uuid.uuid4().hex}"
  spec = importlib.util.spec_from_file_location(module_name, str(project_root / "apps" / "lares" / "engine_lares_app.py"))
  if spec is None or spec.loader is None:
    raise RuntimeError("Unable to load Lares app")
  module = importlib.util.module_from_spec(spec)
  spec.loader.exec_module(module)
  return module.app


def test_lares_interior_flow_and_frontend_contract(monkeypatch, tmp_path):
  monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
  app = _load_lares_app(tmp_path)
  client = TestClient(app)

  furniture_response = client.post(
    "/lares/furniture",
    json={
      "id": "FURN_001",
      "type": "sofa",
      "position": [1.5, 2.0, 0.0],
      "dimensions": [2.2, 0.9, 0.85],
      "material": "fabric",
      "sinapi_code": "SINAPI_SOFA",
    },
  )
  assert furniture_response.status_code == 200

  layout_response = client.post(
    "/lares/ergonomics",
    json={
      "id": "LAY_001",
      "space_id": "LIVING_01",
      "analysis_type": "circulation",
      "results": {
        "layout_origin": [0.0, 0.0, 0.0],
        "layout_width_m": 6.0,
        "layout_depth_m": 4.0,
        "circulation_clearance_m": 1.2,
      },
      "recommendations": ["Garantir faixa livre", "Confirmar alcance"],
    },
  )
  assert layout_response.status_code == 200

  furniture_list = client.get("/lares/furniture")
  assert furniture_list.status_code == 200
  assert furniture_list.json()["furniture"][0]["type"] == "sofa"

  layouts_list = client.get("/lares/ergonomics")
  assert layouts_list.status_code == 200
  assert layouts_list.json()["analyses"][0]["space_id"] == "LIVING_01"

  layout_context = client.get("/lares/layout-context")
  assert layout_context.status_code == 200
  layout_context_payload = layout_context.json()
  assert layout_context_payload["summary"]["count"] == 1
  assert layout_context_payload["rooms"][0]["space_id"] == "LIVING_01"
  assert "materials" in layout_context_payload

  project_root = Path(__file__).resolve().parents[2]
  legacy_module_text = (project_root / "frontend" / "src" / "modules" / "LaresModule.tsx").read_text(encoding="utf-8")
  interior_module_text = (project_root / "frontend" / "src" / "modules" / "InteriorModule.tsx").read_text(encoding="utf-8")
  router_text = (project_root / "frontend" / "src" / "app" / "ModuleRouter.tsx").read_text(encoding="utf-8")
  sidebar_text = (project_root / "frontend" / "src" / "components" / "layout" / "Sidebar.tsx").read_text(encoding="utf-8")
  hub_config = (project_root / "frontend" / "src" / "modules" / "productHubConfig.ts").read_text(encoding="utf-8")
  modules_index = (project_root / "frontend" / "src" / "modules" / "index.ts").read_text(encoding="utf-8")

  assert "export const LaresModule" in legacy_module_text
  assert "/lares/furniture" in legacy_module_text
  assert "/lares/ergonomics" in legacy_module_text
  assert "layout-context" in legacy_module_text
  assert "buildLaresViewerScene" in legacy_module_text
  assert "/interior/project/${projectId}/layout-context" in interior_module_text
  assert "finish_preset" in interior_module_text
  assert "room_contexts" in interior_module_text
  assert "case 'lares'" in router_text
  assert "id: 'lares'" not in sidebar_text
  assert "targetModule: 'interior'" in hub_config
  assert "export { LaresModule }" in modules_index
