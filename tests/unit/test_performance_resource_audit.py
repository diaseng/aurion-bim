from __future__ import annotations

from tools.performance_resource_audit import _build_ifc_sample, _percentile, run_audit


def test_percentile_linear_interpolation() -> None:
    values = [10.0, 20.0, 30.0, 40.0]
    assert _percentile(values, 0.5) == 25.0
    assert _percentile(values, 0.0) == 10.0
    assert _percentile(values, 1.0) == 40.0


def test_build_ifc_sample_has_expected_entities() -> None:
    content = _build_ifc_sample(entity_count=3)
    assert content.count("IFCWALL(") == 3
    assert content.count("IFCSLAB(") == 3
    assert content.count("IFCDOOR(") == 3
    assert content.count("IFCWINDOW(") == 3


def test_run_audit_minimal_iteration() -> None:
    report = run_audit(iterations=1)
    assert report["iterations"] == 1
    assert isinstance(report["results"], list)
    assert len(report["results"]) >= 5
    assert all("name" in item and "avg_wall_ms" in item for item in report["results"])
