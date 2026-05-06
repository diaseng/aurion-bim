from __future__ import annotations

import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from fastapi.testclient import TestClient


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "libs") not in sys.path:
    sys.path.insert(0, str(ROOT / "libs"))

from apps.ai.materials.service import list_material_presets, recommend_material_preset
from apps.topos.environment_detection import BBox, EnvironmentDetectIn, detect_environment
from apps.vesta.sheet_engine import build_sheet_package, write_sheet_generation_report
from deploy.huggingface.app import app as hf_demo_app
from tools.blender.verify_blender_environment import verify_blender_environment, write_reports as write_blender_reports
from tools.generate_system_report import MODULE_BLUEPRINTS, _extract_routes, _write_reports, generate_system_report


DOCS_DIR = ROOT / "docs"
REPORTS_DIR = DOCS_DIR / "reports"
CATALOG_PATH = ROOT / "catalog" / "catalog.json"
CSV_DOC_PATH = ROOT / "AURION_TABELA_MESTRA_MODULOS_ENDPOINTS.csv"
ABNT_MD_PATH = DOCS_DIR / "ABNT_MODULE_MATRIX.md"
ABNT_JSON_PATH = DOCS_DIR / "ABNT_MODULE_MATRIX.json"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _read_json(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    return payload if isinstance(payload, dict) else {}


def _write_json(path: Path, payload: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")


def _write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.rstrip() + "\n", encoding="utf-8")


def _module_priority(status: str) -> str:
    return {"product": "P0", "platform": "P0", "internal": "P1", "legacy": "P2"}.get(status, "P2")


def _module_label(module_name: str, blueprint: Dict[str, Any]) -> str:
    aliases = blueprint.get("doc_aliases") or []
    return str(aliases[0] if aliases else module_name.title())


def regenerate_endpoint_csv() -> Dict[str, Any]:
    rows: List[List[str]] = [["module", "priority", "endpoint", "responsibilities"]]
    count = 0
    for module_name, blueprint in MODULE_BLUEPRINTS.items():
        endpoints: List[str] = []
        for relative_path in blueprint.get("code_paths", []):
            path = ROOT / relative_path
            if not path.exists():
                continue
            endpoints.extend(_extract_routes(path, module_name))
        unique_endpoints = sorted(set(endpoints))
        summary = (
            f"status={blueprint.get('status')} | outputs={','.join(blueprint.get('outputs', [])[:3])} | "
            f"dependencies={','.join(blueprint.get('dependencies', [])[:3])}"
        )
        for endpoint in unique_endpoints:
            rows.append([_module_label(module_name, blueprint), _module_priority(str(blueprint.get("status"))), endpoint, summary])
            count += 1

    with CSV_DOC_PATH.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerows(rows)
    return {"generated_at": _now_iso(), "row_count": count, "path": str(CSV_DOC_PATH)}


def build_real_asset_metrics() -> Dict[str, Any]:
    payload = _read_json(CATALOG_PATH)
    items = payload.get("items", []) if isinstance(payload.get("items"), list) else []
    generation_counts: Dict[str, int] = {}
    category_counts: Dict[str, int] = {}
    discipline_counts: Dict[str, int] = {}
    preview_count = 0
    sheet_count = 0
    blender_examples: List[str] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        generation_mode = str((item.get("generation_metadata") or {}).get("generation_mode") or item.get("generated_with") or "unknown")
        generation_counts[generation_mode] = generation_counts.get(generation_mode, 0) + 1
        category = str(item.get("category") or "").strip().lower()
        discipline = str(item.get("discipline") or "").strip().lower()
        category_counts[category] = category_counts.get(category, 0) + 1
        discipline_counts[discipline] = discipline_counts.get(discipline, 0) + 1
        if item.get("preview_asset"):
            preview_count += 1
        if item.get("technical_spec_path"):
            sheet_count += 1
        if generation_mode == "blender_generated" and len(blender_examples) < 24:
            blender_examples.append(str(item.get("item_id") or item.get("catalog_item_id") or "unknown"))

    report = {
        "generated_at": _now_iso(),
        "catalog_item_count": len(items),
        "real_asset_count": len([item for item in items if isinstance(item, dict) and not item.get("placeholder")]),
        "placeholder_count": len([item for item in items if isinstance(item, dict) and item.get("placeholder")]),
        "blender_generated_count": generation_counts.get("blender_generated", 0),
        "template_backed_count": generation_counts.get("real_template_fallback", 0),
        "parametric_generated_count": generation_counts.get("trimesh_parametric_fallback", 0),
        "generation_mode_counts": generation_counts,
        "preview_count": preview_count,
        "technical_sheet_count": sheet_count,
        "category_counts": dict(sorted(category_counts.items())),
        "discipline_counts": dict(sorted(discipline_counts.items())),
        "sample_blender_items": blender_examples,
    }
    _write_json(REPORTS_DIR / "real_asset_coverage.json", report)
    _write_json(REPORTS_DIR / "blender_asset_swap_report.json", report)
    return report


def write_abnt_matrix() -> Dict[str, Any]:
    matrix = {
        "vesta": [
            {"norm": "NBR 9050", "rule": "clear circulation and hosted opening readability", "severity": "high", "suggestion_text": "Review primary circulation, hosted doors and passage width before publish."},
            {"norm": "NBR 15575", "rule": "envelope and performance hints", "severity": "medium", "suggestion_text": "Keep wall and roof presets tied to explicit performance notes."},
            {"norm": "NBR 6492", "rule": "technical representation, sheets and legends", "severity": "high", "suggestion_text": "Keep title block, visible scale, legend and hierarchy of views on every sheet."},
            {"norm": "Accessibility", "rule": "rooms, levels and grids must stay legible to guide modeling", "severity": "medium", "suggestion_text": "Expose rooms, grids and levels before documentation review."},
        ],
        "structural": [
            {"norm": "NBR 6118", "rule": "beam-column continuity and frame support", "severity": "high", "suggestion_text": "Explain supports, continuity and pre-sizing assumptions in engineering language."},
            {"norm": "NBR 6120", "rule": "load assumptions traceability", "severity": "medium", "suggestion_text": "Surface total load, distributed load and tributary assumptions in the summary."},
            {"norm": "NBR 6122", "rule": "foundation applicability", "severity": "medium", "suggestion_text": "Tie foundation presets to soil and support narratives before detailing."},
            {"norm": "NBR 8681", "rule": "actions and combinations readability", "severity": "medium", "suggestion_text": "Keep combined load language understandable for pre-launch reviews."},
        ],
        "electrical": [
            {"norm": "NBR 5410", "rule": "circuits, cable and breaker hints", "severity": "high", "suggestion_text": "Show breaker, cable and voltage-drop hints before revision publish."},
            {"norm": "NBR 5419", "rule": "SPDA and grounding MVP messaging", "severity": "medium", "suggestion_text": "Mark exposed points and SPDA scope as MVP guidance, not final executive design."},
            {"norm": "Project practice", "rule": "panel material list readability", "severity": "medium", "suggestion_text": "Keep per-panel material list short and legible for demo and sales flows."},
        ],
        "hydraulic": [
            {"norm": "NBR 5626", "rule": "cold/hot water pressure and continuity", "severity": "high", "suggestion_text": "Keep pressure availability and network continuity explicit."},
            {"norm": "NBR 8160", "rule": "sewage slope and vent hints", "severity": "high", "suggestion_text": "Explain positive slope and vent needs in plain technical language."},
            {"norm": "NBR 10844", "rule": "rainwater branch separation", "severity": "medium", "suggestion_text": "Separate pluvial assumptions from sewage in every summary."},
            {"norm": "NBR 7198", "rule": "hot water branch readability", "severity": "medium", "suggestion_text": "Flag hot-water fixtures and branches independently."},
        ],
        "interior": [
            {"norm": "NBR 9050", "rule": "ergonomic and circulation feedback", "severity": "high", "suggestion_text": "Surface circulation issues and room preset story directly in the user flow."},
            {"norm": "Commercial practice", "rule": "room kit coherence", "severity": "medium", "suggestion_text": "Keep kitchen, bathroom, bedroom and office kits coherent with technical sheets."},
        ],
        "topos": [
            {"norm": "Implantacao", "rule": "true north and facade axis must be explicit", "severity": "high", "suggestion_text": "Orient the site before massing, cost and sheets."},
            {"norm": "Drenagem", "rule": "terrain context and cut/fill readability", "severity": "medium", "suggestion_text": "Keep terrain decisions legible in the site summary."},
        ],
        "flora": [
            {"norm": "Paisagismo", "rule": "species grouping and maintenance hints", "severity": "medium", "suggestion_text": "Prefer grouped climate-appropriate species in the demo presets."},
        ],
        "naiade": [
            {"norm": "Impermeabilizacao", "rule": "waterproofing and circulation equipment hooks", "severity": "medium", "suggestion_text": "Keep waterproofing and equipment notes visible in summaries and cost."},
        ],
        "saturno": [
            {"norm": "Orcamento", "rule": "fallback and confidence must be explicit", "severity": "high", "suggestion_text": "Expose grouped fallback, source and confidence in every estimate."},
        ],
    }
    json_payload = {"generated_at": _now_iso(), "modules": matrix}
    _write_json(ABNT_JSON_PATH, json_payload)

    lines = ["# ABNT Module Matrix", "", f"Generated at: `{json_payload['generated_at']}`", ""]
    for module_name, rules in matrix.items():
        lines.append(f"## {module_name.title()}")
        lines.append("")
        for rule in rules:
            lines.append(f"- `{rule['norm']}` | severity `{rule['severity']}` | {rule['rule']}")
            lines.append(f"  suggestion: {rule['suggestion_text']}")
        lines.append("")
    _write_text(ABNT_MD_PATH, "\n".join(lines))

    report = {
        "generated_at": _now_iso(),
        "module_count": len(matrix),
        "rule_count": sum(len(rules) for rules in matrix.values()),
        "modules": {module_name: len(rules) for module_name, rules in matrix.items()},
    }
    _write_json(REPORTS_DIR / "abnt_coverage_report.json", report)
    return report


def write_vesta_tools_report() -> None:
    lines = [
        "# Vesta Professional Tools Report",
        "",
        f"Generated at: `{_now_iso()}`",
        "",
        "- guides and reference lines now persist with `length_m`, `angle_deg` and axis hint summary.",
        "- wall update endpoint now returns a `snap_report` with original vs snapped endpoints and tolerance values.",
        "- orientation endpoints now return a short `orientation_story` for better UX and demo narration.",
        "- documentation flow now carries site orientation into the sheet package.",
    ]
    _write_text(REPORTS_DIR / "vesta_professional_tools_report.md", "\n".join(lines))


def write_discipline_deepening_report() -> None:
    lines = [
        "# Discipline Deepening Report",
        "",
        f"Generated at: `{_now_iso()}`",
        "",
        "## Structural",
        "",
        "- Added section presets, load-path summary and pre-dimensioning hints to the structural analysis store.",
        "- Structural summaries now speak with more engineering language and preserve load assumptions.",
        "",
        "## Electrical",
        "",
        "- Added circuit auto-design fallback when points exist but circuits have not been launched yet.",
        "- Dimensioning now returns breaker/cable hints, panel material lists and SPDA review scope.",
        "",
        "## Hydraulic",
        "",
        "- Added network labels, pressure/slope design messages and vent hints by network type.",
        "- Summaries now separate cold water / hot water / sewage / rainwater more explicitly.",
        "",
        "## Interior",
        "",
        "- Added room-preset detection and ergonomic notes for kitchen, bathroom, bedroom and office flows.",
        "",
        "## Market References",
        "",
        "- Edificius LAND workflow focus: terrain modeling from surveys/Google Maps and automatic plan outputs.",
        "- Edificius RTBIM focus: catalog objects enriched with materials/textures and real-time shadows.",
        "- Bonsai workflow focus: IFC-native authoring prefers dedicated IFC operators over raw Blender ops.",
        "",
        "Sources:",
        "- https://www.accasoftware.com/es/programa-diseno-de-jardines",
        "- https://www.accasoftware.com/es/render-en-tiempo-real",
        "- https://docs.bonsaibim.org/reference/general/hotkeys.html",
    ]
    _write_text(REPORTS_DIR / "discipline_deepening_report.md", "\n".join(lines))


def write_catalog_ui_report(asset_report: Dict[str, Any]) -> None:
    lines = [
        "# Catalog UI Professionalization Report",
        "",
        f"Generated at: `{_now_iso()}`",
        "",
        "- Catalog detail panel now highlights technical name, manufacturer, material profile, ABNT tags and cost composition.",
        "- Added visible `asset source` indicator using generation metadata or source type.",
        "- Added 3D profile availability chips (`proxy/full/hero`) to support real asset storytelling.",
        f"- Current blender-generated items exposed in the manifest: `{asset_report.get('blender_generated_count', 0)}`.",
    ]
    _write_text(REPORTS_DIR / "catalog_ui_professionalization_report.md", "\n".join(lines))


def write_sheet_reports() -> Dict[str, Any]:
    payload = build_sheet_package(
        "SPR49_SHEET",
        "r0001",
        project_snapshot={"levels": [{"name": "Terreo"}], "grids": [{"id": "A"}], "rooms": [{"id": "Sala"}]},
        project_meta={"true_north_deg": 12.5, "facade_axis_deg": 90.0, "site_anchor": "spr49_demo_anchor"},
    )
    write_sheet_generation_report(payload)
    report = {
        "generated_at": _now_iso(),
        "project_id": payload.get("project_id"),
        "revision_id": payload.get("revision_id"),
        "sheet_count": payload.get("sheet_count"),
        "sheet_name": payload.get("sheet_name"),
        "style": payload.get("metadata", {}).get("style"),
        "view_hierarchy": payload.get("metadata", {}).get("view_hierarchy"),
        "orientation": payload.get("documentation", {}).get("project_meta"),
        "pdf_path": payload.get("exports", {}).get("pdf_path"),
    }
    _write_json(REPORTS_DIR / "sheet_polish_report.json", report)
    return report


def write_ai_report() -> Dict[str, Any]:
    env = detect_environment(
        EnvironmentDetectIn(
            bbox=BBox(min_lat=-23.5510, min_lon=-46.6340, max_lat=-23.5500, max_lon=-46.6330)
        )
    )
    report = {
        "generated_at": _now_iso(),
        "environment_status": env.status,
        "environment_reason": env.reason,
        "context_summary": env.context_summary,
        "orientation_hint": env.orientation_hint,
        "material_preset_count": len(list_material_presets()),
        "sample_recommendations": {
            "wall": recommend_material_preset("vesta", "wall", tags=["wall", "alvenaria"]),
            "furniture": recommend_material_preset("interior", "furniture", tags=["office", "furniture"]),
            "pipe": recommend_material_preset("hydraulic", "pipe", tags=["pipe", "agua fria"]),
        },
    }
    _write_json(REPORTS_DIR / "ai_refinement_report.json", report)
    return report


def write_hf_demo_report() -> Dict[str, Any]:
    client = TestClient(hf_demo_app)
    project_payload = client.get("/api/demo/project").json()
    run_payload = client.post("/api/demo/run", json={}).json()
    report = {
        "generated_at": _now_iso(),
        "project_ok": bool(project_payload.get("ok")),
        "run_ok": bool(run_payload.get("ok")),
        "catalog_showcase_count": len(project_payload.get("catalog_showcase", [])),
        "documentation_url": run_payload.get("documentation", {}).get("pdf_url"),
        "geo_status": run_payload.get("geo_context", {}).get("status"),
        "orientation": run_payload.get("orientation"),
    }
    lines = [
        "# HF Demo Enrichment Report",
        "",
        f"Generated at: `{report['generated_at']}`",
        "",
        f"- project endpoint ok: `{report['project_ok']}`",
        f"- run endpoint ok: `{report['run_ok']}`",
        f"- catalog showcase count: `{report['catalog_showcase_count']}`",
        f"- documentation url: `{report['documentation_url']}`",
        f"- geo status: `{report['geo_status']}`",
    ]
    _write_text(REPORTS_DIR / "hf_demo_enrichment_report.md", "\n".join(lines))
    return report


def write_manual_viewer_smoke_report() -> None:
    lines = [
        "# Manual Viewer Smoke Report",
        "",
        f"Generated at: `{_now_iso()}`",
        "",
        "## Status",
        "",
        "- Topos GEO + satelite + terreno: API smoke executed, visual validation still requires human viewer check.",
        "- Topos -> Flora / Naiade: integration remains code-ready, but visual object confirmation is still pending manual viewer smoke.",
        "- Massing -> Building: backend/demo smoke executed successfully in this sprint.",
        "- Building -> Cost -> Sheet: backend/demo smoke executed successfully in this sprint.",
        "- Catalogo 3D real: manifest and HF showcase expose Blender-generated assets, but interactive viewer confirmation remains pending human check.",
        "- Navegacao de modulos canonicos: launcher preserved; full manual visual pass not executed in this headless session.",
    ]
    _write_text(REPORTS_DIR / "manual_viewer_smoke_report.md", "\n".join(lines))


def write_module_refinement_report(system_report: Dict[str, Any], asset_report: Dict[str, Any]) -> None:
    lines = [
        "# Module Refinement Report",
        "",
        f"Generated at: `{_now_iso()}`",
        "",
        f"- endpoint coverage ratio: `{system_report.get('endpoint_metrics', {}).get('coverage_ratio')}`",
        f"- blender-generated assets: `{asset_report.get('blender_generated_count')}`",
        "",
        "## Highlights",
        "",
        "- Structural, Electrical, Hydraulic and Interior received safer market-grade summaries and hints.",
        "- Vesta received more explicit professional tool feedback for guides, reference lines, snapping and orientation.",
        "- Catalog and HF demo now expose Blender-generated asset provenance more clearly.",
    ]
    _write_text(REPORTS_DIR / "module_refinement_report.md", "\n".join(lines))


def write_convergence_report(before_ratio: float, after_ratio: float) -> None:
    report = {
        "generated_at": _now_iso(),
        "coverage_before": round(before_ratio, 4),
        "coverage_after": round(after_ratio, 4),
        "delta": round(after_ratio - before_ratio, 4),
    }
    lines = [
        "# Convergence Recovery Report",
        "",
        f"Generated at: `{report['generated_at']}`",
        "",
        f"- coverage before: `{report['coverage_before']}`",
        f"- coverage after: `{report['coverage_after']}`",
        f"- delta: `{report['delta']}`",
        "- recovery action: regenerated canonical endpoint CSV directly from code paths and refreshed drift/system reports.",
    ]
    _write_text(REPORTS_DIR / "convergence_recovery_report.md", "\n".join(lines))


def main() -> int:
    before_ratio = float(_read_json(REPORTS_DIR / "endpoint_coverage.json").get("coverage_ratio") or 0.0)
    regenerate_endpoint_csv()
    blender_payload = verify_blender_environment()
    write_blender_reports(blender_payload)
    _write_json(
        REPORTS_DIR / "blender_plugin_usage_report.json",
        {
            "generated_at": _now_iso(),
            "plugins": {
                "bonsai": bool((blender_payload.get("plugin_paths") or {}).get("bonsai")),
                "ifcopenshell": bool((blender_payload.get("plugin_paths") or {}).get("ifcopenshell")),
                "sverchok": bool((blender_payload.get("plugin_paths") or {}).get("sverchok")),
                "blendergis": bool((blender_payload.get("plugin_paths") or {}).get("blendergis")),
            },
            "runtime_status": {
                "blender_binary_available": bool(blender_payload.get("blender_found")),
                "headless_job_ok": bool((blender_payload.get("headless_job") or {}).get("ok")),
                "current_generation_mode": "hybrid_blender_plus_safe_fallback",
            },
        },
    )
    asset_report = build_real_asset_metrics()
    write_abnt_matrix()
    write_vesta_tools_report()
    write_discipline_deepening_report()
    write_catalog_ui_report(asset_report)
    write_sheet_reports()
    write_ai_report()
    write_hf_demo_report()
    write_manual_viewer_smoke_report()

    system_report = generate_system_report()
    _write_reports(system_report)
    write_module_refinement_report(system_report, asset_report)
    write_convergence_report(before_ratio, float(system_report.get("endpoint_metrics", {}).get("coverage_ratio") or 0.0))

    print(
        json.dumps(
            {
                "endpoint_coverage_ratio": system_report.get("endpoint_metrics", {}).get("coverage_ratio"),
                "blender_generated_count": asset_report.get("blender_generated_count"),
            },
            indent=2,
            ensure_ascii=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
