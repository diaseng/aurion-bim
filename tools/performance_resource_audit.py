from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
import time
import tracemalloc
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any, Callable, Dict, Iterable, List

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
LIBS_DIR = ROOT_DIR / "libs"
if str(LIBS_DIR) not in sys.path:
    sys.path.insert(0, str(LIBS_DIR))

from apps.core.project_model import ProjectManager
from apps.core.runtime_metrics import get_runtime_metrics, increment_error, increment_request
from apps.mercurio.engine_mercurio_app import parse_ifc_lightweight
from apps.urban.city_model import generate_city_model
from apps.urban.energy_district import simulate_energy_district
from apps.urban.urban_metrics import compute_urban_metrics


@dataclass
class CaseResult:
    name: str
    iterations: int
    avg_wall_ms: float
    p95_wall_ms: float
    avg_cpu_ms: float
    peak_kib: float
    status: str
    notes: str = ""


def _percentile(values: Iterable[float], pct: float) -> float:
    data = sorted(float(v) for v in values)
    if not data:
        return 0.0
    if len(data) == 1:
        return data[0]
    rank = (len(data) - 1) * max(0.0, min(1.0, pct))
    low = int(rank)
    high = min(low + 1, len(data) - 1)
    weight = rank - low
    return data[low] * (1.0 - weight) + data[high] * weight


def _bench_case(name: str, fn: Callable[[], None], iterations: int) -> CaseResult:
    wall_times: List[float] = []
    cpu_times: List[float] = []
    peak_kib_values: List[float] = []

    status = "ok"
    notes = ""
    for _ in range(iterations):
        tracemalloc.start()
        cpu_start = time.process_time()
        wall_start = time.perf_counter()
        try:
            fn()
        except Exception as exc:  # pragma: no cover - surfaced in report
            status = "error"
            notes = str(exc)
            break
        wall_elapsed = (time.perf_counter() - wall_start) * 1000.0
        cpu_elapsed = (time.process_time() - cpu_start) * 1000.0
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        wall_times.append(wall_elapsed)
        cpu_times.append(cpu_elapsed)
        peak_kib_values.append(peak / 1024.0)

    if not wall_times:
        return CaseResult(
            name=name,
            iterations=iterations,
            avg_wall_ms=0.0,
            p95_wall_ms=0.0,
            avg_cpu_ms=0.0,
            peak_kib=0.0,
            status=status,
            notes=notes or "case did not execute",
        )

    return CaseResult(
        name=name,
        iterations=iterations,
        avg_wall_ms=round(statistics.mean(wall_times), 3),
        p95_wall_ms=round(_percentile(wall_times, 0.95), 3),
        avg_cpu_ms=round(statistics.mean(cpu_times), 3),
        peak_kib=round(max(peak_kib_values), 3),
        status=status,
        notes=notes,
    )


def _build_ifc_sample(entity_count: int) -> str:
    header = [
        "ISO-10303-21;",
        "HEADER;",
        "FILE_DESCRIPTION(('IFC test'),2);",
        "FILE_NAME('perf.ifc','2026-03-11T00:00:00',('aurion'),('aurion'),'AURION','AURION');",
        "FILE_SCHEMA(('IFC2X3'));",
        "ENDSEC;",
        "DATA;",
    ]
    body: List[str] = []
    cursor = 1
    for i in range(entity_count):
        body.append(f"#{cursor}= IFCWALL('W{i}',#0,#0,$,'W{i}');")
        cursor += 1
        body.append(f"#{cursor}= IFCSLAB('S{i}',#0,#0,$,'S{i}');")
        cursor += 1
        body.append(f"#{cursor}= IFCDOOR('D{i}',#0,#0,$,'D{i}');")
        cursor += 1
        body.append(f"#{cursor}= IFCWINDOW('WIN{i}',#0,#0,$,'WIN{i}');")
        cursor += 1
    footer = ["ENDSEC;", "END-ISO-10303-21;"]
    return "\n".join(header + body + footer)


def _case_project_crud() -> None:
    with TemporaryDirectory(prefix="aurion_perf_") as tmp_dir:
        previous = os.environ.get("AURION_DATA_DIR")
        os.environ["AURION_DATA_DIR"] = tmp_dir
        try:
            manager = ProjectManager()
            project_id = f"perf_{uuid.uuid4().hex[:8]}"
            manager.create_project(project_id=project_id, name="Performance Project")
            _ = manager.get_project(project_id)
            _ = manager.list_projects()
            _ = manager.delete_project(project_id)
        finally:
            if previous is None:
                os.environ.pop("AURION_DATA_DIR", None)
            else:
                os.environ["AURION_DATA_DIR"] = previous


def _case_ifc_parse_small() -> None:
    parse_ifc_lightweight(_build_ifc_sample(entity_count=25))


def _case_ifc_parse_medium() -> None:
    parse_ifc_lightweight(_build_ifc_sample(entity_count=200))


def _case_city_model_contract() -> None:
    payload = {"project_id": "perf_project", "geometry": {}, "metadata": {"site_area": 1500}}
    _ = generate_city_model(payload)


def _case_urban_metrics_contract() -> None:
    _ = compute_urban_metrics({"project_id": "perf_project", "city_model": {"blocks": 8}})


def _case_energy_district_contract() -> None:
    buildings = [{"id": f"b{i}", "area": 120 + i, "occupancy": 4 + (i % 3)} for i in range(50)]
    _ = simulate_energy_district({"project_id": "perf_project", "buildings": buildings})


def _case_runtime_metrics_update() -> None:
    increment_request()
    increment_error()
    _ = get_runtime_metrics()


def run_audit(iterations: int = 5) -> Dict[str, Any]:
    cases: List[tuple[str, Callable[[], None]]] = [
        ("project_crud", _case_project_crud),
        ("ifc_parse_small", _case_ifc_parse_small),
        ("ifc_parse_medium", _case_ifc_parse_medium),
        ("city_model_contract", _case_city_model_contract),
        ("urban_metrics_contract", _case_urban_metrics_contract),
        ("energy_district_contract", _case_energy_district_contract),
        ("runtime_metrics_update", _case_runtime_metrics_update),
    ]

    results = [_bench_case(name, fn, iterations=iterations) for name, fn in cases]
    top_wall = sorted(results, key=lambda item: item.avg_wall_ms, reverse=True)[:3]
    top_memory = sorted(results, key=lambda item: item.peak_kib, reverse=True)[:3]

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "iterations": iterations,
        "results": [asdict(item) for item in results],
        "top_wall_time_cases": [item.name for item in top_wall],
        "top_memory_cases": [item.name for item in top_memory],
    }


def _render_markdown(report: Dict[str, Any]) -> str:
    lines = [
        "# Performance Resource Audit",
        "",
        f"- generated_at: {report.get('generated_at')}",
        f"- iterations: {report.get('iterations')}",
        "",
        "| case | avg_wall_ms | p95_wall_ms | avg_cpu_ms | peak_kib | status |",
        "| --- | ---: | ---: | ---: | ---: | --- |",
    ]
    for item in report.get("results", []):
        lines.append(
            f"| {item['name']} | {item['avg_wall_ms']} | {item['p95_wall_ms']} | {item['avg_cpu_ms']} | {item['peak_kib']} | {item['status']} |"
        )
    lines.extend(
        [
            "",
            f"- top_wall_time_cases: {', '.join(report.get('top_wall_time_cases', []))}",
            f"- top_memory_cases: {', '.join(report.get('top_memory_cases', []))}",
            "",
            "Report generated offline in SAFE MODE (no network, no external services).",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Aurion offline CPU/memory performance audit.")
    parser.add_argument("--iterations", type=int, default=5, help="Number of iterations per case.")
    parser.add_argument(
        "--output-json",
        default="out/performance/performance_resource_audit.json",
        help="Path for JSON report output.",
    )
    parser.add_argument(
        "--output-md",
        default="out/performance/performance_resource_audit.md",
        help="Path for Markdown report output.",
    )
    args = parser.parse_args()

    report = run_audit(iterations=max(1, int(args.iterations)))
    output_json = Path(args.output_json)
    output_md = Path(args.output_md)
    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_md.parent.mkdir(parents=True, exist_ok=True)

    output_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    output_md.write_text(_render_markdown(report), encoding="utf-8")

    print(f"[PERF] JSON report: {output_json}")
    print(f"[PERF] Markdown report: {output_md}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
