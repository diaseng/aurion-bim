"""
Run offline pytest gate in deterministic shards.

This avoids very long monolithic runs and helps isolate blockers quickly.
"""

from __future__ import annotations

import argparse
import pathlib
import re
import subprocess
import sys
import time
from typing import Dict, Iterable, List

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tests.pytest_segments import infer_segment_markers

FORMAL_SEGMENTS = (
    "unit",
    "integration",
    "e2e",
    "platform",
    "slow",
    "frontend-coupled",
)


def _build_letter_shards(files: Iterable[pathlib.Path]) -> Dict[str, List[str]]:
    shards: Dict[str, List[str]] = {
        "a-f": [],
        "g-l": [],
        "m-r": [],
        "s": [],
        "t-z": [],
    }

    for path in sorted(files):
        m = re.match(r"test_([a-z])", path.name)
        if not m:
            continue
        ch = m.group(1)
        if "a" <= ch <= "f":
            shards["a-f"].append(str(path))
        elif "g" <= ch <= "l":
            shards["g-l"].append(str(path))
        elif "m" <= ch <= "r":
            shards["m-r"].append(str(path))
        elif ch == "s":
            shards["s"].append(str(path))
        else:
            shards["t-z"].append(str(path))
    return shards


def collect_root_tests() -> Dict[str, List[str]]:
    tests_dir = pathlib.Path("tests")
    return {
        f"platform:{name}": files
        for name, files in _build_letter_shards(tests_dir.glob("test_*.py")).items()
        if files
    }


def collect_directory_shards(directory: str, prefix: str) -> Dict[str, List[str]]:
    dir_path = pathlib.Path(directory)
    if not dir_path.exists():
        return {}
    letter_shards = _build_letter_shards(dir_path.glob("test_*.py"))
    return {
        f"{prefix}:{name}": files
        for name, files in letter_shards.items()
        if files
    }


def collect_segment_shards(segment: str) -> Dict[str, List[str]]:
    if segment == "platform":
        return collect_root_tests()
    if segment == "unit":
        return collect_directory_shards("tests/unit", "unit")
    if segment == "integration":
        return collect_directory_shards("tests/integration", "integration")
    if segment == "e2e":
        return collect_directory_shards("tests/e2e", "e2e")
    return {}


def collect_marker_shards(marker_name: str, prefix: str) -> Dict[str, List[str]]:
    tests_dir = pathlib.Path("tests")
    files = [
        path
        for path in tests_dir.rglob("test_*.py")
        if "_experimental" not in path.parts and "__pycache__" not in path.parts and marker_name in infer_segment_markers(path)
    ]
    letter_shards = _build_letter_shards(files)
    return {
        f"{prefix}:{name}": shard_files
        for name, shard_files in letter_shards.items()
        if shard_files
    }


def run_marker_segment(name: str, marker: str, timeout_s: int, ignore_experimental: bool) -> int:
    cmd = [sys.executable, "-m", "pytest", "-q"]
    if ignore_experimental:
        cmd += ["--ignore=tests/_experimental"]
    cmd += ["-m", marker, "tests"]

    print(f"\n=== SEGMENT {name} (marker={marker}) ===")
    t0 = time.time()
    try:
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=timeout_s)
        dt = time.time() - t0
        print(proc.stdout)
        print(f"[SEGMENT] name={name} rc={proc.returncode} seconds={dt:.1f}")
        return proc.returncode
    except subprocess.TimeoutExpired as exc:
        dt = time.time() - t0
        out = exc.stdout or ""
        if isinstance(out, bytes):
            out = out.decode("utf-8", errors="ignore")
        print(out)
        print(f"[SEGMENT] name={name} rc=TIMEOUT seconds={dt:.1f}")
        return 124


def run_formal_segment(segment: str, timeout_s: int, ignore_experimental: bool) -> Dict[str, int]:
    if segment == "slow":
        exit_codes: Dict[str, int] = {}
        for name, files in collect_marker_shards("slow", "slow").items():
            exit_codes.update(run_shard_tree(name, files, timeout_s, ignore_experimental))
        return exit_codes
    if segment == "frontend-coupled":
        exit_codes: Dict[str, int] = {}
        for name, files in collect_marker_shards("frontend_coupled", "frontend-coupled").items():
            exit_codes.update(run_shard_tree(name, files, timeout_s, ignore_experimental))
        return exit_codes

    exit_codes: Dict[str, int] = {}
    for name, files in collect_segment_shards(segment).items():
        exit_codes.update(run_shard_tree(name, files, timeout_s, ignore_experimental))
    if not exit_codes:
        print(f"[SEGMENT] {segment} has no collected files")
    return exit_codes


def run_shard(name: str, files: List[str], timeout_s: int, ignore_experimental: bool) -> int:
    cmd = [sys.executable, "-m", "pytest", "-q"]
    if ignore_experimental:
        cmd += ["--ignore=tests/_experimental"]
    cmd += files

    print(f"\n=== SHARD {name} ({len(files)} files) ===")
    t0 = time.time()
    try:
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=timeout_s)
        dt = time.time() - t0
        print(proc.stdout)
        print(f"[SHARD] name={name} rc={proc.returncode} seconds={dt:.1f}")
        return proc.returncode
    except subprocess.TimeoutExpired as exc:
        dt = time.time() - t0
        out = exc.stdout or ""
        if isinstance(out, bytes):
            out = out.decode("utf-8", errors="ignore")
        print(out)
        print(f"[SHARD] name={name} rc=TIMEOUT seconds={dt:.1f}")
        return 124


def run_shard_tree(name: str, files: List[str], timeout_s: int, ignore_experimental: bool) -> Dict[str, int]:
    rc = run_shard(name, files, timeout_s, ignore_experimental)
    if rc != 124 or len(files) <= 1:
        return {name: rc}

    midpoint = len(files) // 2
    left_files = files[:midpoint]
    right_files = files[midpoint:]
    split_results: Dict[str, int] = {}

    print(f"[SHARD] splitting {name} into {name}.1 ({len(left_files)} files) and {name}.2 ({len(right_files)} files)")

    split_results.update(run_shard_tree(f"{name}.1", left_files, timeout_s, ignore_experimental))
    split_results.update(run_shard_tree(f"{name}.2", right_files, timeout_s, ignore_experimental))
    return split_results


def main() -> int:
    parser = argparse.ArgumentParser(description="Run pytest in offline shards.")
    parser.add_argument("--timeout", type=int, default=900, help="Per-shard timeout in seconds")
    parser.add_argument("--include-unit", action="store_true", help="Also run tests/unit as a separate shard")
    parser.add_argument("--include-integration", action="store_true", help="Also run tests/integration as a separate shard")
    parser.add_argument(
        "--segment",
        action="append",
        choices=FORMAL_SEGMENTS,
        help="Run a formal Sprint 74 segment (repeatable).",
    )
    parser.add_argument(
        "--all-formal",
        action="store_true",
        help="Run the formal core segments: unit, integration, e2e and platform.",
    )
    parser.add_argument(
        "--cross-cutting",
        action="store_true",
        help="When used with --segment or --all-formal, also run slow and frontend-coupled marker slices.",
    )
    parser.add_argument("--list-segments", action="store_true", help="List available formal segments and exit")
    parser.add_argument("--no-ignore-experimental", action="store_true", help="Do not ignore tests/_experimental")
    args = parser.parse_args()

    if args.list_segments:
        for name in FORMAL_SEGMENTS:
            print(name)
        return 0

    ignore_experimental = not args.no_ignore_experimental
    exit_codes: Dict[str, int] = {}

    requested_segments: List[str] = []
    if args.all_formal:
        requested_segments.extend(["unit", "integration", "e2e", "platform"])
    if args.segment:
        requested_segments.extend(args.segment)
    if requested_segments and args.cross_cutting:
        requested_segments.extend(["slow", "frontend-coupled"])

    deduped_segments: List[str] = []
    for segment in requested_segments:
        if segment not in deduped_segments:
            deduped_segments.append(segment)

    if deduped_segments:
        for segment in deduped_segments:
            exit_codes.update(run_formal_segment(segment, args.timeout, ignore_experimental))
    else:
        shards = collect_root_tests()
        for name, files in shards.items():
            exit_codes.update(run_shard_tree(name, files, args.timeout, ignore_experimental))

        if args.include_unit:
            for name, files in collect_directory_shards("tests/unit", "unit").items():
                exit_codes.update(run_shard_tree(name, files, args.timeout, ignore_experimental))
        if args.include_integration:
            for name, files in collect_directory_shards("tests/integration", "integration").items():
                exit_codes.update(run_shard_tree(name, files, args.timeout, ignore_experimental))

    failing = {k: v for k, v in exit_codes.items() if v != 0}
    print("\n=== SHARD SUMMARY ===")
    for name, code in exit_codes.items():
        print(f"{name}: rc={code}")

    if failing:
        print(f"Failing shards: {', '.join(sorted(failing.keys()))}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
