from __future__ import annotations

import pytest

from tools.check_performance_budgets import extract_viewer_metrics


def test_extract_viewer_metrics_from_benchmark_report() -> None:
    report = {
        "benchmarks": [
            {"name": "project_crud", "avg_wall_ms": 8.2, "p95_wall_ms": 10.0, "peak_kib": 120.0},
            {"name": "viewer_init", "avg_wall_ms": 2.1, "p95_wall_ms": 2.8, "peak_kib": 42.0},
            {
                "name": "scene_render_baseline",
                "avg_wall_ms": 6.4,
                "p95_wall_ms": 7.0,
                "peak_kib": 88.0,
            },
        ]
    }

    metrics = extract_viewer_metrics(report)
    assert metrics["viewer_init"]["avg_wall_ms"] == 2.1
    assert metrics["scene_render_baseline"]["peak_kib"] == 88.0


def test_extract_viewer_metrics_requires_expected_cases() -> None:
    report = {"benchmarks": [{"name": "viewer_init", "avg_wall_ms": 1.0, "p95_wall_ms": 1.2, "peak_kib": 20.0}]}
    with pytest.raises(ValueError):
        extract_viewer_metrics(report)
