#!/usr/bin/env python3
from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
REPORTS_DIR = ROOT / "docs" / "reports"
MANUALS_DIR = ROOT / "docs" / "manuals"
CODEX_DIR = ROOT / "docs" / "codex"
FRONTEND_MODULES_DIR = ROOT / "frontend" / "src" / "modules"
MODULE_ROUTER_PATH = ROOT / "frontend" / "src" / "app" / "ModuleRouter.tsx"
MODULE_REGISTRY_PATH = ROOT / "apps" / "core" / "module_registry.py"
ENDPOINT_JSON_PATH = ROOT / "docs" / "codex" / "GERADO" / "fastapi_endpoints.json"

SPRINT91_BASELINE = [
    "docs/reports/sprint91_ui_polish.md",
    "docs/reports/sprint91_canvas_dominance.md",
    "docs/reports/sprint91_feature_hardening.md",
    "docs/reports/sprint91_module_consistency.md",
    "docs/reports/sprint91_minerva_ai.md",
    "docs/reports/sprint91_validation.md",
]

CONVERSATION_MODULE_LIST = [
    "vesta", "vulcano", "jupiter", "netuno", "saturno", "mercurio",
    "flora", "topos", "lares", "naiade", "stadium", "apolo",
    "minerva", "atlas", "chronos", "hermes", "gaia", "athena",
    "hephaestus", "ai", "urban", "plugins",
]

MODULE_PRIORITY_ORDER = [
    "vesta", "jupiter", "netuno", "vulcano", "lares", "saturno",
    "mercurio", "flora", "topos", "naiade", "apolo", "stadium",
]

TEXT_SUFFIXES = {".md", ".txt", ".json", ".yaml", ".yml", ".csv"}


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def m(
    module_id: str,
    name: str,
    component: str,
    routes: list[str],
    sources: list[str],
    contracts: list[str],
    backend: str,
    frontend: str,
    catalog: str,
    inspector: str,
    ribbon: str,
    views: str,
    revision: str,
    installer: str,
    gap: str,
    next_action: str,
    surface: str,
    hidden: str,
) -> dict[str, Any]:
    return {
        "module_id": module_id,
        "name": name,
        "component": component,
        "routes": routes,
        "sources": sources,
        "contracts": contracts,
        "backend_capability_level": backend,
        "frontend_exposure_level": frontend,
        "catalog_visibility": catalog,
        "inspector_edit_depth": inspector,
        "ribbon_maturity": ribbon,
        "view_scale_support": views,
        "revision_federation_support": revision,
        "local_installer_relevance": installer,
        "competitor_gap": gap,
        "safe_next_action": next_action,
        "current_ui_exposure": surface,
        "keep_hidden": hidden,
    }


MODULES = [
    m("vesta", "Vesta", "VestaModule.tsx", ["vesta"], ["vesta"], ["/vesta/scene/default", "/vesta/walls", "/vesta/projects/{project_id}/publish"], "strong", "strong", "high", "deep", "strong", "full", "strong", "critical", "Needs deeper sheet/type depth.", "Expose more type and publish cues via browser and palette.", "Canvas-first authoring, catalog-first walls, publish/load/federation already visible.", "No fake live sync or fake sheet package."),
    m("vulcano", "Vulcano", "VulcanoModule.tsx / StructuralModule.tsx", ["vulcano", "structural"], ["vulcano"], ["/vulcano/columns", "/vulcano/beams", "/projects/{project_id}/revisions/{revision_id}/structural/analysis"], "strong", "medium", "medium", "medium", "strong", "full", "medium", "high", "Technical review still lighter than specialized structural tools.", "Promote precheck, support and revision signals in browser/palette.", "Shared shell plus revision-aware structural workspace are real.", "No fake sizing or detailing parity."),
    m("jupiter", "Jupiter", "JupiterModule.tsx / ElectricalModule.tsx", ["jupiter", "electrical"], ["jupiter"], ["/jupiter/conduits", "/jupiter/panels", "/projects/{project_id}/revisions/{revision_id}/electrical/points"], "strong", "medium", "medium", "medium", "strong", "full", "medium", "high", "Needs stronger panel/circuit review packaging.", "Promote circuit, point and panel linkage in browser/palette.", "Revision-aware electrical workspace and metrics are already wired.", "No fake feeder sizing or deep SPDA parity."),
    m("netuno", "Netuno", "NetunoModule.tsx / HydraulicModule.tsx", ["netuno", "hydraulic"], ["netuno"], ["/netuno/pipes", "/netuno/reservoirs", "/projects/{project_id}/revisions/{revision_id}/hydraulic/network"], "strong", "medium", "medium", "medium", "strong", "full", "medium", "high", "Needs stronger pressure and vertical logic packaging.", "Expose pressure, fixtures and architecture references more clearly.", "Revision-aware hydraulic workspace and metrics are already real.", "No fake hydraulic sizing dashboard."),
    m("saturno", "Saturno", "SaturnoModule.tsx", ["saturno"], ["saturno"], ["/saturno/budget", "/saturno/sinapi/search", "/saturno/compositions/search"], "strong", "strong", "medium", "medium", "strong", "contextual", "strong", "critical", "Needs stronger provenance and scenario framing.", "Promote fallback, composition and standards cues inside the shell.", "Budget, SINAPI, composition and publish/load are already visible.", "No fake ERP or procurement parity."),
    m("mercurio", "Mercurio", "MercurioModule.tsx", ["mercurio"], ["mercurio"], ["/mercurio/import", "/projects/{project_id}/export-ifc", "/mercurio/revisions"], "strong", "strong", "medium", "medium", "strong", "viewer", "strong", "critical", "Needs richer federation review and issue framing.", "Promote revision, source and export feedback more clearly.", "Import, publish/load, revision and export IFC are already visible.", "No fake live federation or semantic RVT editing."),
    m("flora", "Flora", "FloraModule.tsx", ["flora"], ["flora"], ["/flora/plants", "/flora/irrigation", "/flora/landscape/summary"], "moderate", "medium", "medium", "medium", "medium", "full", "medium", "high", "Landscape packaging still lighter than a polished specialist tool.", "Promote planting, irrigation and maintenance/cost cues.", "Outdoor workspace, browser and ribbon are already present.", "No fake render-grade planting library."),
    m("topos", "Topos", "ToposModule.tsx", ["topos"], ["topos"], ["/topos/terrain", "/topos/survey", "/topos/cutfill"], "strong", "medium", "low", "medium", "medium", "full", "medium", "high", "Needs clearer topo-first review cues.", "Promote geo source, cut/fill and orientation states.", "Terrain, survey and cut/fill actions are already visible.", "No fake civil/GIS parity."),
    m("lares", "Lares", "LaresModule.tsx / InteriorModule.tsx", ["lares", "interior"], ["lares"], ["/lares/furniture", "/lares/ergonomics", "/lares/layouts"], "moderate", "medium", "medium", "medium", "medium", "full", "medium", "high", "Needs richer family and finish depth.", "Promote room context, layout feedback and finish metadata.", "Room-aware furniture/layout flow already uses the shared shell.", "No fake render-grade interiors or fabrication flow."),
    m("naiade", "Naiade", "NaiadeModule.tsx", ["naiade"], ["naiade"], ["/naiade/pools", "/naiade/spas", "/naiade/systems"], "moderate", "medium", "medium", "medium", "medium", "full", "medium", "medium", "Niche module needs stronger systems and cost framing.", "Promote waterproofing, systems and Topos linkage.", "Specialized outdoor shell is already present.", "No fake aquatic engineering parity."),
    m("stadium", "Stadium", "StadiumModule.tsx", ["stadium"], ["stadium"], ["/stadium/courts", "/stadium/equipment", "/stadium/lighting"], "moderate", "medium", "medium", "medium", "medium", "full", "medium", "medium", "Sports specialization needs stronger package review cues.", "Promote court, equipment and lighting review branches.", "Dedicated sports shell is already visible.", "No fake venue-management parity."),
    m("apolo", "Apolo", "ApoloModule.tsx", ["apolo", "apollo"], ["apolo", "apollo"], ["/apolo/systems", "/apolo/panels", "/apolo/simulation"], "moderate", "medium", "medium", "medium", "medium", "full", "medium", "medium", "Solar flow needs stronger technical/commercial packaging.", "Promote topology, efficiency and Saturno linkage.", "Systems, panels, inverters and topology are already visible.", "No fake utility-grade simulation parity."),
    m("minerva", "Minerva", "AIModule.tsx", ["minerva"], ["minerva", "ai"], ["/minerva/jobs/submit", "/minerva/jobs/{job_id}", "/ai/workflows/minerva"], "moderate", "medium", "low", "low", "medium", "contextual", "medium", "high", "AI review is real but still a copiloto layer.", "Promote issue/recommendation visibility around active revision.", "Review, issues and suggestions are already surfaced in AI mode.", "No fake autonomous modeling or auto-remediation."),
    m("atlas", "Atlas", "PlatformEngineModule.tsx", ["atlas"], ["atlas"], ["/atlas/jobs/submit", "/atlas/jobs/queue", "/atlas/artifacts/{filename}"], "strong", "medium", "low", "low", "medium", "n/a", "support", "critical", "Ops visibility exists but still feels support-first.", "Promote queue/artifact health from launcher and platform shell.", "Queue, health and artifacts are already visible.", "No fake enterprise orchestrator claims."),
    m("chronos", "Chronos", "PlatformEngineModule.tsx", ["chronos"], ["chronos"], ["/chronos/jobs/submit", "/chronos/jobs/queue", "/chronos/artifacts/{filename}"], "strong", "medium", "low", "low", "medium", "n/a", "support", "high", "Timeline/dependency packaging is still light.", "Promote dependency and latency cues in the platform shell.", "Scheduler and timeline states are already visible.", "No fake scheduler-suite parity."),
    m("hermes", "Hermes", "PlatformEngineModule.tsx", ["hermes"], ["hermes"], ["/hermes/jobs/submit", "/hermes/jobs/queue", "/hermes/artifacts/{filename}"], "strong", "medium", "low", "low", "medium", "n/a", "support", "high", "Event flow exists but still feels support-first.", "Promote traceability and source flow in clearer cards.", "Events and traceability are already visible.", "No fake integration-bus parity."),
    m("gaia", "Gaia", "PlatformEngineModule.tsx", ["gaia"], ["gaia"], ["/gaia/jobs/submit", "/gaia/jobs/queue", "/gaia/artifacts/{filename}"], "strong", "medium", "low", "low", "medium", "contextual", "support", "high", "Geo provenance is real but still ops-first.", "Promote dataset coverage and Urban/Topos linkage.", "Sources, datasets and coverage are already visible.", "No fake GIS authoring parity."),
    m("athena", "Athena", "AIModule.tsx", ["athena"], ["athena", "ai"], ["/athena/jobs/submit", "/athena/jobs/{job_id}", "/ai/workflows/athena"], "moderate", "low", "low", "low", "low", "contextual", "support", "medium", "Real engine, intentionally underexposed in product shell.", "Keep mostly hidden until stronger result screens are ready.", "Athena appears through the shared AI surface only.", "Do not expose immature optimization flows."),
    m("hephaestus", "Hephaestus", "PlatformEngineModule.tsx / HephaestusModule.tsx", ["hephaestus"], ["hephaestus"], ["/hephaestus/jobs/submit", "/hephaestus/jobs/queue", "/hephaestus/artifacts/{filename}"], "strong", "medium", "low", "low", "medium", "n/a", "support", "high", "Artifact/detailing visibility is still ops-first.", "Promote artifact lineage and completion states only.", "Jobs and artifacts are already visible.", "No fake detailing depth."),
    m("ai", "AI", "AIModule.tsx", ["ai"], ["ai", "minerva", "athena"], ["/ai/workflows/minerva", "/ai/workflows/athena", "/minerva/jobs/submit"], "moderate", "medium", "low", "low", "medium", "contextual", "medium", "high", "AI is credible but must stay project-bound.", "Promote readiness and next-step grouping by module.", "AI already frames Minerva/Athena around real project context.", "No generic AI hype or unsupported autonomy."),
    m("urban", "Urban", "UrbanModule.tsx", ["urban"], ["urban", "gaia", "hermes"], ["/urban/context", "/urban/metrics", "/gaia/jobs/submit"], "moderate", "medium", "low", "low", "medium", "contextual", "support", "medium", "Urban context is strategic but lighter than a dedicated suite.", "Promote context layers, metrics and provenance.", "Urban context shell is already present.", "No fake GIS/city-model parity."),
    m("plugins", "Plugins", "MarketplaceModule.tsx", ["plugins", "marketplace"], ["plugins"], ["/plugins/list", "/plugins/install", "/plugins/status"], "moderate", "medium", "medium", "low", "medium", "n/a", "support", "high", "Extension layer exists but must stay sandboxed.", "Promote compatibility and runtime status only.", "Marketplace and status flows are already visible.", "Do not blur supported core flows with experimental plugins."),
]


def load_endpoint_inventory() -> dict[str, Any]:
    if not ENDPOINT_JSON_PATH.exists():
        return {"generated_at": None, "endpoints": []}
    return json.loads(ENDPOINT_JSON_PATH.read_text(encoding="utf-8"))


def load_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore").lower() if path.exists() else ""


def codex_mentions() -> dict[str, int]:
    counts = Counter()
    for path in CODEX_DIR.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        text = load_text(path)
        for item in MODULES:
            counts[item["module_id"]] += text.count(item["module_id"])
            counts[item["module_id"]] += text.count(item["name"].lower())
    return dict(counts)


def endpoint_count(item: dict[str, Any], endpoints: list[dict[str, Any]]) -> int:
    source_set = {value.lower() for value in item["sources"]}
    route_set = {value.lower() for value in item["routes"]}
    return sum(
        1
        for endpoint in endpoints
        if str(endpoint.get("source_module") or "").lower() in source_set
        or any(f"/{alias}" in str(endpoint.get("path") or "").lower() for alias in route_set)
    )


def endpoint_samples(item: dict[str, Any], endpoints: list[dict[str, Any]]) -> list[str]:
    source_set = {value.lower() for value in item["sources"]}
    route_set = {value.lower() for value in item["routes"]}
    samples: list[str] = []
    for endpoint in endpoints:
        if str(endpoint.get("source_module") or "").lower() in source_set or any(
            f"/{alias}" in str(endpoint.get("path") or "").lower() for alias in route_set
        ):
            sample = f"{endpoint.get('method')} {endpoint.get('path')}"
            if sample not in samples:
                samples.append(sample)
        if len(samples) >= 5:
            break
    return samples


def enrich_modules() -> list[dict[str, Any]]:
    endpoint_inventory = load_endpoint_inventory()
    endpoints = endpoint_inventory.get("endpoints") or []
    mentions = codex_mentions()
    registry_text = load_text(MODULE_REGISTRY_PATH)
    router_text = load_text(MODULE_ROUTER_PATH)
    records = []
    for item in MODULES:
        component_exists = any((FRONTEND_MODULES_DIR / part.strip()).exists() for part in item["component"].split(" / "))
        aliases = {item["module_id"], item["name"].lower(), *item["routes"], *item["sources"]}
        records.append(
            {
                **item,
                "endpoint_count": endpoint_count(item, endpoints),
                "sample_endpoints": endpoint_samples(item, endpoints),
                "docs_codex_mentions": mentions.get(item["module_id"], 0),
                "registry_present": any(f'"{alias}"' in registry_text for alias in aliases),
                "frontend_route_present": any(alias in router_text for alias in aliases),
                "frontend_component_present": component_exists,
            }
        )
    return records


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.rstrip() + "\n", encoding="utf-8")


def render_master_audit_md(records: list[dict[str, Any]], generated_at: str) -> str:
    lines = [
        "# Sprint 92 Master Audit",
        "",
        f"Generated at: {generated_at}",
        "",
        "## Baseline",
        "",
    ]
    lines.extend([f"- `{path}`" for path in SPRINT91_BASELINE])
    lines.extend(
        [
            "- `apps/core/module_registry.py`",
            "- `frontend/src/app/ModuleRouter.tsx`",
            "- `frontend/src/app/modulePresentation.ts`",
            "- `frontend/src/components/layout/*`",
            "- launcher and desktop runtime scripts under root/scripts/tools",
            "",
            "## Summary",
            "",
            "- Strongest current product surfaces: Vesta, Saturno, Mercurio and the shared workstation shell.",
            "- Strongest backend-but-underexposed surfaces: Vulcano, Jupiter, Netuno, Lares and the platform engines.",
            "- Local Windows workstation flow is already viable and was hardened incrementally instead of rewritten.",
            "",
            "## Module Matrix",
            "",
            "| Module | Backend | Frontend | Catalog | Inspector | Ribbon | Views | Revision/Federation | Installer | Gap | Safe next action |",
            "|---|---|---|---|---|---|---|---|---|---|---|",
        ]
    )
    for item in records:
        lines.append(
            f"| {item['name']} | {item['backend_capability_level']} | {item['frontend_exposure_level']} | {item['catalog_visibility']} | {item['inspector_edit_depth']} | {item['ribbon_maturity']} | {item['view_scale_support']} | {item['revision_federation_support']} | {item['local_installer_relevance']} | {item['competitor_gap']} | {item['safe_next_action']} |"
        )
    return "\n".join(lines)


def render_backend_gap_md(records: list[dict[str, Any]], generated_at: str) -> str:
    lines = ["# Sprint 92 Backend To UI Gap Report", "", f"Generated at: {generated_at}", ""]
    for item in records:
        lines.extend(
            [
                f"## {item['name']}",
                "",
                f"- backend_functions: {', '.join(item['contracts'])}",
                f"- current_ui_exposure: {item['current_ui_exposure']}",
                f"- missing_product_surface: {item['competitor_gap']}",
                f"- move_to_ribbon: strengthen real actions already present in {item['name']}.",
                f"- move_to_browser: group revision, resources and outputs more clearly for {item['name']}.",
                f"- move_to_inspector: surface standards, cost, recovery and identity fields where real.",
                f"- move_to_catalog: deepen only when registry-backed assets exist for {item['name']}.",
                f"- move_to_workflow_strip: make dependency on previous/published state more explicit.",
                f"- move_to_launch_surface: keep launch entry honest and project-first.",
                f"- remain_hidden: {item['keep_hidden']}",
                "",
            ]
        )
    return "\n".join(lines)


def render_crosscheck_md(records: list[dict[str, Any]], generated_at: str) -> str:
    lines = [
        "# Sprint 92 Module Canonical Crosscheck",
        "",
        f"Generated at: {generated_at}",
        "",
        "- Conversation list matches the public shell taxonomy used by the current workstation.",
        "- `apps/core/module_registry.py` remains the naming source of truth.",
        "- `docs/codex` is reference inventory, not canonical contract source.",
        "",
        "| Module | Request | Registry | Frontend route | Frontend component | docs/codex mentions | Note |",
        "|---|---|---|---|---|---|---|",
    ]
    for item in records:
        note = "real backend, still underexposed" if item["frontend_exposure_level"] == "low" else "aligned"
        lines.append(
            f"| {item['name']} | yes | {'yes' if item['registry_present'] else 'no'} | {'yes' if item['frontend_route_present'] else 'no'} | {'yes' if item['frontend_component_present'] else 'no'} | {item['docs_codex_mentions']} | {note} |"
        )
    lines.extend(
        [
            "",
            "## Naming drift",
            "",
            "- `structural -> vulcano`",
            "- `hydraulic -> netuno`",
            "- `electrical -> jupiter`",
            "- `interior -> lares`",
            "- `marketplace -> plugins`",
            "- `apollo -> apolo`",
            "",
        ]
    )
    return "\n".join(lines)


def render_competitor_md(generated_at: str) -> str:
    return "\n".join(
        [
            "# Sprint 92 Competitor Surface Comparison",
            "",
            f"Generated at: {generated_at}",
            "",
            "- Revit-like behavior: Aurion already matches the workstation shell pattern with header tabs, ribbon, browser, inspector and canvas dominance.",
            "- Edificius-like flow: Product Hub plus strong visual workspaces gives Aurion a clearer commercial/project entry than many engineering-heavy tools.",
            "- AltoQi-like specialization: Vulcano, Jupiter, Netuno and Apolo now have credible backend-backed technical shells, but need stronger discipline review packaging.",
            "- Outdoor differentiation: Flora, Topos, Naiade and Stadium give Aurion a distinctive landscape/outdoor stack.",
            "- Remaining shared gap: richer type/family depth, documentation packaging, warning boards and local desktop polish.",
            "",
        ]
    )


def render_productization_md(records: list[dict[str, Any]], generated_at: str) -> str:
    by_id = {item["module_id"]: item for item in records}
    lines = [
        "# Sprint 92 Module Productization",
        "",
        f"Generated at: {generated_at}",
        "",
        "- Shared shell move applied: inspector quick actions now use the same ribbon/workspace command path as the main ribbon.",
        "- This improves ribbon groups, inspector editability and workflow continuity without inventing backend features.",
        "",
        "| Priority | Module | Current strength | Sprint 92 move | Next safe action |",
        "|---|---|---|---|---|",
    ]
    for index, module_id in enumerate(MODULE_PRIORITY_ORDER, start=1):
        item = by_id[module_id]
        lines.append(
            f"| {index} | {item['name']} | {item['current_ui_exposure']} | Shared ribbon/palette action sync and audit-backed surfacing plan. | {item['safe_next_action']} |"
        )
    return "\n".join(lines)


def render_surfaced_md(records: list[dict[str, Any]], generated_at: str) -> str:
    lines = [
        "# Sprint 92 Backend Functions Surfaced",
        "",
        f"Generated at: {generated_at}",
        "",
        "- `frontend/src/app/workspaceCommands.ts` now centralizes workspace action behavior.",
        "- `MainPanel` and `PropertiesPanel` now share the same command path, so inspector quick actions are real and update HUD/view/edit mode consistently.",
        "- Desktop launcher now exposes a single latest readiness snapshot at `logs/desktop/desktop_launcher.latest.json`.",
        "",
        "| Module | Real backend contract | Stronger surfaced point |",
        "|---|---|---|",
    ]
    for item in records:
        surface = "inspector quick actions now control the same ribbon/HUD state as the main shell"
        if item["module_id"] in {"atlas", "chronos", "hermes", "gaia", "hephaestus"}:
            surface = "desktop/runtime readiness is easier to inspect before escalating to platform views"
        lines.append(f"| {item['name']} | `{item['contracts'][0]}` | {surface} |")
    return "\n".join(lines)


def render_local_audit_md(generated_at: str) -> str:
    return "\n".join(
        [
            "# Sprint 92 Local Installer Audit",
            "",
            f"Generated at: {generated_at}",
            "",
            "- Current start paths are already clear in code: `run_aurion.cmd`, `run_aurion_full.cmd`, `run_aurion_desktop.cmd` and `scripts/run_local_saas.ps1`.",
            "- Packaging already exists through `tools/desktop_runtime/setup_app.py` and `installer/` artifacts.",
            "- Update flow already exists through `update_aurion.cmd` and `scripts/update_aurion.ps1`.",
            "- Main gap found before this sprint: desktop launcher lacked a single latest readiness snapshot and the desktop cmd lacked operator guidance.",
            "",
        ]
    )


def render_local_hardening_md(generated_at: str) -> str:
    return "\n".join(
        [
            "# Sprint 92 Local Installer Hardening",
            "",
            f"Generated at: {generated_at}",
            "",
            "- `run_aurion_desktop.cmd` now points to update flow, operator guide and latest desktop readiness file.",
            "- `tools/desktop_runtime/launcher.py` now writes `logs/desktop/desktop_launcher.latest.json` with phase, runtime state and update context.",
            "- `tools/desktop_runtime/setup_app.py` now records launchers, update command, operator guide and desktop status path in the install manifest.",
            "- No installer rewrite, no supervisor rewrite and no licensing rewrite were introduced.",
            "",
        ]
    )


def render_local_operator_md(generated_at: str) -> str:
    return "\n".join(
        [
            "# Local Installer And Update Flow",
            "",
            f"Updated at: {generated_at}",
            "",
            "1. Start SAFE with `run_aurion.cmd`.",
            "2. Start FULL with `run_aurion_full.cmd` when deeper module coverage is required.",
            "3. Start packaged desktop with `run_aurion_desktop.cmd`.",
            "4. Inspect `logs/runtime.*.state.json` and `logs/desktop/desktop_launcher.latest.json` first when runtime readiness is unclear.",
            "5. Run `update_aurion.cmd` for the local stop/build/restart flow.",
            "6. Use `scripts/run_local_saas.ps1 -DryRun` or `python -m tools.desktop_runtime.launcher --no-window` for dry-run validation.",
            "",
        ]
    )


def render_progress_md(records: list[dict[str, Any]], generated_at: str) -> str:
    strong = [item["name"] for item in records if item["backend_capability_level"] == "strong"]
    return "\n".join(
        [
            "# Sprint 92 Progress And Next Steps",
            "",
            f"Generated at: {generated_at}",
            "",
            f"- Strong backend core preserved in: {', '.join(strong)}.",
            "- Shared shell hardening and local workstation continuation were executed without architectural restart.",
            "- Next steps remain centered on deeper browser/inspector/revision surfacing for discipline modules.",
            "",
        ]
    )


def main() -> int:
    generated_at = utc_now_iso()
    records = enrich_modules()

    write_text(REPORTS_DIR / "sprint92_master_audit.md", render_master_audit_md(records, generated_at))
    write_text(REPORTS_DIR / "sprint92_master_audit.json", json.dumps({"generated_at": generated_at, "modules": records}, ensure_ascii=False, indent=2))
    write_text(REPORTS_DIR / "sprint92_local_installer_audit.md", render_local_audit_md(generated_at))
    write_text(REPORTS_DIR / "sprint92_local_installer_hardening.md", render_local_hardening_md(generated_at))
    write_text(MANUALS_DIR / "local_installer_and_update_flow.md", render_local_operator_md(generated_at))
    write_text(REPORTS_DIR / "sprint92_backend_to_ui_gap_report.md", render_backend_gap_md(records, generated_at))
    write_text(REPORTS_DIR / "sprint92_module_canonical_crosscheck.md", render_crosscheck_md(records, generated_at))
    write_text(REPORTS_DIR / "sprint92_module_canonical_crosscheck.json", json.dumps({"generated_at": generated_at, "modules": records, "aliases": {"structural": "vulcano", "hydraulic": "netuno", "electrical": "jupiter", "interior": "lares", "marketplace": "plugins", "apollo": "apolo"}}, ensure_ascii=False, indent=2))
    write_text(REPORTS_DIR / "sprint92_competitor_surface_comparison.md", render_competitor_md(generated_at))
    write_text(REPORTS_DIR / "sprint92_module_productization.md", render_productization_md(records, generated_at))
    write_text(REPORTS_DIR / "sprint92_backend_functions_surfaced.md", render_surfaced_md(records, generated_at))
    write_text(REPORTS_DIR / "sprint92_progress_and_next_steps.md", render_progress_md(records, generated_at))

    print(json.dumps({"generated_at": generated_at, "module_count": len(records)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
