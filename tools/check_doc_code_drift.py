#!/usr/bin/env python3
"""
Check drift between code-derived endpoints and documentation endpoints.

Code source: docs/codex/GERADO/fastapi_endpoints.json
Documentation source: docs/codex/*.md + docs/codex/*.csv (excluding GERADO by default)
"""

from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path

METHOD_PATH_PATTERN = re.compile(
    r"\b(GET|POST|PUT|PATCH|DELETE|OPTIONS|HEAD)\s+(/[A-Za-z0-9_{}:/\-.]+)"
)


def normalize_path(path: str) -> str:
    cleaned = path.strip()
    if not cleaned:
        return ""
    if not cleaned.startswith("/"):
        cleaned = "/" + cleaned
    while "//" in cleaned:
        cleaned = cleaned.replace("//", "/")
    return cleaned


def load_code_endpoints(json_path: Path) -> set[tuple[str, str]]:
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    result: set[tuple[str, str]] = set()
    for item in payload.get("endpoints", []):
        method = str(item.get("method", "")).upper().strip()
        path = normalize_path(str(item.get("path", "")))
        if method and path:
            result.add((method, path))
    return result


def discover_doc_files(docs_dir: Path, include_generated: bool) -> list[Path]:
    files = []
    for path in docs_dir.rglob("*"):
        if not path.is_file():
            continue
        if path.suffix.lower() not in {".md", ".csv"}:
            continue
        if not include_generated and "docs/codex/GERADO/" in path.as_posix():
            continue
        files.append(path)
    return sorted(files)


def extract_doc_endpoints(doc_files: list[Path], repo_root: Path) -> dict[tuple[str, str], set[str]]:
    seen: dict[tuple[str, str], set[str]] = {}
    for doc_file in doc_files:
        text = doc_file.read_text(encoding="utf-8", errors="replace")
        rel = doc_file.relative_to(repo_root).as_posix()
        for match in METHOD_PATH_PATTERN.finditer(text):
            method = match.group(1).upper().strip()
            path = normalize_path(match.group(2))
            if not method or not path:
                continue
            key = (method, path)
            if key not in seen:
                seen[key] = set()
            seen[key].add(rel)
    return seen


def format_samples(items: set[tuple[str, str]], limit: int = 20) -> list[str]:
    return [f"{method} {path}" for method, path in sorted(items)[:limit]]


def main() -> int:
    parser = argparse.ArgumentParser(description="Check drift between code endpoints and Codex docs.")
    parser.add_argument(
        "--generated-json",
        default="docs/codex/GERADO/fastapi_endpoints.json",
        help="Code-derived endpoint JSON path",
    )
    parser.add_argument(
        "--docs-dir",
        default="docs/codex",
        help="Documentation directory to scan",
    )
    parser.add_argument(
        "--report-json",
        default="docs/codex/GERADO/doc_code_drift_report.json",
        help="Where to write machine-readable drift report",
    )
    parser.add_argument(
        "--include-generated",
        action="store_true",
        help="Include docs/codex/GERADO in comparison scope",
    )
    parser.add_argument(
        "--fail-on-drift",
        action="store_true",
        help="Exit with code 1 if differences are found",
    )
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parents[1]
    generated_json = (repo_root / args.generated_json).resolve()
    docs_dir = (repo_root / args.docs_dir).resolve()
    report_json = (repo_root / args.report_json).resolve()

    if not generated_json.exists():
        raise SystemExit(
            f"Generated endpoint file not found: {generated_json}. "
            f"Run `python tools/extract_fastapi_endpoints.py` first."
        )
    if not docs_dir.exists():
        raise SystemExit(f"Docs directory not found: {docs_dir}")

    code_endpoints = load_code_endpoints(generated_json)
    doc_files = discover_doc_files(docs_dir, args.include_generated)
    doc_endpoint_sources = extract_doc_endpoints(doc_files, repo_root)
    doc_endpoints = set(doc_endpoint_sources.keys())

    only_in_code = code_endpoints - doc_endpoints
    only_in_docs = doc_endpoints - code_endpoints
    intersection = code_endpoints & doc_endpoints

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "generated_json": generated_json.relative_to(repo_root).as_posix(),
        "docs_dir": docs_dir.relative_to(repo_root).as_posix(),
        "include_generated_docs": bool(args.include_generated),
        "counts": {
            "code_endpoints": len(code_endpoints),
            "documented_endpoints": len(doc_endpoints),
            "intersection": len(intersection),
            "only_in_code": len(only_in_code),
            "only_in_docs": len(only_in_docs),
        },
        "samples": {
            "only_in_code": format_samples(only_in_code),
            "only_in_docs": format_samples(only_in_docs),
        },
    }

    report_json.parent.mkdir(parents=True, exist_ok=True)
    report_json.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"[drift] code_endpoints={len(code_endpoints)}")
    print(f"[drift] documented_endpoints={len(doc_endpoints)}")
    print(f"[drift] intersection={len(intersection)}")
    print(f"[drift] only_in_code={len(only_in_code)}")
    print(f"[drift] only_in_docs={len(only_in_docs)}")
    print(f"[drift] report={report_json.relative_to(repo_root).as_posix()}")

    has_drift = bool(only_in_code or only_in_docs)
    if args.fail_on_drift and has_drift:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
