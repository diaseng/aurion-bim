from __future__ import annotations

from pathlib import Path


def test_urban_frontend_uses_canonical_simulation_routes():
  project_root = Path(__file__).resolve().parents[2]

  api_text = (project_root / "frontend" / "src" / "api" / "urban.ts").read_text(encoding="utf-8")
  module_text = (project_root / "frontend" / "src" / "modules" / "UrbanModule.tsx").read_text(encoding="utf-8")
  router_text = (project_root / "frontend" / "src" / "app" / "ModuleRouter.tsx").read_text(encoding="utf-8")
  modules_index = (project_root / "frontend" / "src" / "modules" / "index.ts").read_text(encoding="utf-8")
  hub_config = (project_root / "frontend" / "src" / "modules" / "productHubConfig.ts").read_text(encoding="utf-8")

  assert "/simulation/city-model" in api_text
  assert "/simulation/urban-metrics" in api_text
  assert "/simulation/energy-district" in api_text
  assert "/urban/" not in api_text

  assert "projectsAPI.getLatest" in module_text
  assert "buildUrbanViewerScene" in module_text
  assert "city-model" in module_text
  assert "case 'urban'" in router_text
  assert "export { UrbanModule }" in modules_index
  assert "targetModule: 'urban'" not in hub_config
