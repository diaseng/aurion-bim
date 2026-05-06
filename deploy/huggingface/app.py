from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

from fastapi import FastAPI
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field


APP_PATH = Path(__file__).resolve()
ROOT = APP_PATH.parents[2] if len(APP_PATH.parents) > 2 else APP_PATH.parent
if not (ROOT / "apps").exists():
    ROOT = APP_PATH.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "libs") not in sys.path:
    sys.path.insert(0, str(ROOT / "libs"))
if str(ROOT / "apps" / "saturno") not in sys.path:
    sys.path.insert(0, str(ROOT / "apps" / "saturno"))

os.environ.setdefault("AURION_DATA_DIR", str(ROOT / "aurion_data"))

from apps.saturno.engine_saturno_app import app as saturno_app
from apps.topos.engine_topos_app import app as topos_app
from apps.catalog.catalog_registry import load_catalog_registry
from apps.core.compliance_registry import build_compliance_summary
from apps.vesta.massing_engine import generate_building
from apps.vesta.sheet_engine import build_sheet_package


BRANDING_DIR = ROOT / "frontend" / "public" / "branding"
if not BRANDING_DIR.exists():
    BRANDING_DIR = ROOT / "branding"
DOCUMENTATION_DIR = ROOT / "apps" / "vesta" / "artifacts" / "documentation"
if not DOCUMENTATION_DIR.exists():
    DOCUMENTATION_DIR = ROOT / "documentation"
CATALOG_MANIFEST = ROOT / "catalog" / "catalog.json"
CATALOG_DIR = ROOT / "catalog"
TEMPLATE_INDEX = ROOT / "examples" / "templates" / "index.json"
LANDSCAPE_PILOT_REGISTRY = ROOT / "catalog" / "assets" / "landscape_pilot_registry.json"
OUTDOOR_TEMPLATE_IDS = {"praca", "parque", "quadra_esportiva", "clube", "escola"}
FAVICON_PATH = BRANDING_DIR / "aurion_bim_icon.png"

app = FastAPI(title="Aurion BIM Hugging Face Demo", version="1.0.0")
saturno_client = TestClient(saturno_app)
topos_client = TestClient(topos_app)
HF_RELEASE_ID = os.getenv("AURION_HF_RELEASE_ID", "aurion-sprint70-2026-03-25")
HF_RELEASE_SPRINT = 70

if BRANDING_DIR.exists():
    app.mount("/branding", StaticFiles(directory=str(BRANDING_DIR)), name="branding")
if DOCUMENTATION_DIR.exists():
    app.mount("/documentation", StaticFiles(directory=str(DOCUMENTATION_DIR)), name="documentation")
if CATALOG_DIR.exists():
    app.mount("/catalog", StaticFiles(directory=str(CATALOG_DIR)), name="catalog")


def _ts() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _release_signature() -> Dict[str, Any]:
    return {
        "id": HF_RELEASE_ID,
        "sprint": HF_RELEASE_SPRINT,
        "build_profile": "huggingface_demo",
        "canonical_modules": [
            "Core",
            "Kernel BIM",
            "Editor",
            "Vesta",
            "Vulcano",
            "Jupiter",
            "Netuno",
            "Lares",
            "Naiade",
            "Stadium",
            "Saturno",
            "Mercurio",
            "Catalog",
            "AI",
            "Urban",
            "Topos",
            "Flora",
            "Apolo",
        ],
    }


def _sales_readiness() -> Dict[str, Any]:
    running_in_space = bool(os.getenv("SPACE_ID"))
    return {
        "status": "published_runtime" if running_in_space else "local_bundle_ready",
        "remote_publish": "published_runtime" if running_in_space else "ready_to_publish",
        "cost_visual": True,
        "documentation_visual": True,
        "abnt_badges": True,
    }


def _compliance_summary() -> Dict[str, Any]:
    modules = ["vesta", "structural", "electrical", "hydraulic", "flora", "topos", "saturno", "mercurio"]
    module_summaries = [build_compliance_summary(module_id) for module_id in modules]
    enforced = sum(1 for item in module_summaries if item.get("compliance_status") == "baseline_enforced")
    return {
        "status": "baseline_enforced" if enforced >= max(1, len(module_summaries) // 2) else "baseline_mapped",
        "modules": [
            {
                "module_id": item.get("module_id"),
                "compliance_status": item.get("compliance_status"),
                "abnt_rule_count": len(item.get("abnt_rules_applied") or []),
                "iso_rule_count": len(item.get("iso_rules_applied") or []),
                "impact_on_cost": item.get("impact_on_cost"),
                "impact_on_documentation": item.get("impact_on_documentation"),
            }
            for item in module_summaries
        ],
    }


def _guided_sales_steps(*, documentation_ready: bool, cost_ready: bool) -> list[Dict[str, Any]]:
    return [
        {"step": 1, "label": "Criar projeto", "status": "ready"},
        {"step": 2, "label": "Abrir Vesta", "status": "ready"},
        {"step": 3, "label": "Desenhar parede", "status": "ready"},
        {"step": 4, "label": "Alternar 3D", "status": "ready"},
        {"step": 5, "label": "Gerar custo", "status": "ready" if cost_ready or documentation_ready else "pending"},
    ]


def _project_summary(project_id: str, *, floors: int, gross_floor_area_m2: float | None = None) -> Dict[str, Any]:
    return {
        "project_id": project_id,
        "template_id": "casa_moderna",
        "template_label": "Casa moderna guiada",
        "floor_count": floors,
        "gross_floor_area_m2": gross_floor_area_m2,
        "workflow_story": "Hub -> Projeto -> Vesta -> Edit -> 3D -> Saturno -> prancha",
        "module_stack": ["Hub", "Vesta", "Topos", "Flora", "Saturno", "Documentation"],
    }


def _bim_editor_summary() -> Dict[str, Any]:
    return {
        "entrypoint": "Projeto carregado automaticamente -> Vesta",
        "canvas": "2d_visible",
        "default_tool": "wall",
        "editable_empty_scene": True,
        "workflow": ["auto_load_project", "draw_wall", "drag_wall", "apply_parallel", "switch_3d", "generate_cost", "generate_sheet"],
    }


def _editor_onboarding_steps() -> list[Dict[str, Any]]:
    return [
        {
            "step": 1,
            "label": "Desenhe uma parede",
            "detail": "Clique duas vezes no canvas para iniciar a modelagem em SAFE MODE.",
        },
        {
            "step": 2,
            "label": "Arraste a parede",
            "detail": "Use selecionar + mover para testar manipulacao direta e preview fantasma.",
        },
        {
            "step": 3,
            "label": "Aplique paralelo",
            "detail": "Trave a relacao paralela para demonstrar consistencia do mini editor.",
        },
    ]


class DemoRunInput(BaseModel):
    project_id: str = "HF_DEMO_PROJECT"
    floors: int = Field(default=2, ge=1, le=12)
    use_type: str = "mixed_use"
    geometry_ref: Dict[str, Any] = Field(
        default_factory=lambda: {
            "geometry": {
                "type": "Polygon",
                "coordinates": [[[0, 0], [18, 0], [18, 11], [0, 11], [0, 0]]],
            }
        }
    )


DemoRunInput.model_rebuild()


def _budget_scene_from_massing(massing: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "walls": [
            {
                "id": wall.get("id"),
                "x1": wall.get("x1"),
                "y1": wall.get("y1"),
                "x2": wall.get("x2"),
                "y2": wall.get("y2"),
                "height_m": wall.get("height_m", 3.1),
            }
            for wall in massing.get("walls", [])
        ],
        "slabs": [
            {
                "id": slab.get("id"),
                "polygon": slab.get("polygon", []),
            }
            for slab in massing.get("slabs", [])
        ],
        "doors": [],
        "windows": [],
    }


def _documentation_snapshot(massing: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "levels": massing.get("levels", []),
        "grids": massing.get("grids", []),
        "rooms": massing.get("zones", []),
    }


def _catalog_showcase(limit: int = 4) -> list[Dict[str, Any]]:
    if not CATALOG_MANIFEST.exists():
        return []
    try:
        payload = json.loads(CATALOG_MANIFEST.read_text(encoding="utf-8"))
    except Exception:
        return []
    items = payload.get("items") if isinstance(payload.get("items"), list) else []
    showcase = []
    selected_categories: set[str] = set()
    preferred_categories = ["door", "window", "light", "furniture", "vegetation", "wall"]
    for item in items:
        if not isinstance(item, dict):
            continue
        generation_mode = str((item.get("generation_metadata") or {}).get("generation_mode") or "")
        if generation_mode != "blender_generated":
            continue
        category = str(item.get("category") or "")
        if category and category not in preferred_categories and len(showcase) < limit:
            continue
        if category in selected_categories and len(selected_categories) < min(limit, len(preferred_categories)):
            continue
        preview_asset = item.get("preview_asset")
        profiles = item.get("profiles") or {}
        showcase.append(
            {
                "item_id": item.get("catalog_item_id"),
                "name": item.get("display_name"),
                "technical_name": item.get("technical_name"),
                "category": category,
                "discipline": item.get("discipline"),
                "ifc_class": item.get("ifc_class"),
                "abnt_norms": list(item.get("abnt_norms_applicable") or [])[:4],
                "asset_source": (item.get("generation_metadata") or {}).get("generation_mode"),
                "profiles": {
                    "proxy_glb": profiles.get("proxy"),
                    "full_glb": profiles.get("full"),
                    "hero_glb": profiles.get("hero"),
                },
                "preview_asset": preview_asset,
                "preview_url": f"/catalog/{str(preview_asset).removeprefix('catalog/')}" if preview_asset else None,
                "sinapi_code": item.get("sinapi_code"),
                "cost_preview": item.get("cost_composition"),
            }
        )
        if category:
            selected_categories.add(category)
        if len(showcase) >= limit:
            break
    return showcase


def _template_showcase(limit: int = 6) -> Dict[str, Any]:
    if not TEMPLATE_INDEX.exists():
        return {"count": 0, "items": []}
    try:
        payload = json.loads(TEMPLATE_INDEX.read_text(encoding="utf-8"))
    except Exception:
        return {"count": 0, "items": []}
    templates = payload.get("templates") if isinstance(payload.get("templates"), list) else []
    return {
        "count": int(payload.get("count") or len(templates)),
        "items": [
            {
                "template_id": item.get("template_id"),
                "label": item.get("label"),
                "source_path": item.get("source_path"),
            }
            for item in templates[:limit]
            if isinstance(item, dict)
        ],
    }


def _landscape_pilot_showcase(limit: int = 6) -> Dict[str, Any]:
    if not LANDSCAPE_PILOT_REGISTRY.exists():
        return {"count": 0, "generation_mode": "missing", "items": []}
    try:
        payload = json.loads(LANDSCAPE_PILOT_REGISTRY.read_text(encoding="utf-8"))
    except Exception:
        return {"count": 0, "generation_mode": "unreadable", "items": []}
    items = payload.get("items") if isinstance(payload.get("items"), list) else []
    return {
        "count": int(payload.get("count") or len(items)),
        "generation_mode": payload.get("generation_mode"),
        "source_type": payload.get("source_type"),
        "items": [
            {
                "asset_id": item.get("asset_id"),
                "label": item.get("label"),
                "category": item.get("category"),
                "asset_type": item.get("asset_type"),
                "preview": item.get("preview"),
                "maintenance_hint": ((item.get("metadata_comercial") or {}).get("maintenance_hint")),
                "outdoor_tags": list(((item.get("metadata_comercial") or {}).get("outdoor_tags") or []))[:4],
            }
            for item in items[:limit]
            if isinstance(item, dict)
        ],
    }


def _landscape_integrated_showcase(limit: int = 8) -> Dict[str, Any]:
    try:
        registry = load_catalog_registry()
    except Exception as exc:
        return {"count": 0, "error": str(exc), "items": []}
    items = [
        item
        for item in registry.get("items", [])
        if isinstance(item, dict)
        and str(item.get("source_type") or "").lower() == "landscape_catalog_pilot"
    ]
    return {
        "count": len(items),
        "items": [
            {
                "item_id": item.get("item_id"),
                "name": item.get("name"),
                "discipline": item.get("discipline"),
                "category": item.get("category"),
                "preview_asset": item.get("preview_asset"),
                "generation_mode": (item.get("generation_metadata") or {}).get("generation_mode"),
            }
            for item in items[:limit]
        ],
    }


def _outdoor_template_showcase(limit: int = 5) -> Dict[str, Any]:
    base = _template_showcase(limit=50)
    items = [item for item in base.get("items", []) if str(item.get("template_id") or "") in OUTDOOR_TEMPLATE_IDS]
    return {
        "count": len(items),
        "items": items[:limit],
    }


def run_demo_flow(payload: DemoRunInput) -> Dict[str, Any]:
    demo_bbox = {
        "min_lat": -23.5520,
        "min_lon": -46.6350,
        "max_lat": -23.5490,
        "max_lon": -46.6310,
    }
    context_response = topos_client.get(
        "/topos/osm/context",
        params={"lat": -23.5505, "lon": -46.6333, "radius": 350},
    )
    environment_response = topos_client.post(
        "/topos/environment/detect",
        json={"bbox": demo_bbox},
    )
    topos_client.post(
        "/topos/site/orientation/true-north",
        json={
            "project_id": payload.project_id,
            "true_north_deg": 0.0,
            "latitude": -23.5505,
            "longitude": -46.6333,
            "source": "hf_demo",
        },
    )
    topos_client.post(
        "/topos/site/orientation/facade-axis",
        json={
            "project_id": payload.project_id,
            "start": [0.0, 0.0],
            "end": [18.0, 0.0],
            "true_north_deg": 0.0,
            "latitude": -23.5505,
            "longitude": -46.6333,
            "source": "hf_demo",
        },
    )
    shadow_preview = topos_client.get(
        "/topos/site/context-shadow-preview",
        params={"project_id": payload.project_id, "latitude": -23.5505},
    ).json()
    massing = generate_building(
        payload.geometry_ref,
        floors=payload.floors,
        use_type=payload.use_type,
        system_hints={"saturno": True, "electrical": True, "hydraulic": True},
    )
    budget_response = saturno_client.post(
        "/saturno/budget/from_vesta",
        json={
            "project_id": payload.project_id,
            "month": "2026-03",
            "uf": "SP",
            "scene": _budget_scene_from_massing(massing),
        },
    )
    budget_payload = budget_response.json()
    documentation = build_sheet_package(
        payload.project_id,
        "hf_demo_r0001",
        project_snapshot=_documentation_snapshot(massing),
        project_meta={
            "true_north_deg": shadow_preview.get("true_north"),
            "facade_axis_deg": shadow_preview.get("facade_axis"),
            "site_anchor": "hf_demo_site_origin",
        },
    )
    pdf_name = Path(str((documentation.get("exports") or {}).get("pdf_path"))).name
    context_payload = context_response.json()
    environment_payload = environment_response.json()
    compliance_summary = _compliance_summary()
    cost_summary = {
        "status": budget_payload.get("cost_visual_status"),
        "total_cost": ((budget_payload.get("totals") or {}).get("cost_subtotal")),
        "item_count": len(budget_payload.get("items", [])),
        "regional_preview": budget_payload.get("regional_preview"),
        "breakdown": budget_payload.get("breakdown"),
    }
    documentation_summary = {
        "status": "ready" if documentation.get("sheet_count") else "missing",
        "sheet_count": documentation.get("sheet_count"),
        "style": ((documentation.get("metadata") or {}).get("style")),
        "pdf_url": f"/documentation/{pdf_name}",
    }
    guided_actions = _guided_sales_steps(
        documentation_ready=bool(documentation.get("sheet_count")),
        cost_ready=bool(budget_payload.get("cost_visual_status") == "pass"),
    )
    return {
        "ok": True,
        "ts": _ts(),
        "release": _release_signature(),
        "project_id": payload.project_id,
        "project_summary": _project_summary(
            payload.project_id,
            floors=int(massing.get("floors") or payload.floors),
            gross_floor_area_m2=float(massing.get("gross_floor_area_m2") or 0.0),
        ),
        "massing": {
            "building_id": massing.get("building_id"),
            "floors": massing.get("floors"),
            "gross_floor_area_m2": massing.get("gross_floor_area_m2"),
            "walls": len(massing.get("walls", [])),
            "levels": len(massing.get("levels", [])),
        },
        "budget": {
            "ok": budget_payload.get("ok", False),
            "total_cost": ((budget_payload.get("totals") or {}).get("cost_subtotal")),
            "items": len(budget_payload.get("items", [])),
            "notes": budget_payload.get("notes", []),
            "breakdown": budget_payload.get("breakdown"),
            "regional_preview": budget_payload.get("regional_preview"),
            "cost_visual_status": budget_payload.get("cost_visual_status"),
            "top_items": [
                {
                    "id": item.get("id"),
                    "name": item.get("name") or item.get("description"),
                    "sinapi_code": item.get("sinapi_code"),
                    "composition_code": item.get("composition_code"),
                    "total": item.get("total") or item.get("totalPrice"),
                    "discipline": item.get("discipline"),
                    "fallback_reason": item.get("fallback_reason"),
                    "abnt_norms_applicable": list(item.get("abnt_norms_applicable") or [])[:4],
                }
                for item in sorted(
                    budget_payload.get("items", []),
                    key=lambda current: float(current.get("total") or current.get("totalPrice") or 0),
                    reverse=True,
                )[:4]
            ],
        },
        "geo_context": {
            "status": context_payload.get("status", "ok"),
            "reason": context_payload.get("reason"),
            "layer_counts": {
                key: len(value)
                for key, value in (context_payload.get("layers") or {}).items()
                if isinstance(value, list)
            },
        },
        "orientation": {
            "true_north": shadow_preview.get("true_north"),
            "project_north": shadow_preview.get("project_north"),
            "facade_axis": shadow_preview.get("facade_axis"),
            "facade_axis_relative_to_true_north_deg": shadow_preview.get("facade_axis_relative_to_true_north_deg"),
            "orientation_story": shadow_preview.get("orientation_story"),
            "shadow_context_summary": shadow_preview.get("shadow_context_summary"),
        },
        "site_detection": {
            "status": environment_payload.get("status", "ok"),
            "reason": environment_payload.get("reason"),
            "context_summary": environment_payload.get("context_summary"),
            "orientation_hint": environment_payload.get("orientation_hint"),
            "site_guidance": environment_payload.get("site_guidance"),
            "module_handoffs": environment_payload.get("module_handoffs"),
        },
        "documentation": {
            "ok": True,
            "pdf_url": f"/documentation/{pdf_name}",
            "sheet_count": documentation.get("sheet_count"),
            "style": ((documentation.get("metadata") or {}).get("style")),
        },
        "cost_summary": cost_summary,
        "documentation_summary": documentation_summary,
        "compliance_summary": compliance_summary,
        "workflow_closure": {
            "reference_import": "prepared_local",
            "authoring": "prepared_local",
            "disciplines": "workspace_ready",
            "cost": budget_payload.get("cost_visual_status"),
            "documentation": "ready" if documentation.get("sheet_count") else "missing",
            "compliance": compliance_summary.get("status"),
        },
        "guided_actions": guided_actions,
        "bim_editor_summary": _bim_editor_summary(),
        "catalog_showcase": _catalog_showcase(),
        "template_showcase": _template_showcase(),
        "outdoor_template_showcase": _outdoor_template_showcase(),
        "landscape_catalog_pilot": _landscape_pilot_showcase(),
        "landscape_catalog_integrated": _landscape_integrated_showcase(),
    }


@app.get("/api/health")
def api_health() -> Dict[str, Any]:
    return {
        "ok": True,
        "service": "huggingface_demo",
        "ts": _ts(),
        "release": _release_signature(),
    }


@app.get("/favicon.ico", include_in_schema=False)
def favicon() -> FileResponse:
    if FAVICON_PATH.exists():
        return FileResponse(str(FAVICON_PATH))
    raise FileNotFoundError("favicon not found")


@app.get("/robots.txt", include_in_schema=False)
def robots() -> PlainTextResponse:
    return PlainTextResponse("User-agent: *\nAllow: /\n")


@app.get("/api/demo/project")
def api_demo_project() -> Dict[str, Any]:
    compliance_summary = _compliance_summary()
    guided_actions = _guided_sales_steps(documentation_ready=True, cost_ready=True)
    return {
        "ok": True,
        "release": _release_signature(),
        "project_id": "HF_DEMO_PROJECT",
        "project_summary": _project_summary("HF_DEMO_PROJECT", floors=2, gross_floor_area_m2=396.0),
        "base_geometry": "18m x 11m",
        "narrative": "Do contexto geo ao orcamento e prancha em minutos.",
        "workflow": [
            "reference_import_readiness",
            "geo_context",
            "environment_detection",
            "orientation",
            "authoring",
            "massing",
            "cost",
            "documentation",
        ],
        "guided_actions": guided_actions,
        "onboarding_steps": _editor_onboarding_steps(),
        "bim_editor_summary": _bim_editor_summary(),
        "entry_flow": {
            "autostart": True,
            "landing_module": "Vesta",
            "canvas_visible": True,
            "default_tool": "wall",
        },
        "sales_readiness": _sales_readiness(),
        "workflow_closure": {
            "reference_import": "prepared_local",
            "authoring": "prepared_local",
            "disciplines": "workspace_ready",
            "cost": "ready",
            "documentation": "ready",
            "compliance": compliance_summary.get("status"),
        },
        "cost_summary": {
            "status": "ready",
            "total_cost": None,
            "item_count": 0,
            "regional_preview": {"uf": "SP", "month": "2026-03"},
        },
        "documentation_summary": {
            "status": "ready",
            "sheet_count": 1,
            "style": "technical_market_demo",
        },
        "compliance_summary": compliance_summary,
        "catalog_showcase": _catalog_showcase(),
        "template_showcase": _template_showcase(),
        "outdoor_template_showcase": _outdoor_template_showcase(),
        "landscape_catalog_pilot": _landscape_pilot_showcase(),
        "landscape_catalog_integrated": _landscape_integrated_showcase(),
    }


@app.post("/api/demo/run")
def api_demo_run(payload: DemoRunInput) -> Dict[str, Any]:
    return run_demo_flow(payload)


@app.get("/", response_class=HTMLResponse)
def home() -> HTMLResponse:
    html = """
<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Aurion BIM Demo</title>
    <style>
      :root {
        --aurion-primary: #0a3b84;
        --aurion-secondary: #1f92d3;
        --aurion-accent: #7bc043;
        --aurion-ink: #0f1f33;
        --aurion-surface: #eef2f7;
        --aurion-card: #ffffff;
        --aurion-border: #c9d6e6;
      }
      body {
        margin: 0;
        font-family: "Segoe UI", Arial, sans-serif;
        background: linear-gradient(180deg, #eef2f7 0%, #dfe8f4 100%);
        color: var(--aurion-ink);
      }
      .shell {
        max-width: 980px;
        margin: 0 auto;
        padding: 40px 20px 60px;
      }
      .hero {
        display: grid;
        gap: 24px;
        grid-template-columns: 1.3fr 1fr;
        align-items: center;
      }
      .card {
        background: var(--aurion-card);
        border: 1px solid var(--aurion-border);
        border-radius: 20px;
        padding: 24px;
        box-shadow: 0 18px 50px rgba(15, 31, 51, 0.08);
      }
      .eyebrow {
        font-size: 12px;
        text-transform: uppercase;
        letter-spacing: 0.12em;
        color: var(--aurion-secondary);
        font-weight: 700;
      }
      h1 {
        font-size: 42px;
        line-height: 1.05;
        margin: 12px 0;
      }
      p {
        line-height: 1.6;
      }
      .hero img {
        width: 100%;
        border-radius: 16px;
        border: 1px solid var(--aurion-border);
      }
      .grid {
        display: grid;
        gap: 16px;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        margin-top: 24px;
      }
      .step-grid {
        display: grid;
        gap: 16px;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        margin-top: 18px;
      }
      .chip {
        display: inline-block;
        padding: 6px 10px;
        border-radius: 999px;
        background: rgba(31, 146, 211, 0.12);
        color: var(--aurion-primary);
        font-size: 12px;
        font-weight: 700;
      }
      button {
        margin-top: 18px;
        border: 0;
        border-radius: 10px;
        padding: 12px 18px;
        background: var(--aurion-primary);
        color: white;
        font-weight: 700;
        cursor: pointer;
      }
      .cta-row {
        display: flex;
        flex-wrap: wrap;
        gap: 12px;
        margin-top: 18px;
      }
      .big-button {
        margin-top: 0;
        border-radius: 14px;
        padding: 14px 22px;
        font-size: 15px;
      }
      .big-button.secondary {
        background: white;
        color: var(--aurion-primary);
        border: 1px solid var(--aurion-border);
      }
      .metric-grid {
        display: grid;
        gap: 12px;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        margin-top: 16px;
      }
      .guide-grid {
        display: grid;
        gap: 12px;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        margin-top: 16px;
      }
      .guide-card {
        border: 1px solid var(--aurion-border);
        border-radius: 14px;
        padding: 14px;
        background: white;
      }
      .guide-card.active {
        border-color: var(--aurion-secondary);
        box-shadow: 0 8px 20px rgba(31, 146, 211, 0.12);
      }
      .editor-shell {
        display: grid;
        gap: 16px;
        grid-template-columns: 260px 1fr;
        margin-top: 16px;
      }
      .editor-toolbar {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
      }
      .editor-toolbar button {
        margin-top: 0;
        padding: 10px 12px;
        font-size: 12px;
      }
      .editor-canvas {
        width: 100%;
        min-height: 360px;
        border-radius: 18px;
        border: 1px solid var(--aurion-border);
        background: linear-gradient(180deg, #ffffff 0%, #f6f9fc 100%);
      }
      .editor-chip {
        display: inline-block;
        margin-right: 8px;
        margin-bottom: 8px;
        padding: 6px 10px;
        border-radius: 999px;
        border: 1px solid var(--aurion-border);
        background: white;
        font-size: 12px;
        font-weight: 700;
      }
      pre {
        background: #f5f8fc;
        border-radius: 12px;
        padding: 16px;
        overflow: auto;
        border: 1px solid var(--aurion-border);
        min-height: 180px;
      }
      @media (max-width: 800px) {
        .hero, .grid, .step-grid, .metric-grid, .guide-grid {
          grid-template-columns: 1fr;
        }
        h1 {
          font-size: 34px;
        }
      }
    </style>
  </head>
  <body>
    <div class="shell">
      <div class="hero">
        <div class="card">
          <div class="eyebrow">Aurion BIM Demo</div>
          <h1>Editor BIM interativo: desenhe, arraste e feche a narrativa tecnica em poucos cliques.</h1>
          <p>
            Esta demo publica agora abre direto no editor: o projeto carrega automaticamente,
            o canvas 2D fica visivel desde o primeiro scroll e o mini Vesta permite desenhar,
            arrastar e aplicar paralelo antes do pacote tecnico completo.
          </p>
          <span class="chip">SAFE MODE</span>
          <div class="cta-row">
            <button id="open-editor" class="big-button secondary">1. Abrir editor</button>
            <button id="run-demo" class="big-button">2. Executar pacote BIM</button>
            <button id="open-sheet" class="big-button secondary">3. Abrir prancha</button>
          </div>
        </div>
        <img src="/branding/site_hero_aurion_bim.png" alt="Aurion BIM hero" />
      </div>

      <div class="card" style="margin-top: 24px;">
        <strong>Onboarding do editor</strong>
        <div class="step-grid">
          <div style="border: 1px solid var(--aurion-border); border-radius: 14px; padding: 14px;">
            <div class="chip">Passo 1</div>
            <p><strong>Desenhe uma parede</strong><br />Clique duas vezes no canvas para iniciar uma parede em modo seguro.</p>
          </div>
          <div style="border: 1px solid var(--aurion-border); border-radius: 14px; padding: 14px;">
            <div class="chip">Passo 2</div>
            <p><strong>Arraste a parede</strong><br />Selecione e mova para sentir manipulacao direta com ghost preview.</p>
          </div>
          <div style="border: 1px solid var(--aurion-border); border-radius: 14px; padding: 14px;">
            <div class="chip">Passo 3</div>
            <p><strong>Aplique paralelo</strong><br />Use o lock de paralelismo para mostrar modelagem deterministica antes do pacote BIM.</p>
          </div>
        </div>
        <div id="project-story" class="metric-grid"></div>
      </div>

      <div class="card" style="margin-top: 24px;">
        <strong>Fluxo recomendado</strong>
        <p style="margin: 8px 0 0;">A demo agora deixa claro o proximo clique recomendado para reduzir friccao de uso.</p>
        <div id="guide-status" class="guide-grid"></div>
      </div>

      <div class="grid">
        <div class="card">
          <strong>1. Geo Context</strong>
          <p>Contexto OSM + orientacao de norte verdadeiro para narrativa de implantacao.</p>
        </div>
        <div class="card">
          <strong>2. Massing</strong>
          <p>Volume inicial previsivel para apresentar area, pavimentos e estrutura base.</p>
        </div>
        <div class="card">
          <strong>3. Cost</strong>
          <p>Estimativa Saturno com ligacao a familias e composicoes em modo seguro.</p>
        </div>
        <div class="card">
          <strong>4. Documentation</strong>
          <p>PDF tecnico MVP com titulo, escala visivel e visual de prancha.</p>
        </div>
      </div>

      <div class="card" style="margin-top: 24px;">
        <strong>Mini editor interativo</strong>
        <p style="margin: 8px 0 0;">Projeto carregado automaticamente, canvas visivel e fluxo Vesta-like para desenhar parede, arrastar e aplicar constraint sem fallback estatico.</p>
        <div class="editor-shell">
          <div>
            <div class="editor-toolbar">
              <button id="editor-tool-wall" class="big-button">Parede</button>
              <button id="editor-tool-select" class="big-button secondary">Selecionar</button>
              <button id="editor-tool-move" class="big-button secondary">Mover</button>
            </div>
            <div class="editor-toolbar" style="margin-top: 10px;">
              <button id="editor-constraint-parallel" class="big-button secondary">Paralela</button>
              <input id="editor-length-input" type="number" step="0.1" value="0.00" style="flex: 1; min-width: 120px; border-radius: 999px; border: 1px solid var(--aurion-border); padding: 10px 14px; font-weight: 600;" />
              <button id="editor-apply-length" class="big-button secondary">Fixar cota</button>
            </div>
            <div style="margin-top: 14px;">
              <span class="editor-chip" id="editor-status">Modo: parede</span>
              <span class="editor-chip" id="editor-selection">Selecao: nenhuma</span>
              <span class="editor-chip" id="editor-length">Comprimento: 0.00 m</span>
              <span class="editor-chip" id="editor-constraints">Constraints: 0</span>
            </div>
            <div style="margin-top: 14px; font-size: 13px; color: #506176;" id="editor-help">
              Passo 1: clique duas vezes no canvas para criar uma parede em SAFE MODE.
            </div>
          </div>
          <svg id="mini-editor" class="editor-canvas" viewBox="0 0 720 420" role="img" aria-label="Aurion mini editor"></svg>
        </div>
      </div>

      <div class="card" style="margin-top: 24px;">
        <strong>Catalog Showcase</strong>
        <div id="catalog-showcase" style="display: grid; gap: 12px; margin-top: 16px;"></div>
      </div>

      <div class="card" style="margin-top: 24px;">
        <strong>Budget + Orientation</strong>
        <div id="demo-summary" style="display: grid; gap: 12px; margin-top: 16px;"></div>
      </div>

      <div class="card" style="margin-top: 24px;">
        <strong>Output</strong>
        <pre id="output">Click "Executar demo" to run the public-safe flow.</pre>
      </div>
    </div>
    <script>
      let lastRunPayload = null;

      function renderGuideStatus(activeStep, message) {
        const target = document.getElementById("guide-status");
        const steps = [
          { step: 1, title: "Abrir editor", detail: "Entre no canvas e execute o fluxo draw -> drag -> parallel." },
          { step: 2, title: "Executar pacote", detail: "Gere orientacao, custo visual e documentacao." },
          { step: 3, title: "Abrir prancha", detail: "Feche a narrativa com a saida tecnica pronta." }
        ];
        target.innerHTML = steps.map((item) => `
          <div class="guide-card ${activeStep === item.step ? "active" : ""}">
            <div class="chip">Passo ${item.step}</div>
            <div style="margin-top: 10px; font-weight: 700;">${item.title}</div>
            <div style="margin-top: 8px; font-size: 13px; color: #506176;">${item.detail}</div>
            ${activeStep === item.step ? `<div style="margin-top: 10px; font-size: 12px; color: #0a3b84;">${message || "Recomendado agora."}</div>` : ""}
          </div>
        `).join("");
      }

      function renderCatalog(showcase) {
        const target = document.getElementById("catalog-showcase");
        if (!showcase || !showcase.length) {
          target.innerHTML = "<p>Catalog showcase indisponivel neste bundle.</p>";
          return;
        }
        target.innerHTML = showcase.map((item) => {
          const chips = [
            item.discipline,
            item.category,
            item.ifc_class,
            item.sinapi_code,
            item.asset_source
          ].filter(Boolean).map((value) => `<span class="chip">${value}</span>`).join(" ");
          const norms = (item.abnt_norms || []).map((value) => `<span class="chip">${value}</span>`).join(" ");
          return `
            <div style="border: 1px solid var(--aurion-border); border-radius: 14px; padding: 14px;">
              <strong>${item.name || item.item_id || "Catalog item"}</strong>
              <p style="margin: 8px 0 10px;">${item.technical_name || "Ficha tecnica sintetica pronta para showcase."}</p>
              <div style="display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 8px;">${chips}</div>
              <div style="display: flex; gap: 8px; flex-wrap: wrap;">${norms}</div>
            </div>
          `;
        }).join("");
      }

      function renderProjectStory(payload) {
        const target = document.getElementById("project-story");
        const templateCount = Number(payload?.template_showcase?.count || 0);
        const outdoorCount = Number(payload?.outdoor_template_showcase?.count || 0);
        const landscapeCount = Number(payload?.landscape_catalog_integrated?.count || 0);
        const readiness = payload?.sales_readiness?.status || "local_bundle_ready";
        const editor = payload?.bim_editor_summary || {};
        target.innerHTML = `
          <div style="border: 1px solid var(--aurion-border); border-radius: 14px; padding: 14px;">
            <div class="eyebrow">Shell</div>
            <div style="font-size: 24px; font-weight: 700;">${readiness}</div>
          </div>
          <div style="border: 1px solid var(--aurion-border); border-radius: 14px; padding: 14px;">
            <div class="eyebrow">BIM editor</div>
            <div style="font-size: 18px; font-weight: 700;">${editor?.entrypoint || "Novo Projeto -> Vesta"}</div>
            <div style="font-size: 12px; color: #506176; margin-top: 6px;">canvas ${editor?.canvas || "2d_visible"} | tool ${editor?.default_tool || "wall"}</div>
          </div>
          <div style="border: 1px solid var(--aurion-border); border-radius: 14px; padding: 14px;">
            <div class="eyebrow">Templates</div>
            <div style="font-size: 24px; font-weight: 700;">${templateCount}</div>
          </div>
          <div style="border: 1px solid var(--aurion-border); border-radius: 14px; padding: 14px;">
            <div class="eyebrow">Outdoor seeds</div>
            <div style="font-size: 24px; font-weight: 700;">${outdoorCount}</div>
          </div>
          <div style="border: 1px solid var(--aurion-border); border-radius: 14px; padding: 14px;">
            <div class="eyebrow">Landscape catalog</div>
            <div style="font-size: 24px; font-weight: 700;">${landscapeCount}</div>
          </div>
        `;
      }

      function renderDemoSummary(payload) {
        const target = document.getElementById("demo-summary");
        const budget = payload?.budget || {};
        const costSummary = payload?.cost_summary || {};
        const documentationSummary = payload?.documentation_summary || {};
        const complianceSummary = payload?.compliance_summary || {};
        const orientation = payload?.orientation || {};
        const regional = budget?.regional_preview || {};
        const topItems = budget?.top_items || [];
        const byCategory = Object.entries((budget?.breakdown || {}).by_category || {}).map(([key, value]) => `
          <div>${key}: R$ ${Number(value?.total_cost || 0).toFixed(2)} | itens ${Number(value?.items || 0)}</div>
        `).join("");
        const abntShowcase = topItems.map((item) => {
          const norms = (item?.abnt_norms_applicable || []).map((value) => `<span class="chip">${value}</span>`).join(" ");
          return `
            <div style="border: 1px solid var(--aurion-border); border-radius: 12px; padding: 10px; margin-top: 8px;">
              <div><strong>${item?.name || item?.id || "Elemento"}</strong></div>
              <div style="font-size: 12px; color: #506176; margin-top: 4px;">
                ${item?.discipline || "n/a"} | SINAPI ${item?.sinapi_code || "n/a"} | composicao ${item?.composition_code || "n/a"} | total R$ ${Number(item?.total || 0).toFixed(2)}
              </div>
              ${item?.fallback_reason ? `<div style="font-size: 12px; color: #9a6700; margin-top: 4px;">Fallback: ${item.fallback_reason}</div>` : ""}
              ${norms ? `<div style="display: flex; gap: 8px; flex-wrap: wrap; margin-top: 8px;">${norms}</div>` : ""}
            </div>
          `;
        }).join("");
        target.innerHTML = `
          <div style="border: 1px solid var(--aurion-border); border-radius: 14px; padding: 14px;">
            <strong>Custo visual</strong>
            <p style="margin: 8px 0 10px;">Subtotal R$ ${Number((budget?.total_cost ?? costSummary?.total_cost) || 0).toFixed(2)} | itens ${Number((budget?.items ?? costSummary?.item_count) || 0)} | status ${budget?.cost_visual_status || costSummary?.status || "n/a"}</p>
            <div style="font-size: 12px; color: #506176;">UF ${regional?.uf || costSummary?.regional_preview?.uf || "n/a"} | mes ${regional?.month || costSummary?.regional_preview?.month || "n/a"} | fallback ${regional?.fallback_mode || "n/a"}</div>
            <div style="margin-top: 8px; font-size: 12px; color: #506176;">${byCategory || "Breakdown indisponivel."}</div>
            ${abntShowcase || '<div style="margin-top: 8px; font-size: 12px; color: #506176;">Itens ABNT/custo ainda nao materializados.</div>'}
          </div>
          <div style="border: 1px solid var(--aurion-border); border-radius: 14px; padding: 14px;">
            <strong>Implantacao</strong>
            <p style="margin: 8px 0 10px;">Fachada ${orientation?.facade_axis_relative_to_true_north_deg ?? "n/a"} graus em relacao ao norte verdadeiro.</p>
            <div style="font-size: 12px; color: #506176;">${orientation?.orientation_story || "Orientacao ainda nao executada."}</div>
          </div>
          <div style="border: 1px solid var(--aurion-border); border-radius: 14px; padding: 14px;">
            <strong>Documentation</strong>
            <p style="margin: 8px 0 10px;">Status ${documentationSummary?.status || "n/a"} | sheets ${Number(documentationSummary?.sheet_count || payload?.documentation?.sheet_count || 0)}</p>
            <div style="font-size: 12px; color: #506176;">Style ${documentationSummary?.style || payload?.documentation?.style || "n/a"} | workflow ${payload?.workflow_closure?.documentation || "n/a"}</div>
          </div>
          <div style="border: 1px solid var(--aurion-border); border-radius: 14px; padding: 14px;">
            <strong>Compliance</strong>
            <p style="margin: 8px 0 10px;">Status ${complianceSummary?.status || payload?.workflow_closure?.compliance || "n/a"} | modulos ${Number((complianceSummary?.modules || []).length)}</p>
            <div style="font-size: 12px; color: #506176;">Workflow ${payload?.workflow_closure?.cost || "n/a"} -> ${payload?.workflow_closure?.documentation || "n/a"} -> ${payload?.workflow_closure?.compliance || "n/a"}</div>
          </div>
        `;
      }

      const editorState = {
        tool: "wall",
        draft: null,
        selection: null,
        drag: null,
        constraints: [],
        walls: [
          { id: "W1", x1: 180, y1: 110, x2: 520, y2: 110 },
          { id: "W2", x1: 520, y1: 110, x2: 520, y2: 290 }
        ]
      };

      function editorPoint(event) {
        const svg = document.getElementById("mini-editor");
        const rect = svg.getBoundingClientRect();
        const scaleX = rect.width > 0 ? 720 / rect.width : 1;
        const scaleY = rect.height > 0 ? 420 / rect.height : 1;
        const rawX = (event.clientX - rect.left) * scaleX;
        const rawY = (event.clientY - rect.top) * scaleY;
        return snapEditorPoint(rawX, rawY);
      }

      function snapEditorPoint(x, y) {
        const candidates = [];
        editorState.walls.forEach((wall) => {
          candidates.push([wall.x1, wall.y1, "endpoint"], [wall.x2, wall.y2, "endpoint"]);
        });
        let best = null;
        candidates.forEach(([px, py, label]) => {
          const distance = Math.hypot(px - x, py - y);
          if (distance <= 18 && (!best || distance < best.distance)) {
            best = { x: px, y: py, label, distance };
          }
        });
        if (best) return best;
        return {
          x: Math.round(x / 24) * 24,
          y: Math.round(y / 24) * 24,
          label: "grid"
        };
      }

      function distanceToWall(point, wall) {
        const vx = wall.x2 - wall.x1;
        const vy = wall.y2 - wall.y1;
        const wx = point.x - wall.x1;
        const wy = point.y - wall.y1;
        const lengthSq = vx * vx + vy * vy || 1;
        const t = Math.max(0, Math.min(1, (wx * vx + wy * vy) / lengthSq));
        const px = wall.x1 + t * vx;
        const py = wall.y1 + t * vy;
        return Math.hypot(point.x - px, point.y - py);
      }

      function findEditorWall(point) {
        return editorState.walls
          .map((wall) => ({ wall, distance: distanceToWall(point, wall) }))
          .filter((item) => item.distance <= 14)
          .sort((a, b) => a.distance - b.distance)[0]?.wall || null;
      }

      function wallLengthLabel(wall) {
        return (Math.hypot(wall.x2 - wall.x1, wall.y2 - wall.y1) / 24).toFixed(2) + " m";
      }

      function wallLengthMeters(wall) {
        return Math.hypot(wall.x2 - wall.x1, wall.y2 - wall.y1) / 24;
      }

      function selectedWall() {
        return editorState.walls.find((wall) => wall.id === editorState.selection) || null;
      }

      function nearestReferenceWall(selectedId) {
        const selected = editorState.walls.find((wall) => wall.id === selectedId);
        if (!selected) return null;
        const selectedMid = { x: (selected.x1 + selected.x2) / 2, y: (selected.y1 + selected.y2) / 2 };
        return editorState.walls
          .filter((wall) => wall.id !== selectedId)
          .map((wall) => ({
            wall,
            distance: Math.hypot((wall.x1 + wall.x2) / 2 - selectedMid.x, (wall.y1 + wall.y2) / 2 - selectedMid.y)
          }))
          .sort((a, b) => a.distance - b.distance)[0]?.wall || null;
      }

      function applyFixedLength(wall, targetLengthM) {
        const dx = wall.x2 - wall.x1;
        const dy = wall.y2 - wall.y1;
        const currentLength = Math.hypot(dx, dy) || 1;
        const scale = Math.max(0.05, targetLengthM * 24) / currentLength;
        wall.x2 = wall.x1 + dx * scale;
        wall.y2 = wall.y1 + dy * scale;
      }

      function applyParallel(referenceWall, targetWall) {
        const refDx = referenceWall.x2 - referenceWall.x1;
        const refDy = referenceWall.y2 - referenceWall.y1;
        const refLength = Math.hypot(refDx, refDy) || 1;
        const targetLength = Math.hypot(targetWall.x2 - targetWall.x1, targetWall.y2 - targetWall.y1) || 1;
        const nx = refDx / refLength;
        const ny = refDy / refLength;
        targetWall.x2 = targetWall.x1 + nx * targetLength;
        targetWall.y2 = targetWall.y1 + ny * targetLength;
      }

      function solveEditorConstraints() {
        const ordered = [...editorState.constraints].sort((left, right) => {
          const priority = { fixed: 0, parallel: 1 };
          return (priority[left.type] ?? 2) - (priority[right.type] ?? 2);
        });

        ordered.forEach((constraint) => {
          const wall = editorState.walls.find((item) => item.id === constraint.wallId);
          if (!wall) return;
          if (constraint.type === "fixed" && Number.isFinite(constraint.lengthM)) {
            applyFixedLength(wall, Number(constraint.lengthM));
            return;
          }
          if (constraint.type === "parallel") {
            const reference = editorState.walls.find((item) => item.id === constraint.referenceId);
            if (reference) {
              applyParallel(reference, wall);
            }
          }
        });
      }

      function upsertConstraint(nextConstraint) {
        const key = nextConstraint.type + "::" + nextConstraint.wallId;
        const filtered = editorState.constraints.filter((constraint) => (constraint.type + "::" + constraint.wallId) !== key);
        editorState.constraints = [...filtered, nextConstraint];
        solveEditorConstraints();
        renderEditor();
      }

      function updateEditorHud() {
        document.getElementById("editor-status").textContent = "Modo: " + editorState.tool;
        document.getElementById("editor-selection").textContent = "Selecao: " + (editorState.selection || "nenhuma");
        const selected = selectedWall();
        document.getElementById("editor-length").textContent = "Comprimento: " + (selected ? wallLengthLabel(selected) : "0.00 m");
        document.getElementById("editor-constraints").textContent = "Constraints: " + editorState.constraints.length;
        document.getElementById("editor-length-input").value = selected ? wallLengthMeters(selected).toFixed(2) : "0.00";
      }

      function renderEditor() {
        const svg = document.getElementById("mini-editor");
        const grid = [];
        for (let x = 0; x <= 720; x += 24) {
          grid.push(`<line x1="${x}" y1="0" x2="${x}" y2="420" stroke="${x === 360 ? "#0f1f33" : "#d8e1ee"}" stroke-width="${x === 360 ? 1.5 : 1}" />`);
        }
        for (let y = 0; y <= 420; y += 24) {
          grid.push(`<line x1="0" y1="${y}" x2="720" y2="${y}" stroke="${y === 210 ? "#0f1f33" : "#d8e1ee"}" stroke-width="${y === 210 ? 1.5 : 1}" />`);
        }

        const walls = editorState.walls.map((wall) => {
          const selected = wall.id === editorState.selection;
          const midX = (wall.x1 + wall.x2) / 2;
          const midY = (wall.y1 + wall.y2) / 2;
          const wallConstraints = editorState.constraints.filter((constraint) => constraint.wallId === wall.id);
          return `
            <g>
              <line x1="${wall.x1}" y1="${wall.y1}" x2="${wall.x2}" y2="${wall.y2}" stroke="${selected ? "#0f766e" : "#1e293b"}" stroke-width="${selected ? 8 : 6}" stroke-linecap="round" />
              <circle cx="${wall.x1}" cy="${wall.y1}" r="${selected ? 6 : 4}" fill="${selected ? "#0f766e" : "#475569"}" />
              <circle cx="${wall.x2}" cy="${wall.y2}" r="${selected ? 6 : 4}" fill="${selected ? "#0f766e" : "#475569"}" />
              <rect x="${midX - 34}" y="${midY - 22}" width="68" height="18" rx="9" fill="white" stroke="#d8e1ee" />
              <text x="${midX}" y="${midY - 9}" text-anchor="middle" font-size="11" fill="#0f1f33">${wallLengthLabel(wall)}</text>
              ${wallConstraints.slice(0, 2).map((constraint, index) => `
                <rect x="${midX - 32}" y="${midY + 4 + index * 18}" width="64" height="16" rx="8" fill="${constraint.type === "fixed" ? "rgba(15,118,110,0.16)" : "rgba(124,58,237,0.16)"}" stroke="${constraint.type === "fixed" ? "#0f766e" : "#7c3aed"}" />
                <text x="${midX}" y="${midY + 16 + index * 18}" text-anchor="middle" font-size="10" fill="#0f1f33">${constraint.type === "fixed" ? "fixed" : "parallel"}</text>
              `).join("")}
            </g>
          `;
        }).join("");

        const draft = editorState.draft && editorState.draft.preview ? `
          <line x1="${editorState.draft.x}" y1="${editorState.draft.y}" x2="${editorState.draft.preview.x}" y2="${editorState.draft.preview.y}" stroke="#f97316" stroke-width="4" stroke-dasharray="10 8" />
        ` : "";

        const ghost = editorState.drag ? (() => {
          const wall = editorState.walls.find((item) => item.id === editorState.drag.wallId);
          if (!wall) return "";
          const dx = editorState.drag.current.x - editorState.drag.origin.x;
          const dy = editorState.drag.current.y - editorState.drag.origin.y;
          const midX = (wall.x1 + wall.x2) / 2 + dx;
          const midY = (wall.y1 + wall.y2) / 2 + dy;
          const tempLength = (Math.hypot(wall.x2 - wall.x1, wall.y2 - wall.y1) / 24).toFixed(2);
          return `
            <line x1="${wall.x1 + dx}" y1="${wall.y1 + dy}" x2="${wall.x2 + dx}" y2="${wall.y2 + dy}" stroke="#14b8a6" stroke-width="4" stroke-dasharray="10 8" />
            <rect x="${midX - 34}" y="${midY - 40}" width="68" height="18" rx="9" fill="white" stroke="#14b8a6" />
            <text x="${midX}" y="${midY - 27}" text-anchor="middle" font-size="11" fill="#0f1f33">${tempLength} m</text>
          `;
        })() : "";

        svg.innerHTML = `
          <rect x="0" y="0" width="720" height="420" fill="transparent" />
          ${grid.join("")}
          <circle cx="360" cy="210" r="7" fill="#fff" stroke="#dc2626" stroke-width="2" />
          <line x1="348" y1="210" x2="372" y2="210" stroke="#dc2626" stroke-width="2" />
          <line x1="360" y1="198" x2="360" y2="222" stroke="#dc2626" stroke-width="2" />
          ${walls}
          ${ghost}
          ${draft}
        `;
        updateEditorHud();
      }

      function setEditorTool(tool) {
        editorState.tool = tool;
        editorState.draft = null;
        document.getElementById("editor-help").textContent =
          tool === "wall"
            ? "Clique duas vezes no canvas para criar uma parede em SAFE MODE."
            : tool === "move"
              ? "Selecione uma parede e arraste para mover com propagacao."
              : "Clique em uma parede para selecionar.";
        document.getElementById("editor-tool-wall").className = tool === "wall" ? "big-button" : "big-button secondary";
        document.getElementById("editor-tool-select").className = tool === "select" ? "big-button" : "big-button secondary";
        document.getElementById("editor-tool-move").className = tool === "move" ? "big-button" : "big-button secondary";
        renderEditor();
      }

      function bindEditor() {
        const svg = document.getElementById("mini-editor");
        svg.addEventListener("click", (event) => {
          const point = editorPoint(event);
          if (editorState.tool === "select") {
            const wall = findEditorWall(point);
            editorState.selection = wall ? wall.id : null;
            renderEditor();
            return;
          }
          if (editorState.tool !== "wall") return;
          if (!editorState.draft) {
            editorState.draft = { x: point.x, y: point.y, preview: point };
            renderEditor();
            return;
          }
          editorState.walls.push({
            id: "W" + (editorState.walls.length + 1),
            x1: editorState.draft.x,
            y1: editorState.draft.y,
            x2: point.x,
            y2: point.y
          });
          editorState.draft = null;
          solveEditorConstraints();
          renderEditor();
        });

        svg.addEventListener("mousemove", (event) => {
          const point = editorPoint(event);
          if (editorState.draft) {
            editorState.draft.preview = point;
            renderEditor();
          }
          if (editorState.drag) {
            editorState.drag.current = point;
            renderEditor();
          }
        });

        svg.addEventListener("mousedown", (event) => {
          if (editorState.tool !== "move") return;
          const point = editorPoint(event);
          const wall = findEditorWall(point);
          if (!wall) return;
          editorState.selection = wall.id;
          editorState.drag = { wallId: wall.id, origin: point, current: point };
          renderEditor();
        });

        window.addEventListener("mouseup", () => {
          if (!editorState.drag) return;
          const wall = editorState.walls.find((item) => item.id === editorState.drag.wallId);
          if (wall) {
            const dx = editorState.drag.current.x - editorState.drag.origin.x;
            const dy = editorState.drag.current.y - editorState.drag.origin.y;
            wall.x1 += dx;
            wall.y1 += dy;
            wall.x2 += dx;
            wall.y2 += dy;
            solveEditorConstraints();
          }
          editorState.drag = null;
          renderEditor();
        });

        document.getElementById("editor-tool-wall").addEventListener("click", () => setEditorTool("wall"));
        document.getElementById("editor-tool-select").addEventListener("click", () => setEditorTool("select"));
        document.getElementById("editor-tool-move").addEventListener("click", () => setEditorTool("move"));
        document.getElementById("editor-constraint-parallel").addEventListener("click", () => {
          const selected = selectedWall();
          const reference = selected ? nearestReferenceWall(selected.id) : null;
          if (!selected || !reference) {
            document.getElementById("editor-help").textContent = "Selecione uma parede com referencia valida para aplicar paralelismo.";
            return;
          }
          upsertConstraint({ type: "parallel", wallId: selected.id, referenceId: reference.id });
          document.getElementById("editor-help").textContent = "Constraint paralela aplicada com propagacao deterministica.";
        });
        document.getElementById("editor-apply-length").addEventListener("click", () => {
          const selected = selectedWall();
          const length = Number(document.getElementById("editor-length-input").value);
          if (!selected || !Number.isFinite(length) || length <= 0.05) {
            document.getElementById("editor-help").textContent = "Selecione uma parede e informe uma cota valida.";
            return;
          }
          upsertConstraint({ type: "fixed", wallId: selected.id, lengthM: length });
          document.getElementById("editor-help").textContent = "Cota fixa aplicada. O drag agora respeita a constraint.";
        });
        renderEditor();
      }

      async function loadProject() {
        const response = await fetch("/api/demo/project");
        const payload = await response.json();
        renderCatalog(payload.catalog_showcase || []);
        renderProjectStory(payload);
        renderDemoSummary(payload);
        renderGuideStatus(1, "Projeto e canvas carregados. Desenhe uma parede, arraste e aplique paralelo.");
        document.getElementById("output").textContent = JSON.stringify(payload, null, 2);
      }

      async function runDemo() {
        const output = document.getElementById("output");
        output.textContent = "Running demo flow...";
        const response = await fetch("/api/demo/run", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({})
        });
        const payload = await response.json();
        lastRunPayload = payload;
        renderDemoSummary(payload);
        renderGuideStatus(2, "Fluxo executado. Revise custo, orientacao e documentacao antes de abrir a prancha.");
        output.textContent = JSON.stringify(payload, null, 2);
      }

      function openEditor() {
        renderGuideStatus(1, "Editor focado. Desenhe uma parede, arraste e aplique paralelo.");
        document.getElementById("mini-editor").scrollIntoView({ behavior: "smooth", block: "center" });
      }

      function openSheet() {
        const pdfUrl = lastRunPayload?.documentation?.pdf_url;
        if (pdfUrl) {
          renderGuideStatus(3, "Prancha tecnica aberta. Use este material para apresentar a saida do produto.");
          window.open(pdfUrl, "_blank", "noopener,noreferrer");
          return;
        }
        renderGuideStatus(2, "Execute a demo primeiro para gerar a prancha tecnica.");
        document.getElementById("output").textContent = "Execute a demo primeiro para gerar a prancha tecnica.";
      }

      bindEditor();
      loadProject();
      document.getElementById("run-demo").addEventListener("click", runDemo);
      document.getElementById("open-editor").addEventListener("click", openEditor);
      document.getElementById("open-sheet").addEventListener("click", openSheet);
    </script>
  </body>
</html>
"""
    return HTMLResponse(html)
