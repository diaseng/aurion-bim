from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Sequence


SUPPORTED_EXTENSIONS = {".glb", ".ifc"}
PROFILE_SUFFIX = {
    "proxy": "_proxy",
    "full": "_full",
    "hero": "_hero",
}
DEFAULT_CATEGORY_BUDGET_MB = {
    "arquitetura": 80.0,
    "vegetacao": 40.0,
    "interiores": 50.0,
    "esportes": 50.0,
    "solar": 30.0,
}
SEVERITY_RANK = {"ok": 0, "warn": 1, "fail": 2}


@dataclass
class AssetRecord:
    path: str
    extension: str
    size_bytes: int
    size_mb: float
    profile: str
    recommended_profile: str
    naming_ok: bool
    category: str


def _round3(value: float) -> float:
    return round(float(value), 3)


def infer_profile(stem: str) -> str:
    normalized = stem.lower()
    if normalized.endswith(PROFILE_SUFFIX["proxy"]):
        return "proxy"
    if normalized.endswith(PROFILE_SUFFIX["hero"]):
        return "hero"
    if normalized.endswith(PROFILE_SUFFIX["full"]):
        return "full"
    return "unknown"


def recommended_profile_by_size(size_bytes: int) -> str:
    size_mb = size_bytes / (1024 * 1024)
    if size_mb <= 2.0:
        return "proxy"
    if size_mb <= 12.0:
        return "full"
    return "hero"


def infer_category(asset_path: Path) -> str:
    normalized = str(asset_path).lower()
    if "flora" in normalized:
        return "vegetacao"
    if "lares" in normalized or "interior" in normalized:
        return "interiores"
    if "stadium" in normalized or "esporte" in normalized:
        return "esportes"
    if "apolo" in normalized or "solar" in normalized:
        return "solar"
    return "arquitetura"


def iter_assets(root_paths: Sequence[Path]) -> Iterable[Path]:
    for root in root_paths:
        if not root.exists():
            continue
        for path in root.rglob("*"):
            if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS:
                yield path


def evaluate_budget_status(size_mb: float, budget_mb: float) -> str:
    safe_budget = max(0.001, float(budget_mb))
    ratio = float(size_mb) / safe_budget
    if ratio <= 0.85:
        return "ok"
    if ratio <= 1.0:
        return "warn"
    return "fail"


def evaluate_quality_gate(
    catalog: Dict[str, Any],
    category_budget_mb: Dict[str, float] | None = None,
) -> Dict[str, Any]:
    summary = catalog.get("summary", {}) if isinstance(catalog, dict) else {}
    category_size = summary.get("category_size_mb", {}) if isinstance(summary, dict) else {}
    naming_mismatch_paths = list(catalog.get("naming_mismatch_paths") or [])
    missing_naming_paths = list(catalog.get("missing_naming_paths") or [])

    budgets = dict(DEFAULT_CATEGORY_BUDGET_MB)
    if isinstance(category_budget_mb, dict):
        for key, value in category_budget_mb.items():
            try:
                budgets[str(key).strip().lower()] = float(value)
            except (TypeError, ValueError):
                continue

    categories = sorted(set(budgets.keys()) | set(category_size.keys()))
    budget_checks: List[Dict[str, Any]] = []
    for category in categories:
        size_mb = float(category_size.get(category, 0.0))
        budget_mb = float(budgets.get(category, 0.0))
        status = evaluate_budget_status(size_mb=size_mb, budget_mb=budget_mb)
        ratio = size_mb / max(0.001, budget_mb)
        budget_checks.append(
            {
                "category": category,
                "size_mb": _round3(size_mb),
                "budget_mb": _round3(budget_mb),
                "ratio": _round3(ratio),
                "status": status,
            }
        )

    budget_status = "ok"
    if any(item["status"] == "fail" for item in budget_checks):
        budget_status = "fail"
    elif any(item["status"] == "warn" for item in budget_checks):
        budget_status = "warn"

    naming_status = "ok"
    if missing_naming_paths:
        naming_status = "fail"
    elif naming_mismatch_paths:
        naming_status = "warn"

    overall_status = max(
        ("ok", budget_status, naming_status),
        key=lambda item: SEVERITY_RANK.get(item, 0),
    )

    return {
        "overall_status": overall_status,
        "budget_status": budget_status,
        "naming_status": naming_status,
        "budget_checks": budget_checks,
        "budget_failures": [item for item in budget_checks if item["status"] == "fail"],
        "budget_warnings": [item for item in budget_checks if item["status"] == "warn"],
        "missing_naming_paths": missing_naming_paths,
        "naming_mismatch_paths": naming_mismatch_paths,
        "naming_violation_count": len(missing_naming_paths) + len(naming_mismatch_paths),
    }


def build_asset_catalog(
    root_paths: Sequence[Path],
    category_budget_mb: Dict[str, float] | None = None,
) -> Dict[str, Any]:
    records: List[AssetRecord] = []
    for asset in iter_assets(root_paths):
        size_bytes = asset.stat().st_size
        profile = infer_profile(asset.stem)
        recommended = recommended_profile_by_size(size_bytes)
        record = AssetRecord(
            path=str(asset).replace("\\", "/"),
            extension=asset.suffix.lower(),
            size_bytes=size_bytes,
            size_mb=round(size_bytes / (1024 * 1024), 3),
            profile=profile,
            recommended_profile=recommended,
            naming_ok=profile != "unknown",
            category=infer_category(asset),
        )
        records.append(record)

    profile_counter = Counter(item.profile for item in records)
    category_counter = Counter(item.category for item in records)
    size_by_category: Dict[str, float] = defaultdict(float)
    for item in records:
        size_by_category[item.category] += item.size_mb

    mismatches = [
        item.path
        for item in records
        if item.profile != "unknown" and item.profile != item.recommended_profile
    ]
    missing_naming = [item.path for item in records if item.profile == "unknown"]

    catalog = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "roots": [str(path).replace("\\", "/") for path in root_paths],
        "assets": [asdict(item) for item in records],
        "summary": {
            "asset_count": len(records),
            "total_size_mb": round(sum(item.size_mb for item in records), 3),
            "profiles": dict(profile_counter),
            "categories": dict(category_counter),
            "category_size_mb": {key: round(value, 3) for key, value in sorted(size_by_category.items())},
            "naming_mismatch_count": len(mismatches),
            "missing_naming_count": len(missing_naming),
        },
        "naming_mismatch_paths": mismatches,
        "missing_naming_paths": missing_naming,
    }
    quality_gate = evaluate_quality_gate(catalog, category_budget_mb=category_budget_mb)
    catalog["quality_gate"] = quality_gate
    catalog["summary"]["quality_status"] = quality_gate["overall_status"]
    catalog["summary"]["budget_fail_count"] = len(quality_gate["budget_failures"])
    catalog["summary"]["budget_warn_count"] = len(quality_gate["budget_warnings"])
    return catalog


def render_markdown(catalog: Dict[str, Any]) -> str:
    summary = catalog.get("summary", {})
    quality_gate = catalog.get("quality_gate", {})
    lines = [
        "# 3D Asset Catalog Analysis",
        "",
        f"- generated_at: {catalog.get('generated_at')}",
        f"- asset_count: {summary.get('asset_count', 0)}",
        f"- total_size_mb: {summary.get('total_size_mb', 0)}",
        f"- quality_status: {summary.get('quality_status', 'ok')}",
        "",
        "## Profile distribution",
    ]
    for key, value in sorted((summary.get("profiles") or {}).items()):
        lines.append(f"- {key}: {value}")
    lines.extend(["", "## Category size (MB)"])
    for key, value in sorted((summary.get("category_size_mb") or {}).items()):
        lines.append(f"- {key}: {value}")
    lines.extend(
        [
            "",
            f"- naming_mismatch_count: {summary.get('naming_mismatch_count', 0)}",
            f"- missing_naming_count: {summary.get('missing_naming_count', 0)}",
            f"- naming_status: {quality_gate.get('naming_status', 'ok')}",
            "",
            "Naming convention target: `<asset_name>_<proxy|full|hero>.<ext>`",
        ]
    )
    lines.extend(["", "## Category budget checks"])
    for item in quality_gate.get("budget_checks", []):
        lines.append(
            f"- {item['category']}: {item['size_mb']}MB / {item['budget_mb']}MB "
            f"(ratio={item['ratio']}, status={item['status']})"
        )
    lines.extend(
        [
            "",
            f"- budget_status: {quality_gate.get('budget_status', 'ok')}",
            f"- overall_status: {quality_gate.get('overall_status', 'ok')}",
        ]
    )
    return "\n".join(lines)


def _parse_budget_overrides(raw_items: Sequence[str]) -> Dict[str, float]:
    parsed: Dict[str, float] = {}
    for item in raw_items:
        text = str(item or "").strip()
        if not text or "=" not in text:
            continue
        key, raw_value = text.split("=", 1)
        normalized_key = key.strip().lower()
        if not normalized_key:
            continue
        try:
            parsed[normalized_key] = float(raw_value)
        except ValueError:
            continue
    return parsed


def main() -> int:
    parser = argparse.ArgumentParser(description="Analyze local 3D assets for naming and size policy.")
    parser.add_argument(
        "--roots",
        nargs="*",
        default=["apps/vesta", "apps/mercurio", "aurion_data"],
        help="Root directories to scan for .glb/.ifc assets.",
    )
    parser.add_argument(
        "--output-json",
        default="out/performance/asset_catalog_analysis.json",
        help="JSON output path.",
    )
    parser.add_argument(
        "--output-md",
        default="out/performance/asset_catalog_analysis.md",
        help="Markdown output path.",
    )
    parser.add_argument(
        "--category-budget",
        action="append",
        default=[],
        help="Optional category budget override (format: categoria=MB).",
    )
    parser.add_argument(
        "--fail-on-budget",
        action="store_true",
        help="Return exit code 1 when any category exceeds its size budget.",
    )
    parser.add_argument(
        "--fail-on-naming",
        action="store_true",
        help="Return exit code 1 when naming does not follow *_proxy|*_full|*_hero.",
    )
    args = parser.parse_args()

    roots = [Path(item) for item in args.roots]
    catalog = build_asset_catalog(
        roots,
        category_budget_mb=_parse_budget_overrides(args.category_budget),
    )
    quality_gate = catalog.get("quality_gate", {})

    output_json = Path(args.output_json)
    output_md = Path(args.output_md)
    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_md.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")
    output_md.write_text(render_markdown(catalog), encoding="utf-8")

    print(f"[ASSET] JSON report: {output_json}")
    print(f"[ASSET] Markdown report: {output_md}")
    print(f"[ASSET] Quality status: {quality_gate.get('overall_status', 'ok')}")

    has_budget_fail = bool(quality_gate.get("budget_failures"))
    naming_status = str(quality_gate.get("naming_status", "ok")).lower()
    has_naming_violation = naming_status in {"warn", "fail"}

    should_fail = (args.fail_on_budget and has_budget_fail) or (
        args.fail_on_naming and has_naming_violation
    )
    if should_fail:
        print("[ASSET] Gate failure triggered by CLI strict mode.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
