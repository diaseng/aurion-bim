from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping


ROOT = Path(__file__).resolve().parents[1]
DOCS_DIR = ROOT / "docs"
REPORTS_DIR = DOCS_DIR / "reports"
CANONICAL_OUTPUT = DOCS_DIR / "CANONICAL_MODULE_SYSTEM.json"
DRIFT_OUTPUT = DOCS_DIR / "MODULE_DRIFT_REPORT.md"
CATALOG_MANIFEST_PATH = ROOT / "catalog" / "catalog.json"
SINAPI_TABLE_PATH = ROOT / "apps" / "saturno" / "sinapi_table.json"
SINAPI_EXPANDED_TABLE_PATH = ROOT / "apps" / "saturno" / "sinapi_expanded_table.json"
SINAPI_FAMILY_MAPPING_PATH = ROOT / "apps" / "saturno" / "sinapi_family_mapping.json"
SINAPI_UNIT_RULES_PATH = ROOT / "apps" / "saturno" / "sinapi_unit_rules.json"
CSV_DOC_PATH = ROOT / "AURION_TABELA_MESTRA_MODULOS_ENDPOINTS.csv"
AUDIT_DOC_PATH = DOCS_DIR / "DISCIPLINE_FUNCTIONALITY_AUDIT.md"
FUNCTIONS_DOC_PATH = ROOT / "AURION_MODULOS_E_FUNCOES.md"
SAAS_MATRIX_DOC_PATH = DOCS_DIR / "SAAS_FUNCTIONALITY_MATRIX.md"
MASTER_DEV_DOC_PATH = DOCS_DIR / "AURION_MASTER_DEV_DOCUMENT.md"
MARKET_MATRIX_JSON_PATH = DOCS_DIR / "MODULE_FUNCTION_MATRIX_MARKET_GRADE.json"
MARKET_MATRIX_DOC_PATH = DOCS_DIR / "MODULE_FUNCTION_MATRIX_MARKET_GRADE.md"


MODULE_BLUEPRINTS: Dict[str, Dict[str, Any]] = {
    "vesta": {
        "status": "product",
        "code_paths": ["apps/vesta/engine_vesta_app.py", "apps/vesta/documentation_engine.py", "apps/vesta/massing_engine.py"],
        "dependencies": ["catalog", "core", "orchestrator", "saturno"],
        "catalog_types": ["wall", "door", "window", "slab", "roof", "stair"],
        "sinapi_applicability": True,
        "inputs": ["geometry_ref", "levels", "walls", "doors", "windows", "slabs", "roofs", "stairs"],
        "outputs": ["scene_summary", "massing", "documentation_pdf", "federation_revision"],
        "doc_aliases": ["Vesta", "Arquitetura"],
    },
    "structural": {
        "status": "product",
        "code_paths": ["apps/vulcano/engine_vulcano_app.py", "apps/core/analysis_contracts.py", "apps/core/revision_discipline_contracts.py"],
        "dependencies": ["core", "orchestrator", "saturno"],
        "catalog_types": ["beam", "column", "foundation", "slab"],
        "sinapi_applicability": True,
        "inputs": ["columns", "beams", "foundations", "loads", "revisions"],
        "outputs": ["structural_elements", "analysis_summary", "cost_estimate"],
        "doc_aliases": ["Structural", "Vulcano"],
    },
    "hydraulic": {
        "status": "product",
        "code_paths": ["apps/netuno/engine_netuno_app.py", "apps/core/revision_discipline_contracts.py", "apps/core/analysis_contracts.py"],
        "dependencies": ["core", "orchestrator", "saturno"],
        "catalog_types": ["pipe", "fitting", "sanitary", "pump"],
        "sinapi_applicability": True,
        "inputs": ["networks", "segments", "fixtures", "pumps", "revisions"],
        "outputs": ["hydraulic_network", "materials", "cost_estimate"],
        "doc_aliases": ["Hydraulic", "Netuno", "Hydros"],
    },
    "electrical": {
        "status": "product",
        "code_paths": ["apps/jupiter/engine_jupiter_app.py", "apps/core/revision_discipline_contracts.py", "apps/core/analysis_contracts.py"],
        "dependencies": ["core", "orchestrator", "saturno"],
        "catalog_types": ["outlet", "panel", "conduit", "light"],
        "sinapi_applicability": True,
        "inputs": ["points", "circuits", "conduits", "panels", "revisions"],
        "outputs": ["electrical_network", "dimensioning", "materials", "cost_estimate"],
        "doc_aliases": ["Electrical", "Jupiter", "Lumine"],
    },
    "interior": {
        "status": "product",
        "code_paths": ["apps/lares/engine_lares_app.py", "apps/core/revision_discipline_contracts.py"],
        "dependencies": ["catalog", "core", "orchestrator"],
        "catalog_types": ["furniture"],
        "sinapi_applicability": False,
        "inputs": ["furniture", "layouts", "ergonomics"],
        "outputs": ["interior_layout", "ergonomic_summary"],
        "doc_aliases": ["Interior", "Lares", "Promob"],
    },
    "topos": {
        "status": "product",
        "code_paths": ["apps/topos/engine_topos_app.py", "apps/topos/osm_provider.py", "apps/topos/terrain_provider.py", "apps/topos/environment_detection.py"],
        "dependencies": ["flora", "naiade", "core"],
        "catalog_types": [],
        "sinapi_applicability": False,
        "inputs": ["lat", "lon", "bbox", "satellite_tile", "terrain_mesh"],
        "outputs": ["osm_context", "terrain_mesh", "environment_features", "demo_metrics"],
        "doc_aliases": ["Topos"],
    },
    "flora": {
        "status": "product",
        "code_paths": ["apps/flora/engine_flora_app.py"],
        "dependencies": ["topos", "catalog"],
        "catalog_types": ["vegetation"],
        "sinapi_applicability": False,
        "inputs": ["plants", "terrain", "irrigation"],
        "outputs": ["landscape_elements", "irrigation_summary"],
        "doc_aliases": ["Flora"],
    },
    "naiade": {
        "status": "product",
        "code_paths": ["apps/naiade/engine_naiade_app.py"],
        "dependencies": ["hydraulic", "topos", "saturno"],
        "catalog_types": ["pool", "pump"],
        "sinapi_applicability": True,
        "inputs": ["water_features", "filters", "hydraulic_points"],
        "outputs": ["water_features", "pool_summary"],
        "doc_aliases": ["Naiade"],
    },
    "saturno": {
        "status": "product",
        "code_paths": ["apps/saturno/engine_saturno_app.py", "apps/saturno/mapping_engine.py", "apps/saturno/sinapi_table.json"],
        "dependencies": ["catalog", "core", "vesta"],
        "catalog_types": ["wall", "door", "window", "slab", "roof", "beam", "column", "foundation", "outlet", "panel", "conduit", "light", "pipe", "fitting", "sanitary", "pump"],
        "sinapi_applicability": True,
        "inputs": ["scene", "project_id", "family_id", "sinapi_code"],
        "outputs": ["budget_snapshot", "cost_estimate", "sinapi_bindings", "project_cost_report"],
        "doc_aliases": ["Saturno", "SINAPI"],
    },
    "catalog": {
        "status": "product",
        "code_paths": ["apps/catalog/catalog_contracts.py", "apps/catalog/catalog_registry.py", "apps/catalog/blender_pipeline.py", "catalog/catalog.json"],
        "dependencies": ["saturno", "knowledge"],
        "catalog_types": ["wall", "door", "window", "slab", "roof", "stair", "beam", "column", "foundation", "outlet", "panel", "conduit", "light", "pipe", "fitting", "sanitary", "pump", "furniture", "vegetation"],
        "sinapi_applicability": True,
        "inputs": ["catalog_item", "filters", "query", "family_id"],
        "outputs": ["catalog_items", "marketplace_items", "blender_recipes"],
        "doc_aliases": ["Catalog", "Marketplace"],
    },
    "vulcano": {
        "status": "legacy",
        "code_paths": ["apps/vulcano/engine_vulcano_app.py"],
        "dependencies": ["structural"],
        "catalog_types": ["beam", "column", "foundation"],
        "sinapi_applicability": True,
        "inputs": ["legacy_structural_requests"],
        "outputs": ["legacy_structural_payloads"],
        "doc_aliases": ["Vulcano"],
    },
    "netuno": {
        "status": "legacy",
        "code_paths": ["apps/netuno/engine_netuno_app.py"],
        "dependencies": ["hydraulic"],
        "catalog_types": ["pipe", "sanitary", "pump"],
        "sinapi_applicability": True,
        "inputs": ["legacy_hydraulic_requests"],
        "outputs": ["legacy_hydraulic_payloads"],
        "doc_aliases": ["Netuno"],
    },
    "jupiter": {
        "status": "legacy",
        "code_paths": ["apps/jupiter/engine_jupiter_app.py"],
        "dependencies": ["electrical"],
        "catalog_types": ["outlet", "panel", "conduit", "light"],
        "sinapi_applicability": True,
        "inputs": ["legacy_electrical_requests"],
        "outputs": ["legacy_electrical_payloads"],
        "doc_aliases": ["Jupiter"],
    },
    "lares": {
        "status": "legacy",
        "code_paths": ["apps/lares/engine_lares_app.py"],
        "dependencies": ["interior"],
        "catalog_types": ["furniture"],
        "sinapi_applicability": False,
        "inputs": ["legacy_interior_requests"],
        "outputs": ["legacy_interior_payloads"],
        "doc_aliases": ["Lares"],
    },
    "core": {
        "status": "platform",
        "code_paths": ["apps/core/core_app.py", "apps/core/module_registry.py", "apps/core/collaboration_contracts.py", "apps/core/coordination_contracts.py", "apps/core/review_contracts.py", "apps/core/element_contracts.py", "apps/core/revision_discipline_contracts.py"],
        "dependencies": [],
        "catalog_types": [],
        "sinapi_applicability": False,
        "inputs": ["projects", "revisions", "elements", "sessions", "locks"],
        "outputs": ["reviews", "collaboration_state", "analysis_contracts"],
        "doc_aliases": ["Core", "Projects/Federation"],
    },
    "orchestrator": {
        "status": "platform",
        "code_paths": ["apps/orchestrator/orchestrator_app.py", "apps/backend_orchestrator/app.py"],
        "dependencies": ["core", "catalog", "ifc", "knowledge", "ai"],
        "catalog_types": [],
        "sinapi_applicability": False,
        "inputs": ["engine_requests", "project_requests", "plugin_requests"],
        "outputs": ["proxied_responses", "project_registry", "health_registry"],
        "doc_aliases": ["Orchestrator", "Backend Orquestrador", "Projects/Federation"],
    },
    "ifc": {
        "status": "platform",
        "code_paths": ["apps/ifc/contracts.py", "apps/mercurio/engine_mercurio_app.py"],
        "dependencies": ["orchestrator", "vesta"],
        "catalog_types": [],
        "sinapi_applicability": False,
        "inputs": ["ifc_file", "import_id"],
        "outputs": ["manifest", "glb_proxy", "federated_revision"],
        "doc_aliases": ["IFC", "Mercurio"],
    },
    "knowledge": {
        "status": "platform",
        "code_paths": ["apps/knowledge/contracts.py", "apps/knowledge/service.py"],
        "dependencies": ["catalog", "ai"],
        "catalog_types": [],
        "sinapi_applicability": False,
        "inputs": ["query", "knowledge_presets"],
        "outputs": ["knowledge_catalog_items", "preset_responses"],
        "doc_aliases": ["Knowledge", "Minerva"],
    },
    "ai": {
        "status": "platform",
        "code_paths": ["apps/athena/engine_athena_app.py", "apps/minerva/engine_minerva_app.py", "apps/ai/materials/contracts.py"],
        "dependencies": ["knowledge", "orchestrator"],
        "catalog_types": [],
        "sinapi_applicability": False,
        "inputs": ["jobs", "review_requests", "material_prompts"],
        "outputs": ["job_results", "review_suggestions", "material_presets"],
        "doc_aliases": ["AI", "Athena", "Minerva"],
    },
    "stadium": {
        "status": "internal",
        "code_paths": ["apps/stadium/engine_stadium_app.py"],
        "dependencies": ["catalog", "orchestrator"],
        "catalog_types": [],
        "sinapi_applicability": False,
        "inputs": ["courts", "equipment", "lighting"],
        "outputs": ["sports_layouts"],
        "doc_aliases": ["Stadium"],
    },
    "apolo": {
        "status": "internal",
        "code_paths": ["apps/apolo/engine_apolo_app.py"],
        "dependencies": ["catalog", "orchestrator"],
        "catalog_types": [],
        "sinapi_applicability": False,
        "inputs": ["solar_systems", "panels", "inverters"],
        "outputs": ["generation_simulation"],
        "doc_aliases": ["Apolo"],
    },
    "athena": {
        "status": "internal",
        "code_paths": ["apps/athena/engine_athena_app.py"],
        "dependencies": ["ai", "knowledge", "orchestrator"],
        "catalog_types": [],
        "sinapi_applicability": False,
        "inputs": ["jobs", "prompts", "artifact_requests"],
        "outputs": ["job_results", "artifacts", "review_payloads"],
        "doc_aliases": ["Athena"],
    },
    "minerva": {
        "status": "internal",
        "code_paths": ["apps/minerva/engine_minerva_app.py"],
        "dependencies": ["ai", "knowledge", "orchestrator"],
        "catalog_types": [],
        "sinapi_applicability": False,
        "inputs": ["queries", "review_context", "suggestion_requests"],
        "outputs": ["suggestions", "knowledge_answers"],
        "doc_aliases": ["Minerva"],
    },
    "apollo": {
        "status": "internal",
        "code_paths": ["apps/apollo/engine_apollo_app.py"],
        "dependencies": ["catalog", "orchestrator"],
        "catalog_types": [],
        "sinapi_applicability": False,
        "inputs": ["render_jobs", "scene_exports"],
        "outputs": ["render_artifacts", "preview_payloads"],
        "doc_aliases": ["Apollo"],
    },
    "poseidon": {
        "status": "internal",
        "code_paths": ["apps/poseidon/engine_poseidon_app.py"],
        "dependencies": ["structural", "orchestrator"],
        "catalog_types": ["beam", "column", "foundation"],
        "sinapi_applicability": True,
        "inputs": ["structural_jobs", "load_cases"],
        "outputs": ["analysis_jobs", "structural_artifacts"],
        "doc_aliases": ["Poseidon"],
    },
    "hephaestus": {
        "status": "internal",
        "code_paths": ["apps/hephaestus/engine_hephaestus_app.py"],
        "dependencies": ["catalog", "orchestrator", "vesta"],
        "catalog_types": ["wall", "slab", "roof", "beam", "column"],
        "sinapi_applicability": True,
        "inputs": ["constructive_jobs", "assemblies", "fabrication_requests"],
        "outputs": ["constructive_payloads", "fabrication_artifacts"],
        "doc_aliases": ["Hephaestus"],
    },
}


ROUTE_PATTERN = re.compile(
    r"@(?:app|router)\.(?:get|post|put|delete|patch|api_route)\(([^)]*)\)",
    flags=re.MULTILINE,
)
PATH_PATTERN = re.compile(r'["\']([^"\']+)["\']')
DEF_PATTERN = re.compile(r"^def\s+([A-Za-z0-9_]+)\(", flags=re.MULTILINE)
ASYNC_DEF_PATTERN = re.compile(r"^async\s+def\s+([A-Za-z0-9_]+)\(", flags=re.MULTILINE)
ENDPOINT_TOKEN_PATTERN = re.compile(r"/[A-Za-z0-9_./{}:-]+")


def _ts() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return ""


def _extract_routes(path: Path, module_name: str) -> List[str]:
    text = _read_text(path)
    routes: List[str] = []
    for match in ROUTE_PATTERN.finditer(text):
        block = match.group(1)
        for path_match in PATH_PATTERN.finditer(block):
            raw = path_match.group(1).strip()
            if not raw.startswith("/"):
                continue
            normalized = raw.replace("{ENGINE_NAME}", module_name).replace("f/", "/")
            if normalized.startswith("/{ENGINE_NAME}"):
                normalized = normalized.replace("/{ENGINE_NAME}", f"/{module_name}")
            if normalized not in routes:
                routes.append(normalized)
    return routes


def _extract_functions(path: Path) -> List[str]:
    text = _read_text(path)
    functions = [*DEF_PATTERN.findall(text), *ASYNC_DEF_PATTERN.findall(text)]
    return sorted({name for name in functions if not name.startswith("_")})


def _load_documented_endpoints() -> Dict[str, List[str]]:
    documented: Dict[str, List[str]] = {name: [] for name in MODULE_BLUEPRINTS}

    if CSV_DOC_PATH.exists():
        with CSV_DOC_PATH.open("r", encoding="utf-8", errors="ignore", newline="") as handle:
            reader = csv.reader(handle)
            next(reader, None)
            for row in reader:
                if len(row) < 3:
                    continue
                module_label = str(row[0] or "").strip().lower()
                endpoint = str(row[2] or "").strip()
                if not endpoint.startswith(("/", "GET /", "POST /", "PUT /", "DELETE /", "PATCH /")):
                    continue
                normalized_endpoint = re.sub(r"^(GET|POST|PUT|DELETE|PATCH)\s+", "", endpoint)
                for module_name, blueprint in MODULE_BLUEPRINTS.items():
                    aliases = [module_name, *[str(alias).lower() for alias in blueprint.get("doc_aliases", [])]]
                    if any(alias and alias in module_label for alias in aliases):
                        documented[module_name].append(normalized_endpoint)

    if MARKET_MATRIX_JSON_PATH.exists():
        matrix_payload = _load_json(MARKET_MATRIX_JSON_PATH, default={})
        matrix_modules = matrix_payload.get("modules") if isinstance(matrix_payload.get("modules"), Mapping) else {}
        for module_name, entries in matrix_modules.items():
            if module_name not in documented or not isinstance(entries, list):
                continue
            for entry in entries:
                if not isinstance(entry, Mapping):
                    continue
                for endpoint in entry.get("endpoints") or []:
                    normalized = str(endpoint or "").strip()
                    if normalized.startswith("/"):
                        documented[module_name].append(normalized)

    combined_docs = "\n".join(
        [
            _read_text(AUDIT_DOC_PATH),
            _read_text(SAAS_MATRIX_DOC_PATH),
            _read_text(MASTER_DEV_DOC_PATH),
            _read_text(MARKET_MATRIX_DOC_PATH),
        ]
    )

    for module_name, blueprint in MODULE_BLUEPRINTS.items():
        aliases = [module_name, *[str(alias) for alias in blueprint.get("doc_aliases", [])]]
        if not any(alias.lower() in combined_docs.lower() for alias in aliases):
            continue
        for token in ENDPOINT_TOKEN_PATTERN.findall(combined_docs):
            normalized = token.strip().rstrip(".,);")
            if not normalized.startswith("/"):
                continue
            if any(
                normalized.startswith(prefix)
                for prefix in (
                    f"/{module_name}",
                    "/projects/",
                    "/catalog/",
                    "/system/",
                    "/engine/",
                    "/simulation/",
                    "/legal/",
                    "/plugins/",
                )
            ):
                documented[module_name].append(normalized)

    return {
        module_name: sorted({endpoint for endpoint in endpoints if endpoint})
        for module_name, endpoints in documented.items()
    }


def _catalog_metrics() -> Dict[str, Any]:
    payload = {}
    if CATALOG_MANIFEST_PATH.exists():
        payload = _load_json(CATALOG_MANIFEST_PATH, default={})
    items = payload.get("items") if isinstance(payload, Mapping) else []
    if not isinstance(items, list):
        items = []
    counts_by_category = Counter(str(item.get("category") or "unknown") for item in items if isinstance(item, Mapping))
    counts_by_discipline = Counter(str(item.get("discipline") or "unknown") for item in items if isinstance(item, Mapping))
    return {
        "generated_at": _ts(),
        "path": str(CATALOG_MANIFEST_PATH),
        "exists": CATALOG_MANIFEST_PATH.exists(),
        "count": len(items),
        "counts_by_category": dict(counts_by_category),
        "counts_by_discipline": dict(counts_by_discipline),
        "sinapi_bound_count": sum(1 for item in items if isinstance(item, Mapping) and item.get("sinapi_code")),
        "placeholder_count": sum(1 for item in items if isinstance(item, Mapping) and item.get("placeholder")),
    }


def _sinapi_metrics(catalog_metrics: Mapping[str, Any]) -> Dict[str, Any]:
    base_entries = _load_json(SINAPI_TABLE_PATH, default={})
    expanded_entries = _load_json(SINAPI_EXPANDED_TABLE_PATH, default={})
    family_mapping_entries = _load_json(SINAPI_FAMILY_MAPPING_PATH, default={})
    unit_rules_payload = _load_json(SINAPI_UNIT_RULES_PATH, default={})
    entries = base_entries if isinstance(base_entries, Mapping) else {}
    expanded = expanded_entries if isinstance(expanded_entries, Mapping) else {}
    family_mapping = family_mapping_entries if isinstance(family_mapping_entries, Mapping) else {}
    unit_rules = unit_rules_payload.get("category_rules") if isinstance(unit_rules_payload.get("category_rules"), Mapping) else unit_rules_payload if isinstance(unit_rules_payload, Mapping) else {}
    table_count = len(entries)
    catalog_count = int(catalog_metrics.get("count") or 0)
    sinapi_bound_count = int(catalog_metrics.get("sinapi_bound_count") or 0)
    effective_families = sorted({*entries.keys(), *expanded.keys(), *family_mapping.keys()})
    return {
        "generated_at": _ts(),
        "path": str(SINAPI_TABLE_PATH),
        "exists": SINAPI_TABLE_PATH.exists(),
        "table_count": table_count,
        "expanded_table_count": len(expanded),
        "family_mapping_count": len(family_mapping),
        "unit_rules_count": len(unit_rules) if isinstance(unit_rules, Mapping) else 0,
        "effective_family_count": len(effective_families),
        "bound_catalog_items": sinapi_bound_count,
        "catalog_binding_ratio": round(float(sinapi_bound_count) / max(1, catalog_count), 4),
        "sample_families": effective_families[:12],
    }


def _load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return deepcopy(default)
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return deepcopy(default)


def generate_system_report() -> Dict[str, Any]:
    documented_endpoints = _load_documented_endpoints()
    canonical: Dict[str, Dict[str, Any]] = {}
    drift_rows: List[Dict[str, Any]] = []
    total_code_endpoints = 0
    total_doc_hits = 0

    for module_name, blueprint in MODULE_BLUEPRINTS.items():
        resolved_paths = [ROOT / relative for relative in blueprint.get("code_paths", [])]
        code_paths = [str(path.relative_to(ROOT)).replace("\\", "/") for path in resolved_paths if path.exists()]
        endpoints: List[str] = []
        functions: List[str] = []
        for path in resolved_paths:
            if path.suffix == ".json":
                continue
            endpoints.extend(_extract_routes(path, module_name))
            functions.extend(_extract_functions(path))
        unique_endpoints = sorted(set(endpoints))
        unique_functions = sorted(set(functions))
        docs_for_module = documented_endpoints.get(module_name, [])
        undocumented = sorted(endpoint for endpoint in unique_endpoints if endpoint not in docs_for_module)
        doc_only = sorted(endpoint for endpoint in docs_for_module if endpoint not in unique_endpoints)
        total_code_endpoints += len(unique_endpoints)
        total_doc_hits += len(unique_endpoints) - len(undocumented)

        canonical[module_name] = {
            "status": blueprint["status"],
            "code_paths": code_paths,
            "endpoints": unique_endpoints,
            "functions": unique_functions,
            "inputs": list(blueprint.get("inputs", [])),
            "outputs": list(blueprint.get("outputs", [])),
            "dependencies": list(blueprint.get("dependencies", [])),
            "catalog_types": list(blueprint.get("catalog_types", [])),
            "sinapi_applicability": bool(blueprint.get("sinapi_applicability", False)),
        }
        drift_rows.append(
            {
                "module_name": module_name,
                "status": blueprint["status"],
                "code_endpoint_count": len(unique_endpoints),
                "documented_endpoint_count": len(docs_for_module),
                "undocumented_endpoints": undocumented,
                "doc_only_endpoints": doc_only,
                "missing_functions": [],
            }
        )

    catalog_metrics = _catalog_metrics()
    sinapi_metrics = _sinapi_metrics(catalog_metrics)
    endpoint_metrics = {
        "generated_at": _ts(),
        "code_endpoint_count": total_code_endpoints,
        "documented_endpoint_count": total_doc_hits,
        "coverage_ratio": round(float(total_doc_hits) / max(1, total_code_endpoints), 4),
    }

    result = {
        "generated_at": _ts(),
        "canonical_modules": canonical,
        "drift_rows": drift_rows,
        "catalog_metrics": catalog_metrics,
        "sinapi_metrics": sinapi_metrics,
        "endpoint_metrics": endpoint_metrics,
    }
    return result


def _write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")


def _write_markdown(path: Path, report: Mapping[str, Any]) -> None:
    canonical = report["canonical_modules"]
    drift_rows = report["drift_rows"]
    endpoint_metrics = report["endpoint_metrics"]
    lines = [
        "# Module Drift Report",
        "",
        f"Generated at: `{report['generated_at']}`",
        "",
        "## Summary",
        "",
        f"- code endpoint count: `{endpoint_metrics['code_endpoint_count']}`",
        f"- documented endpoint count: `{endpoint_metrics['documented_endpoint_count']}`",
        f"- coverage ratio: `{endpoint_metrics['coverage_ratio']}`",
        "- note: `AURION_MODULOS_E_FUNCOES.md` remains heuristic and low-trust, so endpoint coverage is scored from generated/maintained docs instead.",
        "",
        "## Modules",
        "",
    ]
    for row in drift_rows:
        module_name = row["module_name"]
        lines.append(f"### {module_name}")
        lines.append("")
        lines.append(f"- status: `{row['status']}`")
        lines.append(f"- code paths: `{', '.join(canonical[module_name]['code_paths'])}`")
        lines.append(f"- code endpoints: `{row['code_endpoint_count']}`")
        lines.append(f"- documented endpoints: `{row['documented_endpoint_count']}`")
        lines.append(f"- undocumented endpoints: `{len(row['undocumented_endpoints'])}`")
        for endpoint in row["undocumented_endpoints"][:10]:
            lines.append(f"  - `{endpoint}`")
        lines.append(f"- doc-only endpoints: `{len(row['doc_only_endpoints'])}`")
        for endpoint in row["doc_only_endpoints"][:10]:
            lines.append(f"  - `{endpoint}`")
        lines.append("")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _write_reports(report: Mapping[str, Any]) -> None:
    _write_json(CANONICAL_OUTPUT, report["canonical_modules"])
    _write_markdown(DRIFT_OUTPUT, report)
    _write_json(REPORTS_DIR / "modules_report.json", report)
    _write_json(REPORTS_DIR / "catalog_coverage.json", report["catalog_metrics"])
    _write_json(REPORTS_DIR / "sinapi_coverage.json", report["sinapi_metrics"])
    _write_json(REPORTS_DIR / "endpoint_coverage.json", report["endpoint_metrics"])
    summary_lines = [
        "# System Report Summary",
        "",
        f"Generated at: `{report['generated_at']}`",
        "",
        f"- canonical modules: `{len(report['canonical_modules'])}`",
        f"- catalog items: `{report['catalog_metrics']['count']}`",
        f"- SINAPI table entries: `{report['sinapi_metrics']['table_count']}`",
        f"- SINAPI effective families: `{report['sinapi_metrics']['effective_family_count']}`",
        f"- endpoint coverage ratio: `{report['endpoint_metrics']['coverage_ratio']}`",
    ]
    (REPORTS_DIR / "system_report_summary.md").write_text("\n".join(summary_lines) + "\n", encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    return argparse.ArgumentParser(description="Generate canonical module and coverage reports for Aurion BIM.")


def main(argv: Iterable[str] | None = None) -> int:
    build_parser().parse_args(list(argv) if argv is not None else None)
    report = generate_system_report()
    _write_reports(report)
    print(json.dumps(report["endpoint_metrics"], indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
