from __future__ import annotations

from tools.check_performance_budgets import build_budget_report, evaluate_budget_value


def test_evaluate_budget_value_levels() -> None:
    assert evaluate_budget_value(actual=7.0, limit=10.0) == "ok"
    assert evaluate_budget_value(actual=9.0, limit=10.0) == "warn"
    assert evaluate_budget_value(actual=12.0, limit=10.0) == "fail"


def test_build_budget_report_has_predictable_shape() -> None:
    perf_report = {
        "results": [
            {"name": "project_crud", "avg_wall_ms": 10.0},
            {"name": "ifc_parse_small", "avg_wall_ms": 2.0},
            {"name": "ifc_parse_medium", "avg_wall_ms": 3.0},
        ]
    }
    asset_report = {
        "quality_gate": {
            "naming_status": "ok",
            "naming_violation_count": 0,
            "budget_checks": [
                {"category": "arquitetura", "size_mb": 10.0, "budget_mb": 20.0, "ratio": 0.5, "status": "ok"}
            ],
        }
    }
    benchmark_report = {
        "benchmarks": [
            {"name": "project_crud", "avg_wall_ms": 11.0, "p95_wall_ms": 12.0, "peak_kib": 100.0},
            {"name": "ifc_parse_small", "avg_wall_ms": 2.5, "p95_wall_ms": 3.0, "peak_kib": 50.0},
            {"name": "ifc_parse_medium", "avg_wall_ms": 4.0, "p95_wall_ms": 5.0, "peak_kib": 80.0},
            {"name": "viewer_init", "avg_wall_ms": 3.0, "p95_wall_ms": 4.0, "peak_kib": 30.0},
            {"name": "scene_render_baseline", "avg_wall_ms": 6.0, "p95_wall_ms": 7.0, "peak_kib": 40.0},
        ]
    }

    report = build_budget_report(
        perf_report=perf_report,
        asset_report=asset_report,
        benchmark_report=benchmark_report,
    )

    assert report["overall_status"] in {"ok", "warn", "fail"}
    assert "status_counts" in report
    assert "checks" in report and isinstance(report["checks"], list)
    assert report["viewer_metrics"]["viewer_init"]["avg_wall_ms"] == 3.0
