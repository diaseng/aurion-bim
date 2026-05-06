from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "libs") not in sys.path:
    sys.path.insert(0, str(ROOT / "libs"))

from apps.topos.environment_detection import BBox, EnvironmentDetectIn, detect_environment
from apps.topos.site_orientation import (
    SiteFacadeAxisIn,
    SiteTrueNorthIn,
    get_shadow_context_preview,
    set_facade_axis,
    set_true_north,
)


DOCS_DIR = ROOT / "docs"
REPORTS_DIR = DOCS_DIR / "reports"

ABNT_MATRIX: Dict[str, List[Dict[str, Any]]] = {
    "vesta": [
        {"norm": "NBR 9050", "rule": "clear circulation and accessible room hints", "endpoint_impact": ["/vesta/rooms", "/vesta/doors"], "viewer_impact": "room badges and accessibility checks", "severity": "high", "suggestion_text": "Review door widths and primary circulation routes."},
        {"norm": "NBR 15575", "rule": "basic performance and enclosure hints", "endpoint_impact": ["/vesta/walls", "/vesta/roofs"], "viewer_impact": "wall and roof envelope readability", "severity": "medium", "suggestion_text": "Prefer envelope presets with explicit performance targets."},
        {"norm": "NBR 6492", "rule": "representation and technical drawing readability", "endpoint_impact": ["/vesta/documentation/generate"], "viewer_impact": "sheet title, scale, legend, line hierarchy", "severity": "high", "suggestion_text": "Keep title block, legend, and visible scale on all demo sheets."},
    ],
    "structural": [
        {"norm": "NBR 6118", "rule": "reinforced concrete warnings and pre-dimensioning", "endpoint_impact": ["/structural/analyze"], "viewer_impact": "structural issue messaging", "severity": "high", "suggestion_text": "Explain beam-column continuity and pre-sizing assumptions."},
        {"norm": "NBR 6120", "rule": "load assumptions traceability", "endpoint_impact": ["/structural/analyze"], "viewer_impact": "load summary overlays", "severity": "medium", "suggestion_text": "Expose basic load-path notes in the structural summary."},
        {"norm": "NBR 6122", "rule": "foundation preset applicability", "endpoint_impact": ["/structural/foundations"], "viewer_impact": "foundation family hints", "severity": "medium", "suggestion_text": "Use footing presets tied to soil/foundation narratives."},
    ],
    "electrical": [
        {"norm": "NBR 5410", "rule": "circuits, breakers, cable hints", "endpoint_impact": ["/electrical/design"], "viewer_impact": "readable issue severity and circuit messages", "severity": "high", "suggestion_text": "Surface breaker and cable hints before publish."},
        {"norm": "NBR 5419", "rule": "SPDA and grounding MVP messaging", "endpoint_impact": ["/electrical/analyze"], "viewer_impact": "SPDA badges in issue list", "severity": "medium", "suggestion_text": "Indicate SPDA scope clearly as MVP guidance, not final engineering."},
    ],
    "hydraulic": [
        {"norm": "NBR 5626", "rule": "cold and hot water readability", "endpoint_impact": ["/hydraulic/design"], "viewer_impact": "network separation labels", "severity": "high", "suggestion_text": "Keep cold, hot, sewage, and rain networks clearly separated."},
        {"norm": "NBR 8160", "rule": "sewage continuity and slope hints", "endpoint_impact": ["/hydraulic/analyze"], "viewer_impact": "slope issues and continuity tags", "severity": "high", "suggestion_text": "Explain slope and continuity warnings in plain technical Portuguese."},
        {"norm": "NBR 10844", "rule": "rainwater collection basics", "endpoint_impact": ["/hydraulic/design"], "viewer_impact": "rainwater branch hints", "severity": "medium", "suggestion_text": "Flag rainwater collection assumptions separately from sewage."},
        {"norm": "NBR 7198", "rule": "hot water hints", "endpoint_impact": ["/hydraulic/design"], "viewer_impact": "hot-water circuit notes", "severity": "medium", "suggestion_text": "Highlight hot-water fixtures and branch recommendations."},
    ],
    "topos": [
        {"norm": "implantacao", "rule": "true north and facade axis must be explicit", "endpoint_impact": ["/topos/site/orientation/true-north", "/topos/site/orientation/facade-axis"], "viewer_impact": "site orientation ribbon and shadow summary", "severity": "high", "suggestion_text": "Orient the project before massing and documentation."},
        {"norm": "drenagem", "rule": "terrain and cut-fill context should remain readable", "endpoint_impact": ["/topos/terrain/import", "/topos/excavation"], "viewer_impact": "terrain notes and drainage hints", "severity": "medium", "suggestion_text": "Keep cut/fill and drainage assumptions visible in the site summary."},
    ],
    "flora": [
        {"norm": "paisagismo", "rule": "species grouping and maintenance hints", "endpoint_impact": ["/flora/plants"], "viewer_impact": "plant grouping and maintenance labels", "severity": "medium", "suggestion_text": "Prefer climate-appropriate grouped species in demo presets."},
    ],
    "naiade": [
        {"norm": "impermeabilizacao", "rule": "pool and water-feature waterproofing hooks", "endpoint_impact": ["/naiade/pools"], "viewer_impact": "waterproofing cost and system notes", "severity": "medium", "suggestion_text": "Keep waterproofing and circulation equipment visible in summaries."},
    ],
    "saturno": [
        {"norm": "orcamento", "rule": "cost fallback and confidence must be explicit", "endpoint_impact": ["/saturno/sinapi/by-family", "/saturno/cost/estimate/from-project"], "viewer_impact": "fallback badges and confidence labels", "severity": "high", "suggestion_text": "Expose grouped fallback and confidence level in every estimate."},
    ],
}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _write_json(path: Path, payload: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")


def _write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.rstrip() + "\n", encoding="utf-8")


def generate_abnt_matrix() -> None:
    json_path = DOCS_DIR / "ABNT_MODULE_MATRIX.json"
    md_path = DOCS_DIR / "ABNT_MODULE_MATRIX.md"
    payload = {"generated_at": _now_iso(), "modules": ABNT_MATRIX}
    _write_json(json_path, payload)

    lines = ["# ABNT Module Matrix", "", f"Generated at: `{payload['generated_at']}`", ""]
    for module, rules in ABNT_MATRIX.items():
        lines.append(f"## {module.title()}")
        lines.append("")
        for rule in rules:
            lines.append(f"- `{rule['norm']}` | severity `{rule['severity']}` | {rule['rule']}")
            lines.append(f"  impact: {', '.join(rule['endpoint_impact'])}")
            lines.append(f"  suggestion: {rule['suggestion_text']}")
        lines.append("")
    _write_text(md_path, "\n".join(lines))

    report = {
        "generated_at": _now_iso(),
        "module_count": len(ABNT_MATRIX),
        "rule_count": sum(len(rules) for rules in ABNT_MATRIX.values()),
        "modules": {module: len(rules) for module, rules in ABNT_MATRIX.items()},
    }
    _write_json(REPORTS_DIR / "abnt_coverage_report.json", report)


def generate_blender_plugin_docs() -> None:
    md_path = DOCS_DIR / "BLENDER_PLUGIN_PIPELINE.md"
    lines = [
        "# Blender Plugin Pipeline",
        "",
        "## Scope",
        "",
        "- Bonsai / IfcOpenShell: IFC import-export, BIM metadata, OpenBIM bridge.",
        "- Sverchok: procedural family generation, configurable geometry graphs, repeatable parametric assets.",
        "- BlenderGIS: terrain context, DEM / GeoTIFF alignment, projected image workflows.",
        "",
        "## SAFE MODE",
        "",
        "- Current environment has no Blender binary on PATH, so Sprint 48 uses template-backed and trimesh-parametric fallbacks.",
        "- The pipeline remains compatible with future Blender headless execution; job folders and generated metadata are already emitted.",
        "",
        "## Intended Usage",
        "",
        "- real catalog family generation",
        "- landscape/context asset generation",
        "- terrain triangulation and projected satellite studies",
        "- future solar/shadow and energy simulation support",
    ]
    _write_text(md_path, "\n".join(lines))
    report = {
        "generated_at": _now_iso(),
        "plugins": {
            "bonsai_ifcopenshell": "planned_supported",
            "sverchok": "planned_supported",
            "blendergis": "planned_supported",
        },
        "runtime_status": {
            "blender_binary_available": False,
            "current_generation_mode": "template_or_trimesh_fallback",
        },
    }
    _write_json(REPORTS_DIR / "blender_plugin_usage_report.json", report)


def generate_site_orientation_report() -> None:
    set_true_north(
        SiteTrueNorthIn(
            project_id="SPR48_DEMO",
            true_north_deg=0.0,
            latitude=-23.5505,
            longitude=-46.6333,
            source="sprint48_report",
        )
    )
    set_facade_axis(
        SiteFacadeAxisIn(
            project_id="SPR48_DEMO",
            start=[0.0, 0.0],
            end=[18.0, 0.0],
            true_north_deg=0.0,
            latitude=-23.5505,
            longitude=-46.6333,
            source="sprint48_report",
        )
    )
    report = get_shadow_context_preview("SPR48_DEMO", latitude=-23.5505)
    _write_json(REPORTS_DIR / "site_orientation_report.json", report)


def generate_context_ai_report() -> None:
    payload = detect_environment(
        EnvironmentDetectIn(
            bbox=BBox(
                min_lat=-23.5510,
                min_lon=-46.6340,
                max_lat=-23.5500,
                max_lon=-46.6330,
            )
        )
    )
    report = {
        "generated_at": _now_iso(),
        "status": payload.status,
        "reason": payload.reason,
        "tree_count": len(payload.trees),
        "water_body_count": len(payload.water_bodies),
        "built_mass_count": len(payload.built_masses),
        "context_summary": payload.context_summary,
        "orientation_hint": payload.orientation_hint,
    }
    _write_json(REPORTS_DIR / "context_ai_report.json", report)


def generate_local_run_tutorial() -> None:
    lines = [
        "# Local Run Tutorial",
        "",
        "## Goal",
        "",
        "Run the refined Aurion stack locally in SAFE MODE for manual smoke and demo rehearsal.",
        "",
        "## PowerShell",
        "",
        "```powershell",
        "./scripts/run_local_saas.ps1 -DryRun",
        "./scripts/run_local_saas.ps1 -NoBrowser",
        "```",
        "",
        "## Bash",
        "",
        "```bash",
        "DRY_RUN=1 OPEN_BROWSER=0 ./scripts/run_local_saas.sh",
        "OPEN_BROWSER=0 ./scripts/run_local_saas.sh",
        "```",
        "",
        "## Recommended Smoke",
        "",
        "- load GEO context and terrain",
        "- set true north or facade axis",
        "- create massing and publish building",
        "- estimate cost",
        "- generate sheet/documentation",
    ]
    _write_text(DOCS_DIR / "LOCAL_RUN_TUTORIAL.md", "\n".join(lines))


def main() -> int:
    generate_abnt_matrix()
    generate_blender_plugin_docs()
    generate_site_orientation_report()
    generate_context_ai_report()
    generate_local_run_tutorial()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
