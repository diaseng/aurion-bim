from __future__ import annotations

import argparse
import json
import math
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
from apps.mercurio.engine_mercurio_app import parse_ifc_lightweight


@dataclass
class BenchmarkResult:
    name: str
    iterations: int
    avg_wall_ms: float
    p95_wall_ms: float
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


def _bench_case(name: str, fn: Callable[[], None], iterations: int) -> BenchmarkResult:
    wall_times: List[float] = []
    peaks: List[float] = []
    status = "ok"
    notes = ""

    for _ in range(iterations):
        tracemalloc.start()
        start = time.perf_counter()
        try:
            fn()
        except Exception as exc:  # pragma: no cover
            status = "error"
            notes = str(exc)
            break
        wall_ms = (time.perf_counter() - start) * 1000.0
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        wall_times.append(wall_ms)
        peaks.append(peak / 1024.0)

    if not wall_times:
        return BenchmarkResult(
            name=name,
            iterations=iterations,
            avg_wall_ms=0.0,
            p95_wall_ms=0.0,
            peak_kib=0.0,
            status=status,
            notes=notes or "case did not execute",
        )

    return BenchmarkResult(
        name=name,
        iterations=iterations,
        avg_wall_ms=round(statistics.mean(wall_times), 3),
        p95_wall_ms=round(_percentile(wall_times, 0.95), 3),
        peak_kib=round(max(peaks), 3),
        status=status,
        notes=notes,
    )


def _build_ifc_sample(entity_count: int) -> str:
    header = [
        "ISO-10303-21;",
        "HEADER;",
        "FILE_DESCRIPTION(('IFC test'),2);",
        "FILE_NAME('benchmark.ifc','2026-03-11T00:00:00',('aurion'),('aurion'),'AURION','AURION');",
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
    with TemporaryDirectory(prefix="aurion_bench_") as tmp_dir:
        previous = os.environ.get("AURION_DATA_DIR")
        os.environ["AURION_DATA_DIR"] = tmp_dir
        try:
            manager = ProjectManager()
            project_id = f"bench_{uuid.uuid4().hex[:8]}"
            manager.create_project(project_id=project_id, name="Benchmark Project")
            _ = manager.get_project(project_id)
            _ = manager.list_projects()
            manager.delete_project(project_id)
        finally:
            if previous is None:
                os.environ.pop("AURION_DATA_DIR", None)
            else:
                os.environ["AURION_DATA_DIR"] = previous


def _case_ifc_parse_small() -> None:
    parse_ifc_lightweight(_build_ifc_sample(entity_count=25))


def _case_ifc_parse_medium() -> None:
    parse_ifc_lightweight(_build_ifc_sample(entity_count=200))


def _case_viewer_init() -> None:
    # Lightweight deterministic approximation of viewer initialization cost.
    width = 1280
    height = 720
    aspect = width / float(height)
    fov = 75.0
    near = 0.1
    far = 1000.0
    quality_profiles = {
        "high": {"pixel_ratio": 1.5, "shadow_map": 1536},
        "balanced": {"pixel_ratio": 1.25, "shadow_map": 1024},
        "low": {"pixel_ratio": 1.0, "shadow_map": 0},
    }
    selected = quality_profiles["balanced"]
    # Simulate setup of scene helper grids and camera vectors.
    vectors = []
    for i in range(200):
        angle = (i / 200.0) * math.pi * 2.0
        vectors.append((math.cos(angle) * 10.0, 5.0 + math.sin(angle), math.sin(angle) * 10.0))
    _ = {
        "camera": (fov, aspect, near, far),
        "profile": selected,
        "vectors": len(vectors),
    }


def _case_scene_render_baseline() -> None:
    # Deterministic CPU-side approximation for scene traversal/render preparation.
    accumulator = 0.0
    for idx in range(1500):
        x = (idx % 50) - 25
        y = ((idx // 50) % 30) - 15
        z = (idx % 17) - 8
        scale = 1.0 + ((idx % 5) * 0.05)
        accumulator += math.sqrt((x * x + y * y + z * z) * scale)
    if accumulator <= 0.0:
        raise RuntimeError("scene baseline accumulator invalid")


def run_final_benchmarks(iterations: int = 5) -> Dict[str, Any]:
    cases: List[tuple[str, Callable[[], None]]] = [
        ("project_crud", _case_project_crud),
        ("ifc_parse_small", _case_ifc_parse_small),
        ("ifc_parse_medium", _case_ifc_parse_medium),
        ("viewer_init", _case_viewer_init),
        ("scene_render_baseline", _case_scene_render_baseline),
    ]
    results = [_bench_case(name, fn, iterations=max(1, int(iterations))) for name, fn in cases]
    slowest = sorted(results, key=lambda item: item.avg_wall_ms, reverse=True)
    highest_peak = sorted(results, key=lambda item: item.peak_kib, reverse=True)
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "iterations": max(1, int(iterations)),
        "benchmarks": [asdict(item) for item in results],
        "slowest_cases": [item.name for item in slowest[:3]],
        "highest_memory_cases": [item.name for item in highest_peak[:3]],
    }


def render_markdown(report: Dict[str, Any]) -> str:
    lines = [
        "# Final Performance Benchmark Suite",
        "",
        f"- generated_at: {report.get('generated_at')}",
        f"- iterations: {report.get('iterations')}",
        "",
        "| case | avg_wall_ms | p95_wall_ms | peak_kib | status |",
        "| --- | ---: | ---: | ---: | --- |",
    ]
    for item in report.get("benchmarks", []):
        lines.append(
            f"| {item['name']} | {item['avg_wall_ms']} | {item['p95_wall_ms']} | {item['peak_kib']} | {item['status']} |"
        )
    lines.extend(
        [
            "",
            f"- slowest_cases: {', '.join(report.get('slowest_cases', []))}",
            f"- highest_memory_cases: {', '.join(report.get('highest_memory_cases', []))}",
            "",
            "Offline benchmark executed in SAFE MODE without external dependencies.",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Aurion final offline benchmark suite.")
    parser.add_argument("--iterations", type=int, default=5, help="Number of iterations per benchmark case.")
    parser.add_argument(
        "--output-json",
        default="out/performance/final_benchmark_suite.json",
        help="Path to JSON output.",
    )
    parser.add_argument(
        "--output-md",
        default="out/performance/final_benchmark_suite.md",
        help="Path to Markdown output.",
    )
    args = parser.parse_args()

    report = run_final_benchmarks(iterations=max(1, int(args.iterations)))
    output_json = Path(args.output_json)
    output_md = Path(args.output_md)
    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_md.parent.mkdir(parents=True, exist_ok=True)

    output_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    output_md.write_text(render_markdown(report), encoding="utf-8")

    print(f"[BENCH] JSON report: {output_json}")
    print(f"[BENCH] Markdown report: {output_md}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
