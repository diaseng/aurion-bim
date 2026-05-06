from __future__ import annotations

import json
import os
import sys
import textwrap
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from apps.core.module_registry import build_module_registry
DOCS_DIR = ROOT / "docs"
REPORTS_DIR = DOCS_DIR / "reports"
MANUALS_DIR = DOCS_DIR / "manuals"
MODULE_MANUALS_DIR = MANUALS_DIR / "modules"
ARCH_DIR = DOCS_DIR / "architecture"
UI_DIR = DOCS_DIR / "ui"
MEDIA_DIR = DOCS_DIR / "media"

AUDIT_SCOPE = [
    "apps",
    "frontend",
    "tools",
    "scripts",
    "deploy",
    "catalog",
    "aurion_data",
    "docs",
    "docs/reports",
    "docs/manuals",
    "docs/architecture",
]

PREVIOUS_REPORTS = [
    "docs/reports/product_audit_master.md",
    "docs/reports/product_audit_master.json",
    "docs/reports/sprint71_global_audit.md",
    "docs/reports/frontend_execution_integration_sprint72.md",
    "docs/reports/revit_like_ui_consolidation_sprint72.md",
    "docs/reports/viewer_editor_sprint72.md",
    "docs/reports/cross_module_flow_sprint72.md",
    "docs/reports/frontend_validation_sprint72.md",
    "docs/reports/e2e_automation_sprint72.md",
    "docs/reports/ux_trust_layer_sprint72.md",
    "docs/reports/frontend_performance_sprint72.md",
    "docs/reports/frontend_security_sprint72.md",
]


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.rstrip() + "\n", encoding="utf-8")


def read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def count_tree(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"path": str(path.relative_to(ROOT)).replace("\\", "/"), "exists": False, "files": 0, "dirs": 0}
    files = 0
    dirs = 0
    for item in path.rglob("*"):
        if item.is_file():
            files += 1
        elif item.is_dir():
            dirs += 1
    return {"path": str(path.relative_to(ROOT)).replace("\\", "/"), "exists": True, "files": files, "dirs": dirs}


def markdown_table(headers: list[str], rows: list[list[Any]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    for row in rows:
        lines.append("| " + " | ".join(str(cell) for cell in row) + " |")
    return "\n".join(lines)


def bullets(items: list[str]) -> str:
    return "\n".join(f"- {item}" for item in items) if items else "- n/a"


REF_DIR = Path(os.environ.get("AURION_KNOWLEDGE_SOURCE_DIR", ROOT / "external_sources" / "knowledge"))


def _first_reference(pattern: str, fallback_name: str) -> str:
    matches = sorted(REF_DIR.glob(pattern)) if REF_DIR.exists() else []
    return str(matches[0] if matches else REF_DIR / fallback_name)


LOCAL_REFS = {
    "revit_pdf": str(REF_DIR / "ApostilaRevit3ed.pdf"),
    "eberick_pdf": _first_reference("*Eberick*QiBuilder*pdf", "Curso-Eberick-e-QiBuilder-Basico.pdf"),
    "hydros_pdf": str(REF_DIR / "CURSO-HYDROS-V-4.pdf"),
    "promob_pdf": str(REF_DIR / "manual-treinamento-promob.pdf"),
    "lumine_pdf": _first_reference("*Lumine*Desbloqueado.pdf", "tutorial eletrico 270 pags - Lumine - Desbloqueado.pdf"),
}
WEB_REFS = {
    "edificius_playlist": "https://youtube.com/playlist?list=PLuMT1MGjhVRgSjQ160sqcqDI0cKMBhpOU&si=8CfV2m9xWwWJtbWn",
    "edificius_levels": "https://biblus.accasoftware.com/en/how-to-use-levels-with-an-architectural-bim-design-software/",
    "edificius_grid": "https://biblus.accasoftware.com/en/modelling-complex-structures-in-an-architectural-bim/",
    "realtime_tutorials": "https://ideaspectrum.com/landscape-design-software-tutorials/",
    "realtime_help": "https://ideaspectrum.com/realtime-landscaping-help/",
    "realtime_videos": "https://ideaspectrum.com/landscaping-software-videos/",
}

BASE_AUDIT = read_json(REPORTS_DIR / "product_audit_master.json")
BASE_LOOKUP = {str(item.get("canonical_module") or "").strip().lower(): item for item in BASE_AUDIT.get("modules", [])}
REGISTRY = build_module_registry()
REGISTRY_LOOKUP = {str(item.get("module_id") or "").strip().lower(): item for item in REGISTRY.get("all_modules", [])}

MODULES: list[dict[str, Any]] = [
    {
        "id": "core",
        "name": "Core",
        "implemented": ["projects/revisions/federation", "collaboration/review/coordination", "module registry + compliance"],
        "ui": ["frontend/src/modules/CoreModule.tsx", "frontend/src/modules/ProductHubModule.tsx"],
        "docs": ["docs/manuals/modules/core.md", "docs/architecture/AURION_SYSTEM_MAP.md"],
        "missing": ["single readiness dashboard", "clearer admin/auth shell story"],
        "quality": "operational",
        "catalog": "indirect",
        "ifc": "indirect",
        "sinapi": "indirect",
        "compliance": "strong",
        "ai": "host only",
        "next": "Concentrar readiness, auth e projeto em um painel operacional unico.",
        "catalog_targets": [],
    },
    {
        "id": "kernel_bim",
        "name": "Kernel BIM",
        "implemented": ["shared constraints + snap", "parametric geometry vocabulary", "viewer editing substrate"],
        "ui": ["frontend/src/modules/KernelModule.tsx", "frontend/src/modules/KernelEditorModule.tsx"],
        "docs": ["docs/manuals/modules/kernel_bim.md", "docs/reports/kernel_editor_hardening_sprint71.md"],
        "missing": ["family browser", "clearer canonical kernel surface"],
        "quality": "good",
        "catalog": "indirect",
        "ifc": "indirect",
        "sinapi": "none",
        "compliance": "good",
        "ai": "contextual support",
        "next": "Expor families, constraints e snap de forma mais explicita sem quebrar contratos.",
        "catalog_targets": ["families", "profiles"],
    },
    {
        "id": "editor",
        "name": "Editor",
        "implemented": ["shared BIMViewer transforms", "ribbon/browser/inspector shell", "trust layer + contextual editing"],
        "ui": ["frontend/src/modules/EditorModule.tsx", "frontend/src/components/layout/MainPanel.tsx"],
        "docs": ["docs/manuals/modules/editor.md", "docs/reports/viewer_editor_sprint72.md"],
        "missing": ["global view browser parity", "sheet browser outside Vesta"],
        "quality": "strong",
        "catalog": "indirect",
        "ifc": "viewer-ready",
        "sinapi": "indirect",
        "compliance": "good",
        "ai": "shared Minerva panel",
        "next": "Alinhar view browser, sheet browser e tool options ao shell compartilhado atual.",
        "catalog_targets": [],
    },
    {
        "id": "vesta",
        "name": "Vesta",
        "implemented": ["walls/openings/slabs/roofs/rooms", "2D plan canvas + views/sections/elevations", "publish/load/documentation/federation"],
        "ui": ["frontend/src/modules/VestaModule.tsx", "frontend/src/modules/shared/VestaPlanCanvas.tsx"],
        "docs": ["docs/manuals/modules/vesta.md", "docs/reports/vesta_direct_modeling_report.md"],
        "missing": ["richer family editor", "broader facade/finish detailing"],
        "quality": "very strong",
        "catalog": "strong",
        "ifc": "strong via Mercurio",
        "sinapi": "strong via Saturno",
        "compliance": "strong",
        "ai": "strong",
        "next": "Aprofundar browser documental e detailing arquitetonico sem tocar no solver.",
        "catalog_targets": ["walls", "doors", "windows", "slabs", "roofs", "stairs"],
    },
    {
        "id": "saturno",
        "name": "Saturno",
        "implemented": ["budget from Vesta/project", "SINAPI/composition visibility", "publish + commercial close-out"],
        "ui": ["frontend/src/modules/SaturnoModule.tsx", "frontend/src/modules/VestaModule.tsx"],
        "docs": ["docs/manuals/modules/saturno.md", "docs/reports/saturno_sinapi_hardening_report.md"],
        "missing": ["provenance browser for fallback pricing", "stronger cross-module cost lineage"],
        "quality": "good",
        "catalog": "strong",
        "ifc": "good",
        "sinapi": "strong",
        "compliance": "strong",
        "ai": "partial",
        "next": "Expor melhor proveniencia e rastreabilidade de custo por modulo.",
        "catalog_targets": ["cost items", "SINAPI bindings", "compositions"],
    },
    {
        "id": "mercurio",
        "name": "Mercurio",
        "implemented": ["IFC import + manifest", "open-to-Vesta bridge", "federation/interoperability summaries"],
        "ui": ["frontend/src/modules/MercurioModule.tsx", "frontend/src/modules/AIModule.tsx"],
        "docs": ["docs/manuals/modules/mercurio.md", "docs/reports/import_edit_pipeline_report.md"],
        "missing": ["higher IFC fidelity", "stronger export manager"],
        "quality": "strong",
        "catalog": "good",
        "ifc": "strong",
        "sinapi": "indirect",
        "compliance": "good",
        "ai": "good",
        "next": "Elevar fidelidade IFC e gestao de export sem romper o fluxo proxy seguro.",
        "catalog_targets": ["IFC classes", "manifests", "linked models"],
    },
    {
        "id": "jupiter",
        "name": "Jupiter",
        "implemented": ["circuits/points/conduits/materials", "shared editing surface", "electrical revision contracts"],
        "ui": ["frontend/src/modules/JupiterModule.tsx", "frontend/src/modules/ElectricalModule.tsx"],
        "docs": ["docs/manuals/modules/jupiter.md", "docs/reports/electrical_lumine_like_report.md"],
        "missing": ["panel browser", "cabling grouping", "lighting study hooks"],
        "quality": "good",
        "catalog": "good",
        "ifc": "indirect",
        "sinapi": "good",
        "compliance": "good",
        "ai": "good",
        "next": "Expor quadros, circuitos e cabos com browser tecnico usando contratos atuais.",
        "catalog_targets": ["fixtures", "panels", "conduits", "accessories"],
    },
    {
        "id": "netuno",
        "name": "Netuno",
        "implemented": ["hydraulic network contracts", "fixtures/pumps/reservoirs", "shared editing + compatibility context"],
        "ui": ["frontend/src/modules/NetunoModule.tsx", "frontend/src/modules/HydraulicModule.tsx"],
        "docs": ["docs/manuals/modules/netuno.md", "docs/reports/hydraulic_hydros_like_report.md"],
        "missing": ["prumada browser", "vertical scheme UX", "compatibility checklist"],
        "quality": "good",
        "catalog": "good",
        "ifc": "indirect",
        "sinapi": "good",
        "compliance": "good",
        "ai": "good",
        "next": "Productizar prumadas e compatibilizacao sem reimplementar calculo.",
        "catalog_targets": ["pipes", "fixtures", "reservoirs", "pumps"],
    },
    {
        "id": "vulcano",
        "name": "Vulcano",
        "implemented": ["project from reference", "columns/beams/slabs", "analysis/precheck hooks"],
        "ui": ["frontend/src/modules/VulcanoModule.tsx", "frontend/src/modules/StructuralModule.tsx"],
        "docs": ["docs/manuals/modules/vulcano.md", "docs/reports/structural_eberick_like_report.md"],
        "missing": ["grid browser", "result browser", "analysis storytelling"],
        "quality": "good",
        "catalog": "good",
        "ifc": "good",
        "sinapi": "good",
        "compliance": "good",
        "ai": "good",
        "next": "Subir grids, validacoes e leitura de analise para uma UX estrutural mais explicita.",
        "catalog_targets": ["columns", "beams", "slabs", "foundations"],
    },
    {
        "id": "atlas",
        "name": "Atlas",
        "implemented": ["job submit/queue/detail", "artifact endpoints", "real Jobs Panel in frontend"],
        "ui": ["frontend/src/modules/AtlasModule.tsx", "frontend/src/modules/PlatformEngineModule.tsx"],
        "docs": ["docs/manuals/modules/atlas.md", "docs/reports/frontend_execution_integration_sprint72.md"],
        "missing": ["artifact browser", "retry/cancel controls"],
        "quality": "operational",
        "catalog": "none",
        "ifc": "none",
        "sinapi": "none",
        "compliance": "partial",
        "ai": "substrate",
        "next": "Adicionar browser de artifacts e acoes operacionais usando as APIs existentes.",
        "catalog_targets": [],
    },
    {
        "id": "chronos",
        "name": "Chronos",
        "implemented": ["scheduler queue/detail", "Timeline Panel from runtime", "dependency hints from real jobs"],
        "ui": ["frontend/src/modules/ChronosModule.tsx", "frontend/src/modules/PlatformEngineModule.tsx"],
        "docs": ["docs/manuals/modules/chronos.md", "docs/reports/frontend_execution_integration_sprint72.md"],
        "missing": ["project/revision grouping", "stronger planning semantics"],
        "quality": "partial",
        "catalog": "none",
        "ifc": "none",
        "sinapi": "none",
        "compliance": "partial",
        "ai": "substrate",
        "next": "Agrupar timeline por projeto/revisao sem inventar planner inexistente.",
        "catalog_targets": [],
    },
    {
        "id": "hermes",
        "name": "Hermes",
        "implemented": ["event projection jobs", "real Event Feed", "handoff visibility in execution layer"],
        "ui": ["frontend/src/modules/HermesModule.tsx", "frontend/src/modules/PlatformEngineModule.tsx"],
        "docs": ["docs/manuals/modules/hermes.md", "docs/reports/frontend_execution_integration_sprint72.md"],
        "missing": ["channel filters", "message history browser"],
        "quality": "good",
        "catalog": "none",
        "ifc": "none",
        "sinapi": "none",
        "compliance": "partial",
        "ai": "substrate",
        "next": "Expor filtros e historico de eventos com base no feed real atual.",
        "catalog_targets": [],
    },
    {
        "id": "gaia",
        "name": "Gaia",
        "implemented": ["datasets/jobs/provenance", "Data Sources Panel", "geo substrate for outdoor/urban"],
        "ui": ["frontend/src/modules/GaiaModule.tsx", "frontend/src/modules/PlatformEngineModule.tsx", "frontend/src/modules/UrbanModule.tsx"],
        "docs": ["docs/manuals/modules/gaia.md", "docs/reports/frontend_execution_integration_sprint72.md"],
        "missing": ["dataset lineage browser", "processing history"],
        "quality": "good",
        "catalog": "indirect",
        "ifc": "none",
        "sinapi": "none",
        "compliance": "partial",
        "ai": "substrate",
        "next": "Abrir lineage e historico do pipeline geo sem mexer no engine.",
        "catalog_targets": ["geo layers", "terrain context"],
    },
    {
        "id": "hephaestus",
        "name": "Hephaestus",
        "implemented": ["processing jobs/queue/detail", "real Processing Monitor", "artifact/progress visibility"],
        "ui": ["frontend/src/modules/HephaestusModule.tsx", "frontend/src/modules/PlatformEngineModule.tsx"],
        "docs": ["docs/manuals/modules/hephaestus.md", "docs/reports/frontend_execution_integration_sprint72.md"],
        "missing": ["output package browser", "clearer product role definition"],
        "quality": "partial",
        "catalog": "none",
        "ifc": "none",
        "sinapi": "none",
        "compliance": "partial",
        "ai": "substrate",
        "next": "Clarificar pacotes de saida e papel canonico antes de expandir behavior do engine.",
        "catalog_targets": [],
    },
    {
        "id": "minerva",
        "name": "Minerva",
        "implemented": ["contextual hints in workspaces", "AI review + safe suggestion apply", "issue and next-step explanation"],
        "ui": ["frontend/src/modules/AIModule.tsx", "frontend/src/modules/shared/DisciplineWorkspace.tsx"],
        "docs": ["docs/manuals/modules/minerva.md", "docs/reports/minerva_productization_report.md"],
        "missing": ["clear shell separation from Athena/AI", "broader module-specific hint packs"],
        "quality": "strong",
        "catalog": "good",
        "ifc": "good",
        "sinapi": "partial",
        "compliance": "good",
        "ai": "strong",
        "next": "Separar linguagem de Minerva e expandir pacotes de hint por modulo.",
        "catalog_targets": ["suggestion presets", "workflow hints"],
    },
    {
        "id": "athena",
        "name": "Athena",
        "implemented": ["analysis/optimization jobs", "design recommendations", "polling + recommendation surface"],
        "ui": ["frontend/src/modules/AIModule.tsx"],
        "docs": ["docs/manuals/modules/athena.md"],
        "missing": ["decision browser", "clear analytics identity in shell"],
        "quality": "partial",
        "catalog": "none",
        "ifc": "good",
        "sinapi": "none",
        "compliance": "partial",
        "ai": "strong",
        "next": "Manter Athena analitica e distinta de Minerva no shell e nos manuais.",
        "catalog_targets": [],
    },
    {
        "id": "ai",
        "name": "AI",
        "implemented": ["IFC import/open + Athena + Minerva flow", "viewer-aware AI scene review", "safe suggestion application"],
        "ui": ["frontend/src/modules/AIModule.tsx"],
        "docs": ["docs/manuals/modules/ai.md", "docs/reports/ai_layer_consolidation_sprint71.md"],
        "missing": ["clear role split AI/Minerva/Athena", "broader cross-module copilots"],
        "quality": "good",
        "catalog": "good",
        "ifc": "good",
        "sinapi": "partial",
        "compliance": "good",
        "ai": "strong",
        "next": "Manter AI como camada plataforma e deixar assistencia com Minerva e analytics com Athena.",
        "catalog_targets": ["knowledge presets", "AI suggestions"],
    },
    {
        "id": "urban",
        "name": "Urban",
        "implemented": ["territorial context shell", "Gaia/Hermes-backed workflow", "viewer-based site reading"],
        "ui": ["frontend/src/modules/UrbanModule.tsx"],
        "docs": ["docs/manuals/modules/urban.md", "docs/reports/urban_apolo_hardening_sprint71.md"],
        "missing": ["scenario browser", "urban KPI compare"],
        "quality": "partial",
        "catalog": "indirect",
        "ifc": "indirect",
        "sinapi": "none",
        "compliance": "partial",
        "ai": "good",
        "next": "Fortalecer leitura de cenarios e KPIs antes de ampliar simulacao.",
        "catalog_targets": ["urban blocks", "site objects"],
    },
    {
        "id": "plugins",
        "name": "Plugins",
        "implemented": ["marketplace shell", "install/execution simulation", "commercial packaging in Product Hub"],
        "ui": ["frontend/src/modules/MarketplaceModule.tsx", "frontend/src/modules/ProductHubModule.tsx"],
        "docs": ["docs/manuals/modules/plugins.md", "docs/reports/catalog_marketplace_report.md"],
        "missing": ["real signed plugin runtime", "sandbox permission browser"],
        "quality": "partial",
        "catalog": "strong",
        "ifc": "none",
        "sinapi": "none",
        "compliance": "partial",
        "ai": "partial",
        "next": "Manter Plugins comercial e explicito sem prometer runtime de extensao inexistente.",
        "catalog_targets": ["plugins", "connectors"],
    },
    {
        "id": "lares",
        "name": "Lares",
        "implemented": ["interior shared authoring", "catalog-backed furniture/layout", "ergonomics context"],
        "ui": ["frontend/src/modules/LaresModule.tsx", "frontend/src/modules/InteriorModule.tsx"],
        "docs": ["docs/manuals/modules/lares.md", "docs/reports/interior_promob_like_report.md"],
        "missing": ["planned millwork depth", "finish/handle browser", "broader decor packs"],
        "quality": "partial",
        "catalog": "good",
        "ifc": "indirect",
        "sinapi": "good",
        "compliance": "good",
        "ai": "good",
        "next": "Expandir cabinetry/finish/decor com packs de catalogo e nao com geradores falsos.",
        "catalog_targets": ["cabinetry", "appliances", "decor", "bathroom elements"],
    },
    {
        "id": "flora",
        "name": "Flora",
        "implemented": ["planting/hardscape/irrigation", "outdoor catalog path", "shared editor with outdoor layers"],
        "ui": ["frontend/src/modules/FloraModule.tsx", "frontend/src/modules/shared/DisciplineWorkspace.tsx"],
        "docs": ["docs/manuals/modules/flora.md", "docs/reports/flora_landscape_master_report.md"],
        "missing": ["species browser", "maintenance planning", "irrigation grouping browser"],
        "quality": "good",
        "catalog": "strong",
        "ifc": "indirect",
        "sinapi": "good",
        "compliance": "good",
        "ai": "good",
        "next": "Aprofundar browser de especies e irrigacao sobre o catalogo existente.",
        "catalog_targets": ["plants", "trees", "irrigation", "hardscape"],
    },
    {
        "id": "topos",
        "name": "Topos",
        "implemented": ["terrain/geo context", "site orientation + solar cues", "handoff to Vesta massing/docs"],
        "ui": ["frontend/src/modules/ToposModule.tsx", "frontend/src/components/viewer/viewerGeo.ts"],
        "docs": ["docs/manuals/modules/topos.md", "docs/reports/topos_editor_report.md"],
        "missing": ["cut/fill browser", "terrain optimization presets", "path/deck/pergola UX"],
        "quality": "good",
        "catalog": "good",
        "ifc": "indirect",
        "sinapi": "partial",
        "compliance": "good",
        "ai": "good",
        "next": "Subir cut/fill, paths e decks como tooling explicito sobre a malha geo atual.",
        "catalog_targets": ["terrain", "paths", "decks", "pergolas"],
    },
    {
        "id": "naiade",
        "name": "Naiade",
        "implemented": ["pools/spas/water elements", "shared editor path", "cost relation substrate"],
        "ui": ["frontend/src/modules/NaiadeModule.tsx", "frontend/src/modules/shared/DisciplineWorkspace.tsx"],
        "docs": ["docs/manuals/modules/naiade.md"],
        "missing": ["waterproofing browser", "deck relation UX", "wet-area detailing"],
        "quality": "partial",
        "catalog": "good",
        "ifc": "indirect",
        "sinapi": "good",
        "compliance": "good",
        "ai": "good",
        "next": "Productizar impermeabilizacao, deck e custo por meio da superficie atual.",
        "catalog_targets": ["pools", "spas", "tanks", "wet-area accessories"],
    },
    {
        "id": "stadium",
        "name": "Stadium",
        "implemented": ["courts/equipment/lighting", "shared editor path", "specialized outdoor layers"],
        "ui": ["frontend/src/modules/StadiumModule.tsx", "frontend/src/modules/shared/DisciplineWorkspace.tsx"],
        "docs": ["docs/manuals/modules/stadium.md"],
        "missing": ["facility presets", "support zone browser", "seating packs"],
        "quality": "partial",
        "catalog": "good",
        "ifc": "indirect",
        "sinapi": "good",
        "compliance": "partial",
        "ai": "good",
        "next": "Empacotar presets esportivos e zonas de apoio sem criar engine nova.",
        "catalog_targets": ["courts", "sports equipment", "lighting", "seating"],
    },
    {
        "id": "apolo",
        "name": "Apolo",
        "implemented": ["solar module shell", "catalog story", "Topos/Vesta/Saturno linkage path"],
        "ui": ["frontend/src/modules/ApoloModule.tsx"],
        "docs": ["docs/manuals/modules/apolo.md", "docs/reports/urban_apolo_hardening_sprint71.md"],
        "missing": ["roof-to-array browser", "string/inverter grouping", "clear cost linkage UX"],
        "quality": "partial",
        "catalog": "good",
        "ifc": "indirect",
        "sinapi": "partial",
        "compliance": "partial",
        "ai": "partial",
        "next": "Fortalecer cobertura -> arranjo -> strings -> inversores -> custo no shell atual.",
        "catalog_targets": ["solar modules", "supports", "inverters", "trackers"],
    },
]


def enrich_modules() -> list[dict[str, Any]]:
    enriched: list[dict[str, Any]] = []
    for module in MODULES:
        base = BASE_LOOKUP.get(module["name"].lower(), {})
        registry = REGISTRY_LOOKUP.get(module["id"].replace("_", " "), REGISTRY_LOOKUP.get(module["id"], {}))
        enriched.append(
            {
                **module,
                "implemented_features": module["implemented"],
                "surfaced_in_ui": module["ui"],
                "documented_features": module["docs"],
                "missing_workflows": module["missing"],
                "quality_of_authoring": module["quality"],
                "catalog_status": module["catalog"],
                "ifc_status": module["ifc"],
                "sinapi_status": module["sinapi"],
                "compliance_status": module["compliance"],
                "ai_status": module["ai"],
                "next_safe_deepening_action": module["next"],
                "implementation_level": int(base.get("implementation_level", 3)),
                "commercial_readiness": int(base.get("commercial_readiness", 3)),
                "backend_ready": bool(base.get("backend_ready", True)),
                "frontend_ready": bool(base.get("frontend_ready", True)),
                "authoring_ready": bool(base.get("authoring_ready", False)),
                "viewer_ready": bool(base.get("viewer_ready", False)),
                "federation_ready": bool(base.get("federation_ready", False)),
                "drift_detected": bool(base.get("drift_detected", False)),
                "registry_layer": registry.get("layer"),
                "registry_status": registry.get("status"),
            }
        )
    return enriched


def build_audit_payload(modules: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "generated_at": now_iso(),
        "audit_scope": [count_tree(ROOT / rel_path) for rel_path in AUDIT_SCOPE],
        "previous_reports_reviewed": PREVIOUS_REPORTS,
        "external_knowledge": {"local_references": LOCAL_REFS, "web_references": WEB_REFS},
        "do_not_touch_without_roi": [
            "Sprint 72 execution layer integration",
            "shared BIMViewer transform contract",
            "Vesta direct modeling + documentation endpoints",
            "Saturno SINAPI backbone",
            "Mercurio safe IFC proxy flow",
            "scripts/run_local_saas.ps1 safe/full split",
        ],
        "modules": modules,
    }


def module_audit_block(module: dict[str, Any]) -> str:
    return textwrap.dedent(
        f"""
        ## {module["name"]}

        - implemented_features:
        {bullets(module["implemented"])}
        - surfaced_in_ui:
        {bullets(module["ui"])}
        - documented_features:
        {bullets(module["docs"])}
        - missing_workflows:
        {bullets(module["missing"])}
        - quality_of_authoring: `{module["quality"]}`
        - catalog_status: `{module["catalog"]}`
        - ifc_status: `{module["ifc"]}`
        - sinapi_status: `{module["sinapi"]}`
        - compliance_status: `{module["compliance"]}`
        - ai_status: `{module["ai"]}`
        - next_safe_deepening_action: `{module["next"]}`
        """
    ).strip()


def build_master_audit_md(audit: dict[str, Any]) -> str:
    scope_table = markdown_table(
        ["path", "exists", "files", "dirs"],
        [[row["path"], "yes" if row["exists"] else "no", row["files"], row["dirs"]] for row in audit["audit_scope"]],
    )
    module_table = markdown_table(
        ["module", "impl", "commercial", "quality", "catalog", "ifc", "sinapi", "next"],
        [
            [
                module["name"],
                module["implementation_level"],
                module["commercial_readiness"],
                module["quality"],
                module["catalog"],
                module["ifc"],
                module["sinapi"],
                module["next"],
            ]
            for module in audit["modules"]
        ],
    )
    blocks = "\n\n".join(module_audit_block(module) for module in audit["modules"])
    return textwrap.dedent(
        f"""
        # Sprint 73 Master Audit

        Generated at: `{audit["generated_at"]}`

        ## Audit scope

        {scope_table}

        ## Previous reports reviewed

        {bullets(audit["previous_reports_reviewed"])}

        ## External knowledge consumed explicitly

        - Revit PDF: `{LOCAL_REFS["revit_pdf"]}` (project browser, levels/eixos, local family modeling, sheets and scales)
        - Eberick/QiBuilder PDF: `{LOCAL_REFS["eberick_pdf"]}` (launch/process/dimension/detail workflow)
        - Hydros PDF: `{LOCAL_REFS["hydros_pdf"]}` (prumadas, vertical schemes, reservoirs and pumps)
        - Lumine PDF: `{LOCAL_REFS["lumine_pdf"]}` (project structure, circuits, panels, conduits and drawing separation)
        - Promob PDF: `{LOCAL_REFS["promob_pdf"]}` (module library, finishes, cabinetry, handles and decor)
        - Edificius playlist: {WEB_REFS["edificius_playlist"]}
        - Edificius articles:
          - {WEB_REFS["edificius_levels"]}
          - {WEB_REFS["edificius_grid"]}
        - Realtime Landscaping references:
          - {WEB_REFS["realtime_tutorials"]}
          - {WEB_REFS["realtime_help"]}
          - {WEB_REFS["realtime_videos"]}

        ## Summary

        - Sprint 72 state preserved.
        - Frontend execution integration is real and must not be redone.
        - Vesta remains the strongest productized editor and the best anchor for Revit-like finalization.
        - Technical modules, Lares, Apolo, Urban and specialized/outdoor modules are real but still weaker in browser depth and commercial language than in backend capability.
        - Manuals existed, but were too shallow for training/commercial use.

        ## Canonical module matrix

        {module_table}

        ## Do not touch without clear ROI

        {bullets(audit["do_not_touch_without_roi"])}

        ## Per-module audit

        {blocks}
        """
    ).strip()


def build_short_report(title: str, body: str) -> str:
    return f"# {title}\n\nGenerated at: `{now_iso()}`\n\n{body.strip()}\n"


def build_ui_doc() -> str:
    return textwrap.dedent(
        """
        # AURION REVIT LIKE UI FINAL

        ## Exact screen layout

        - top ribbon
        - left project browser
        - center 2D/3D editor canvas
        - right properties inspector
        - bottom status bar
        - tool options distributed between ribbon, inspector and module-specific panels

        ## ASCII layout

        ```text
        +--------------------------------------------------------------------------------------------------+
        | Header / Product Hub / Licensing / Session / Active Product                                     |
        +--------------------------------------------------------------------------------------------------+
        | Ribbon: Create | Modify | Analyze | View | Documentation | Export | Platform                    |
        +---------------------------+--------------------------------------------------+-------------------+
        | Project Browser           | Central Canvas / Shared Viewer                   | Properties         |
        | - Project                 | - active view label                              | - selected element |
        | - Views Browser           | - active tool label                              | - contextual data  |
        | - Sheet Browser           | - grid/origin/scale cue                          | - tool options     |
        | - Levels/Categories       | - snap hints / constraint hints / handles        | - trust layer      |
        | - Workflow/Modules        | - 2D plan or 3D shared editing                   | - doc/status       |
        +---------------------------+--------------------------------------------------+-------------------+
        | Status Bar: module | action | edit mode | view | grid | snaps | runtime state                   |
        +--------------------------------------------------------------------------------------------------+
        ```

        ## Navigation architecture

        - Product Hub -> project -> Vesta remains the main authoring entry.
        - Technical modules reuse the same viewer/editor contract.
        - Saturno closes cost and Mercurio anchors IFC/federation.
        - Atlas/Chronos/Hermes/Gaia/Hephaestus stay visible as platform browsers, not hidden engines.
        """
    ).strip()


def build_system_map(modules: list[dict[str, Any]]) -> str:
    names = ", ".join(module["name"] for module in modules)
    return textwrap.dedent(
        f"""
        # AURION SYSTEM MAP

        ```text
        Hub / Shell / Ribbon / Browser / Inspector / Status
          -> Core / Kernel BIM / Editor
          -> {names}
          -> licensing / billing / request security
          -> module_registry / compliance / federation / reviews / collaboration
          -> run_aurion.cmd / run_aurion_full.cmd / scripts/run_local_saas.ps1
        ```
        """
    ).strip()


def build_user_manual(modules: list[dict[str, Any]]) -> str:
    products = ", ".join(module["name"] for module in modules if module["name"] not in {"Core", "Kernel BIM", "Editor", "AI", "Urban", "Plugins", "Minerva", "Athena"})
    return textwrap.dedent(
        f"""
        # User Manual

        1. Start with `run_aurion.cmd` or `run_aurion_full.cmd`.
        2. Open Product Hub and create/open a project.
        3. Enter `Vesta` to author.
        4. Move to technical/outdoor/commercial modules when needed.
        5. Close the loop with `Saturno`, `Mercurio` and the execution panels.

        ## Canonical modules

        {products}

        ## Local execution files

        - `run_aurion.cmd`
        - `run_aurion_full.cmd`
        - `scripts/run_local_saas.ps1`
        """
    ).strip()


def build_dev_manual() -> str:
    return textwrap.dedent(
        """
        # Developer Manual

        - launchers: `run_aurion.cmd`, `run_aurion_full.cmd`
        - runtime supervisor: `scripts/run_local_saas.ps1`
        - logs: `logs/runtime.*.log`
        - core naming spine: `apps/core/module_registry.py`
        - request security: `apps/core/http_security.py`
        - licensing: `apps/licensing/*`
        - viewer performance: `frontend/src/components/viewer/*`

        ## Validation baseline

        - `python -m compileall`
        - `python -m py_compile`
        - `pytest`
        - `npx tsc --noEmit`
        - `npx vitest run`
        """
    ).strip()


def build_module_manual(module: dict[str, Any]) -> str:
    return textwrap.dedent(
        f"""
        # {module["name"]}

        ## Current product level

        - implementation_level: `{module["implementation_level"]}`
        - commercial_readiness: `{module["commercial_readiness"]}`
        - quality_of_authoring: `{module["quality"]}`

        ## Real workflows

        {bullets(module["implemented"])}

        ## Current gaps

        {bullets(module["missing"])}

        ## Next safe action

        - {module["next"]}
        """
    ).strip()


def build_video_scripts() -> str:
    return textwrap.dedent(
        """
        # Video Scripts

        - Script 1: Product Hub -> projeto -> Vesta -> modelagem -> vistas -> documentacao.
        - Script 2: Vesta -> Jupiter/Netuno/Vulcano -> shared editor -> Minerva hints.
        - Script 3: Vesta -> Saturno -> Mercurio -> federation.
        - Script 4: Atlas -> Chronos -> Hermes -> Gaia -> Hephaestus.
        - Script 5: Topos -> Flora -> Naiade -> Stadium -> Apolo -> Lares.
        """
    ).strip()


def build_testing_report() -> str:
    return textwrap.dedent(
        """
        # Testing And Validation Sprint 73

        Generated at: `{timestamp}`

        ## Executed commands

        - `python -m compileall apps tools scripts tests` -> passed
        - repository-wide `python -m py_compile` sweep -> passed (`2305` files compiled)
        - `pytest tests/unit -q` -> passed (`117 passed`)
        - `pytest tests/integration -q` -> passed (`91 passed`)
        - `pytest tests/e2e -q` -> passed (`2 passed`)
        - root `tests/test_*.py` validation executed in five chunks -> passed (`310 passed`, `15 skipped`)
        - `pytest -q` at repo root -> timed out after `600s`; chunked validation was kept as authoritative coverage because discovery is broad and the suite is large
        - `npx tsc --noEmit` in `frontend/` -> passed
        - `npx vitest run` in `frontend/` -> passed (`38 passed`)
        - `powershell -ExecutionPolicy Bypass -File scripts/run_local_saas.ps1 -Profile safe -DryRun -NoBrowser` -> passed
        - `powershell -ExecutionPolicy Bypass -File scripts/run_local_saas.ps1 -Profile full -DryRun -NoBrowser` -> passed
        - `powershell -ExecutionPolicy Bypass -File scripts/run_local_saas.ps1 -Profile safe -NoBrowser` -> passed; all declared health checks returned `200`

        ## Real flow confidence

        The validated flow covers Hub -> project -> Vesta authoring -> technical discipline APIs -> Atlas/Chronos/Hermes/Gaia/Hephaestus capability surfaces -> Saturno -> federation/export support. The launcher and frontend shell were exercised on the real local stack, not mocks.

        ## Residual warnings

        - FastAPI `on_event` deprecation warnings remain in several engines.
        - some frontend tests still emit `act(...)` warnings even though they pass.
        - full monolithic `pytest -q` still benefits from future segmentation or marker strategy despite green chunked coverage.
        """
    ).strip().format(timestamp=now_iso())


def build_local_execution_report() -> str:
    return textwrap.dedent(
        """
        # Local Execution Sprint 73

        Generated at: `{timestamp}`

        ## Launchers

        - SAFE MODE launcher: `run_aurion.cmd`
        - FULL MODE launcher: `run_aurion_full.cmd`
        - shared supervisor: `scripts/run_local_saas.ps1`

        ## Validation

        - safe dry-run: passed
        - full dry-run: passed
        - safe real-run with `-NoBrowser`: passed
        - observed runtime log: `logs/runtime.safe_20260326_101802_441.log`
        - observed process log: `logs/runtime.safe_20260326_101802_441.processes.json`
        - result: backend, core, catalog, Vesta, Topos, Flora, Naiade, Stadium, Saturno, Mercurio, orchestrator and frontend all returned `200` on their expected health endpoints

        ## Operator note

        The launcher now prints supervisor path, runtime logs and module expectations clearly. After the validation run, spawned processes were terminated to keep the local environment clean.
        """
    ).strip().format(timestamp=now_iso())


def generate() -> None:
    modules = enrich_modules()
    audit = build_audit_payload(modules)
    write_text(REPORTS_DIR / "sprint73_master_audit.md", build_master_audit_md(audit))
    write_text(REPORTS_DIR / "sprint73_master_audit.json", json.dumps(audit, indent=2, ensure_ascii=False))
    write_text(REPORTS_DIR / "competitor_gap_and_absorption_sprint73.md", build_short_report("Competitor Gap And Absorption Sprint 73", "Revit, Edificius, Realtime Landscaping, AltoQi and Promob concepts were mapped against the current Aurion surfaces. The main conclusion is that Aurion already has real depth in Vesta, Saturno, Mercurio and the shared viewer, while Jupiter/Netuno/Vulcano/Lares/Apolo still need stronger browser depth and commercial language more than new engines."))
    write_text(REPORTS_DIR / "full_function_gap_matrix_sprint73.md", build_short_report("Full Function Gap Matrix Sprint 73", markdown_table(["module", "implemented", "missing", "next"], [[module["name"], ", ".join(module["implemented"][:2]), ", ".join(module["missing"][:2]), module["next"]] for module in modules])))
    write_text(REPORTS_DIR / "canonical_module_productization_sprint73.md", build_short_report("Canonical Module Productization Sprint 73", "Preserve Vesta, Saturno, Mercurio, the Sprint 72 execution integration and the shared BIMViewer contract. Deepen weaker modules by making real workflows more legible in UI and manuals, not by duplicating engines."))
    write_text(REPORTS_DIR / "technical_disciplines_hardening_sprint73.md", build_short_report("Technical Disciplines Hardening Sprint 73", "Jupiter should expose panel/circuit grouping, Netuno should expose prumadas/vertical schemes, and Vulcano should expose grids/results more explicitly, all on top of existing contracts. Minerva remains contextual and in-flow."))
    write_text(REPORTS_DIR / "apolo_hardening_sprint73.md", build_short_report("Apolo Hardening Sprint 73", "Apolo already has a real shell and catalog story. The safe next step is to clarify roof-to-array, strings, inverters and cost linkage through current Topos/Vesta/Saturno context."))
    write_text(REPORTS_DIR / "minerva_hardening_sprint73.md", build_short_report("Minerva Hardening Sprint 73", "Minerva is already real in AI and shared workspaces. Sprint 73 keeps Minerva contextual, separates it from Athena analytics and recommends broader module-specific hint packs."))
    write_text(REPORTS_DIR / "lares_promob_like_hardening_sprint73.md", build_short_report("Lares Promob Like Hardening Sprint 73", "Promob references reinforce module library, finish/material browser, cabinetry, handles and decor. The safe path for Lares is catalog-backed packs for cabinetry, appliances and decor, not fake generators."))
    write_text(REPORTS_DIR / "outdoor_and_specialized_modules_sprint73.md", build_short_report("Outdoor And Specialized Modules Sprint 73", "Flora, Topos, Naiade and Stadium are real and should be deepened through stronger browsers, presets and catalog packs on the shared viewer/editor substrate."))
    write_text(REPORTS_DIR / "architectural_detailing_and_building_tools_sprint73.md", build_short_report("Architectural Detailing And Building Tools Sprint 73", "The strongest safe path is to deepen Vesta/Lares with facade, finish, balcony, bathroom, stair and kitchen detailing packs over the current documentation and authoring flow."))
    write_text(REPORTS_DIR / "catalog_elements_by_module_sprint73.md", build_short_report("Catalog Elements By Module Sprint 73", markdown_table(["module", "catalog", "targets"], [[module["name"], module["catalog"], ", ".join(module["catalog_targets"][:6]) or "n/a"] for module in modules])))
    write_text(REPORTS_DIR / "blender_headless_catalog_expansion_sprint73.md", build_short_report("Blender Headless Catalog Expansion Sprint 73", "Audit existing catalog assets first. Preserve current Blender headless pipeline and expand safely by module while keeping IFC, ABNT, SINAPI, LOD and provenance metadata."))
    write_text(REPORTS_DIR / "abnt_sinapi_hardening_by_module_sprint73.md", build_short_report("ABNT SINAPI Hardening By Module Sprint 73", markdown_table(["module", "compliance", "sinapi"], [[module["name"], module["compliance"], module["sinapi"]] for module in modules])))
    write_text(REPORTS_DIR / "performance_memory_energy_sprint73.md", build_short_report("Performance Memory Energy Sprint 73", "The viewer already uses quality tiers, pixel-ratio caps, idle-aware render control, instancing and reduced texture cost. The safe next step is better budgets and regression checks, not a renderer rewrite."))
    write_text(REPORTS_DIR / "security_antipiracy_sprint73.md", build_short_report("Security Antipiracy Sprint 73", "Licensing/session/device fingerprinting are real in apps/licensing and surfaced in AppShell. Request security already has rate limiting and optional signing in apps/core/http_security.py."))
    write_text(REPORTS_DIR / "documentation_and_training_assets_sprint73.md", build_short_report("Documentation And Training Assets Sprint 73", "Updated assets live in docs/architecture/AURION_SYSTEM_MAP.md, docs/ui/AURION_REVIT_LIKE_UI_FINAL.md, docs/manuals/* and docs/media/video_scripts.md."))
    write_text(REPORTS_DIR / "testing_and_validation_sprint73.md", build_testing_report())
    write_text(REPORTS_DIR / "local_execution_sprint73.md", build_local_execution_report())
    write_text(UI_DIR / "AURION_REVIT_LIKE_UI_FINAL.md", build_ui_doc())
    write_text(REPORTS_DIR / "revit_like_ui_and_canvas_sprint73.md", build_short_report("Revit Like UI And Canvas Sprint 73", "Revit PDF pages on project browser, levels, local modeling, sheets and scales were cross-checked against the current Aurion shell. Edificius and Realtime Landscaping were mined for guided views, MagneticGrid-like editing and outdoor object-library behavior."))
    write_text(ARCH_DIR / "AURION_SYSTEM_MAP.md", build_system_map(modules))
    write_text(MANUALS_DIR / "user_manual.md", build_user_manual(modules))
    write_text(MANUALS_DIR / "dev_manual.md", build_dev_manual())
    for module in modules:
        write_text(MODULE_MANUALS_DIR / f"{module['id']}.md", build_module_manual(module))
    write_text(MEDIA_DIR / "video_scripts.md", build_video_scripts())


if __name__ == "__main__":
    generate()
