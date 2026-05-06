from __future__ import annotations

import json
from pathlib import Path


def test_bim_library_catalog_uses_real_assets() -> None:
  project_root = Path(__file__).resolve().parents[2]
  root_catalog_path = project_root / "aurion_data" / "bim_library" / "catalog.json"
  catalog_path = project_root / "aurion_data" / "bim_library" / "core_bim_infra_predial" / "catalog.json"

  assert root_catalog_path.exists()
  assert catalog_path.exists()

  root_catalog = json.loads(root_catalog_path.read_text(encoding="utf-8"))
  catalog = json.loads(catalog_path.read_text(encoding="utf-8"))

  assert root_catalog["catalogs"][0]["path"] == "aurion_data/bim_library/core_bim_infra_predial/catalog.json"
  assert catalog["safe_mode"] is True
  assert len(catalog["items"]) >= 11

  categories = {item["category"] for item in catalog["items"]}
  assert {"doors", "windows", "stairs", "furniture", "sanitary"} <= categories
  assert {"lights", "outlets"} <= categories
  assert {"beams", "columns"} <= categories

  by_asset = {item["asset_id"]: item for item in catalog["items"]}
  assert "chair_office_basic" in by_asset
  assert "toilet_floor_basic" in by_asset

  for item in catalog["items"]:
    assert item["placeholder"] is False
    profile_stats = item.get("profile_stats") or {}
    profiles = item.get("profiles") or {}
    assert {"proxy", "full", "hero"} <= set(profiles.keys())
    assert {"proxy", "full", "hero"} <= set(profile_stats.keys())

    proxy_path = project_root / Path(profiles["proxy"])
    full_path = project_root / Path(profiles["full"])
    hero_path = project_root / Path(profiles["hero"])

    assert proxy_path.exists()
    assert full_path.exists()
    assert hero_path.exists()

    proxy_bytes = proxy_path.stat().st_size
    full_bytes = full_path.stat().st_size
    hero_bytes = hero_path.stat().st_size

    assert proxy_bytes > 0
    assert full_bytes > proxy_bytes
    assert hero_bytes > full_bytes

    assert profile_stats["proxy"]["sha256"] != profile_stats["full"]["sha256"]
    assert profile_stats["full"]["sha256"] != profile_stats["hero"]["sha256"]
