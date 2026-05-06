from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List

SEVERITY_RANK = {"ok": 0, "warn": 1, "fail": 2}
DEFAULT_PERF_BUDGETS_MS = {
    "project_crud": 120.0,
    "ifc_parse_small": 25.0,
    "ifc_parse_medium": 40.0,
    "city_model_contract": 20.0,
    "urban_metrics_contract": 20.0,
    "energy_district_contract": 20.0,
    "runtime_metrics_update": 20.0,
}
DEFAULT_FINAL_BENCH_BUDGETS_MS = {
    "project_crud": 120.0,
    "ifc_parse_small": 25.0,
    "ifc_parse_medium": 40.0,
    "viewer_init": 30.0,
    "scene_render_baseline": 45.0,
}


@dataclass
class BudgetCheck:
    scope: str
    name: str
    actual: float
    limit: float
    ratio: float
    status: str
    notes: str = ""


def evaluate_budget_value(actual: float, limit: float) -> str:
    safe_limit = max(0.001, float(limit))
    ratio = float(actual) / safe_limit
    if ratio <= 0.8:
        return "ok"
    if ratio <= 1.0:
        return "warn"
    return "fail"


def load_json_file(path: str | Path) -> Dict[str, Any]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"JSON payload must be an object: {path}")
    return payload


def _iter_perf_cases(payload: Dict[str, Any], key: str) -> Iterable[Dict[str, Any]]:
    rows = payload.get(key, [])
    if not isinstance(rows, list):
        return []
    return [item for item in rows if isinstance(item, dict)]


def _build_case_checks(
    payload: Dict[str, Any],
    payload_key: str,
    scope: str,
    budgets: Dict[str, float],
) -> List[BudgetCheck]:
    checks: List[BudgetCheck] = []
    for item in _iter_perf_cases(payload, payload_key):
        name = str(item.get("name", "")).strip()
        if not name or name not in budgets:
            continue
        actual = float(item.get("avg_wall_ms", 0.0))
        limit = float(budgets[name])
        status = evaluate_budget_value(actual=actual, limit=limit)
        checks.append(
            BudgetCheck(
                scope=scope,
                name=name,
                actual=round(actual, 3),
                limit=round(limit, 3),
                ratio=round(actual / max(0.001, limit), 3),
                status=status,
            )
        )
    return checks


def extract_viewer_metrics(benchmark_report: Dict[str, Any]) -> Dict[str, Dict[str, float]]:
    rows = _iter_perf_cases(benchmark_report, "benchmarks")
    lookup = {str(item.get("name", "")): item for item in rows}
    required = ("viewer_init", "scene_render_baseline")
    missing = [name for name in required if name not in lookup]
    if missing:
        raise ValueError(f"Missing viewer benchmark cases: {', '.join(missing)}")
    return {
        name: {
            "avg_wall_ms": float(lookup[name].get("avg_wall_ms", 0.0)),
            "p95_wall_ms": float(lookup[name].get("p95_wall_ms", 0.0)),
            "peak_kib": float(lookup[name].get("peak_kib", 0.0)),
        }
        for name in required
    }


def _build_asset_checks(asset_report: Dict[str, Any]) -> List[BudgetCheck]:
    quality_gate = asset_report.get("quality_gate", {})
    checks: List[BudgetCheck] = []
    if not isinstance(quality_gate, dict):
        return checks

    for item in quality_gate.get("budget_checks", []):
        if not isinstance(item, dict):
            continue
        status = str(item.get("status", "ok"))
        checks.append(
            BudgetCheck(
                scope="asset_budget",
                name=str(item.get("category", "unknown")),
                actual=float(item.get("size_mb", 0.0)),
                limit=float(item.get("budget_mb", 0.0)),
                ratio=float(item.get("ratio", 0.0)),
                status=status,
            )
        )

    naming_status = str(quality_gate.get("naming_status", "ok"))
    naming_violations = int(quality_gate.get("naming_violation_count", 0))
    checks.append(
        BudgetCheck(
            scope="asset_naming",
            name="naming_policy",
            actual=float(naming_violations),
            limit=0.0,
            ratio=float(naming_violations),
            status=naming_status,
            notes="*_proxy | *_full | *_hero",
        )
    )
    return checks


def build_budget_report(
    perf_report: Dict[str, Any],
    asset_report: Dict[str, Any],
    benchmark_report: Dict[str, Any],
) -> Dict[str, Any]:
    checks: List[BudgetCheck] = []
    checks.extend(
        _build_case_checks(
            payload=perf_report,
            payload_key="results",
            scope="perf_audit",
            budgets=DEFAULT_PERF_BUDGETS_MS,
        )
    )
    checks.extend(
        _build_case_checks(
            payload=benchmark_report,
            payload_key="benchmarks",
            scope="final_benchmark",
            budgets=DEFAULT_FINAL_BENCH_BUDGETS_MS,
        )
    )
    checks.extend(_build_asset_checks(asset_report))

    status_counts = {"ok": 0, "warn": 0, "fail": 0}
    overall_status = "ok"
    for item in checks:
        normalized = item.status if item.status in status_counts else "warn"
        status_counts[normalized] += 1
        if SEVERITY_RANK[normalized] > SEVERITY_RANK[overall_status]:
            overall_status = normalized

    viewer_metrics = extract_viewer_metrics(benchmark_report)
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "overall_status": overall_status,
        "status_counts": status_counts,
        "checks": [item.__dict__ for item in checks],
        "viewer_metrics": viewer_metrics,
        "budget_baselines": {
            "perf_audit_avg_wall_ms": DEFAULT_PERF_BUDGETS_MS,
            "final_benchmark_avg_wall_ms": DEFAULT_FINAL_BENCH_BUDGETS_MS,
        },
    }


def render_markdown(report: Dict[str, Any]) -> str:
    lines = [
        "# Performance Budget Gate",
        "",
        f"- generated_at: {report.get('generated_at')}",
        f"- overall_status: {report.get('overall_status', 'ok')}",
        f"- ok: {report.get('status_counts', {}).get('ok', 0)}",
        f"- warn: {report.get('status_counts', {}).get('warn', 0)}",
        f"- fail: {report.get('status_counts', {}).get('fail', 0)}",
        "",
        "| scope | name | actual | limit | ratio | status |",
        "| --- | --- | ---: | ---: | ---: | --- |",
    ]
    for item in report.get("checks", []):
        lines.append(
            f"| {item['scope']} | {item['name']} | {item['actual']} | {item['limit']} | {item['ratio']} | {item['status']} |"
        )
    vm = report.get("viewer_metrics", {})
    lines.extend(
        [
            "",
            "## Viewer metrics summary",
            f"- viewer_init.avg_wall_ms: {vm.get('viewer_init', {}).get('avg_wall_ms', 0)}",
            f"- scene_render_baseline.avg_wall_ms: {vm.get('scene_render_baseline', {}).get('avg_wall_ms', 0)}",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Check Aurion offline performance and asset budgets.")
    parser.add_argument(
        "--perf-json",
        default="out/performance/performance_resource_audit.json",
        help="Path to performance_resource_audit JSON.",
    )
    parser.add_argument(
        "--asset-json",
        default="out/performance/asset_catalog_analysis.json",
        help="Path to analyze_3d_assets JSON.",
    )
    parser.add_argument(
        "--benchmark-json",
        default="out/performance/final_benchmark_suite.json",
        help="Path to final benchmark suite JSON.",
    )
    parser.add_argument(
        "--output-json",
        default="out/performance/performance_budget_gate.json",
        help="Output path for budget gate JSON report.",
    )
    parser.add_argument(
        "--output-md",
        default="out/performance/performance_budget_gate.md",
        help="Output path for budget gate Markdown report.",
    )
    parser.add_argument(
        "--fail-on-warn",
        action="store_true",
        help="Return exit code 1 when warnings are present.",
    )
    args = parser.parse_args()

    perf_report = load_json_file(args.perf_json)
    asset_report = load_json_file(args.asset_json)
    benchmark_report = load_json_file(args.benchmark_json)
    gate_report = build_budget_report(
        perf_report=perf_report,
        asset_report=asset_report,
        benchmark_report=benchmark_report,
    )

    output_json = Path(args.output_json)
    output_md = Path(args.output_md)
    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_md.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(json.dumps(gate_report, ensure_ascii=False, indent=2), encoding="utf-8")
    output_md.write_text(render_markdown(gate_report), encoding="utf-8")

    print(f"[GATE] JSON report: {output_json}")
    print(f"[GATE] Markdown report: {output_md}")
    print(f"[GATE] overall_status: {gate_report['overall_status']}")

    if gate_report["overall_status"] == "fail":
        return 1
    if args.fail_on_warn and gate_report["overall_status"] == "warn":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
