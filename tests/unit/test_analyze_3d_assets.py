from __future__ import annotations

from pathlib import Path

from tools.analyze_3d_assets import (
    build_asset_catalog,
    infer_profile,
    recommended_profile_by_size,
)


def test_infer_profile_by_suffix() -> None:
    assert infer_profile("tower_proxy") == "proxy"
    assert infer_profile("tower_full") == "full"
    assert infer_profile("tower_hero") == "hero"
    assert infer_profile("tower") == "unknown"


def test_recommended_profile_by_size() -> None:
    assert recommended_profile_by_size(100_000) == "proxy"
    assert recommended_profile_by_size(5 * 1024 * 1024) == "full"
    assert recommended_profile_by_size(20 * 1024 * 1024) == "hero"


def test_build_asset_catalog_on_temp_files(tmp_path: Path) -> None:
    asset_root = tmp_path / "assets"
    asset_root.mkdir(parents=True, exist_ok=True)
    (asset_root / "demo_proxy.glb").write_bytes(b"\0" * 100)
    (asset_root / "demo.ifc").write_text("ISO-10303-21;", encoding="utf-8")

    catalog = build_asset_catalog([asset_root])
    summary = catalog["summary"]
    assert summary["asset_count"] == 2
    assert summary["missing_naming_count"] == 1
