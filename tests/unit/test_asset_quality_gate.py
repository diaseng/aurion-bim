from __future__ import annotations

from pathlib import Path

from tools.analyze_3d_assets import build_asset_catalog, evaluate_budget_status, evaluate_quality_gate


def test_evaluate_budget_status_levels() -> None:
    assert evaluate_budget_status(size_mb=4.0, budget_mb=10.0) == "ok"
    assert evaluate_budget_status(size_mb=9.0, budget_mb=10.0) == "warn"
    assert evaluate_budget_status(size_mb=12.0, budget_mb=10.0) == "fail"


def test_quality_gate_detects_naming_and_budget(tmp_path: Path) -> None:
    root = tmp_path / "assets"
    root.mkdir(parents=True, exist_ok=True)
    # Missing naming suffix -> naming fail.
    (root / "tower.glb").write_bytes(b"\0" * (1024 * 1024))
    # Valid naming but large enough to exceed an injected low budget.
    (root / "mall_full.glb").write_bytes(b"\0" * (2 * 1024 * 1024))

    catalog = build_asset_catalog([root], category_budget_mb={"arquitetura": 1.0})
    quality = catalog["quality_gate"]
    assert quality["naming_status"] == "fail"
    assert quality["budget_status"] in {"warn", "fail"}
    assert quality["overall_status"] == "fail"
    assert len(quality["budget_checks"]) >= 1


def test_evaluate_quality_gate_on_synthetic_catalog() -> None:
    catalog = {
        "summary": {"category_size_mb": {"arquitetura": 2.0}},
        "missing_naming_paths": [],
        "naming_mismatch_paths": ["assets/sample_full.glb"],
    }
    quality = evaluate_quality_gate(catalog, category_budget_mb={"arquitetura": 10.0})
    assert quality["naming_status"] == "warn"
    assert quality["budget_status"] == "ok"
    assert quality["overall_status"] == "warn"
