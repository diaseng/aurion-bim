from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any, Dict, List, Optional
import os
import json
import uuid
from pathlib import Path
from datetime import datetime
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import requests

# import shared utils for timestamps, etc.
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "libs"))
from common.engine_module_utils import now_iso as _now_iso
from apps.saturno.mapping_engine import (
    estimate_project_cost,
    get_family_sinapi_coverage_report,
    get_family_sinapi_detail,
    list_family_sinapi_bindings,
    list_supported_sinapi_months,
    list_supported_sinapi_regions,
    resolve_family_sinapi_mapping,
)
from aurion_core import (
    engine_root,
    jobs_root,
    jobs_dir,
    artifacts_dir,
    ensure_dirs,
    write_job,
    find_job,
    JOB_STATUS_QUEUED,
    JOB_STATUS_RUNNING,
    JOB_STATUS_DONE,
    JOB_STATUS_FAILED,
    JOB_STATUSES,
    log,
)

# Import SINAPI modules
try:
    from .sinapi_db import SinapiDB
    from .pricing import PricingResolver, get_resolver
except ImportError:
    from sinapi_db import SinapiDB
    from pricing import PricingResolver, get_resolver

# Import full composition support
try:
    from .sinapi_db_full import SinapiDBFull
    HAS_COMPOSITIONS = True
except ImportError:
    try:
        from sinapi_db_full import SinapiDBFull
        HAS_COMPOSITIONS = True
    except ImportError:
        HAS_COMPOSITIONS = False
        SinapiDBFull = None
# === ENGINE CONFIGURATION ===
ENGINE_NAME = "saturno"          # e.g. "vesta" or "saturno"
VERSION = "1.1.0"                # engine version string with SINAPI support

# resolved paths
ENGINE_DIR = engine_root(ENGINE_NAME)
JOBS_ROOT = jobs_root(ENGINE_NAME)
ARTIFACTS_DIR = artifacts_dir(ENGINE_NAME)

# SINAPI configuration (resolved at runtime)
VESTA_URL = os.getenv("VESTA_URL", "http://127.0.0.1:7010")
DEFAULT_UF = os.getenv("SATURNO_DEFAULT_UF", "SP")
SINAPI_EXPANDED_TABLE_PATH = Path(__file__).with_name("sinapi_expanded_table.json")

# Global SINAPI components (lazy-loaded)
_sinapi_db: Optional[SinapiDB] = None
_pricing_resolver: Optional[PricingResolver] = None
_sinapi_expanded_table_cache: Optional[Dict[str, Any]] = None

_sinapi_db_full: Optional[Any] = None  # SinapiDBFull instance for compositions
BUDGET_STATE_DIR = ENGINE_DIR / "budget_state"

# Price catalog configuration
def _get_price_catalog_path() -> Path:
    """Get price catalog path."""
    aurion_data_dir = Path(os.getenv("AURION_DATA_DIR", str(Path.cwd() / "aurion_data")))
    return aurion_data_dir / "saturno" / "price_catalog.json"

def load_catalog() -> Dict[str, Any]:
    """Load price catalog from disk."""
    catalog_path = _get_price_catalog_path()
    if catalog_path.exists():
        try:
            with open(catalog_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            log(f"[SATURNO] Error loading catalog: {e}")
    # Return default empty catalog
    return {
        "currency": "BRL",
        "items": {}
    }

def save_catalog(catalog: Dict[str, Any]) -> bool:
    """Save price catalog to disk."""
    try:
        catalog_path = _get_price_catalog_path()
        catalog_path.parent.mkdir(parents=True, exist_ok=True)
        with open(catalog_path, 'w', encoding='utf-8') as f:
            json.dump(catalog, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        log(f"[SATURNO] Error saving catalog: {e}")
        return False

def resolve_price(code: str) -> Optional[Dict[str, Any]]:
    """Resolve price for a given code (SINAPI:XXXXXX or CUSTOM:XXXXXX)."""
    catalog = load_catalog()
    items = catalog.get("items", {})
    return items.get(code)


def _load_sinapi_expanded_table() -> Dict[str, Any]:
    global _sinapi_expanded_table_cache
    if _sinapi_expanded_table_cache is not None:
        return _sinapi_expanded_table_cache
    if not SINAPI_EXPANDED_TABLE_PATH.exists():
        _sinapi_expanded_table_cache = {}
        return _sinapi_expanded_table_cache
    try:
        _sinapi_expanded_table_cache = json.loads(SINAPI_EXPANDED_TABLE_PATH.read_text(encoding="utf-8"))
    except Exception as exc:
        log(f"[SATURNO] Error loading expanded SINAPI table: {exc}")
        _sinapi_expanded_table_cache = {}
    return _sinapi_expanded_table_cache


def _find_cost_binding(sinapi_code: Optional[str], category: Optional[str] = None, discipline: Optional[str] = None) -> Optional[Dict[str, Any]]:
    code = str(sinapi_code or "").strip().upper()
    if not code:
        return None
    table = _load_sinapi_expanded_table()
    matches: List[tuple[int, str, Dict[str, Any]]] = []
    normalized_category = str(category or "").strip().lower()
    normalized_discipline = str(discipline or "").strip().lower()
    for binding_id, payload in table.items():
        if str((payload or {}).get("sinapi_code") or "").strip().upper() != code:
            continue
        score = 1
        if normalized_category and str((payload or {}).get("category") or "").strip().lower() == normalized_category:
            score += 4
        elif normalized_category and normalized_category in str(binding_id).lower():
            score += 2
        if normalized_discipline and str((payload or {}).get("discipline") or "").strip().lower() == normalized_discipline:
            score += 2
        matches.append((score, str(binding_id), payload))
    if not matches:
        return None
    matches.sort(key=lambda item: (item[0], item[1]), reverse=True)
    selected = dict(matches[0][2] or {})
    selected["binding_id"] = matches[0][1]
    return selected


def _build_budget_result_item(
    item: Dict[str, Any],
    price_result: Dict[str, Any],
    *,
    month: str,
    uf: str,
) -> Dict[str, Any]:
    qty = float(item.get("qty", 0))
    unit = item.get("unit", "un")
    price = price_result.get("price")
    category = str(item.get("category") or "other")
    discipline = str(item.get("discipline") or ("vesta" if category in {"wall", "slab", "door", "window", "roof", "stair"} else "saturno"))
    binding = _find_cost_binding(item.get("sinapi_code"), category=category, discipline=discipline)
    total = round(qty * price, 2) if price is not None else 0.0
    fallback_reason = None
    if str(price_result.get("source") or "missing") != "sinapi":
        fallback_reason = str(price_result.get("reason") or price_result.get("source") or "fallback")

    return {
        "id": item.get("id"),
        "name": item.get("name"),
        "qty": qty,
        "unit": unit,
        "sinapi_code": item.get("sinapi_code"),
        "price": price,
        "total": total,
        "source": price_result.get("source", "missing"),
        "description": price_result.get("description", ""),
        "category": category,
        "discipline": discipline,
        "composition_code": (binding or {}).get("composition_code"),
        "composition": (binding or {}).get("coefficients") or (binding or {}).get("composition") or [],
        "quantity_method": (binding or {}).get("quantity_method"),
        "abnt_norms_applicable": list((binding or {}).get("abnt_norms_applicable") or []),
        "fallback_reason": fallback_reason,
        "regional_context": {
            "month": month,
            "uf": uf,
            "source": price_result.get("source", "missing"),
        },
    }


def _build_budget_breakdown(result_items: List[Dict[str, Any]]) -> Dict[str, Any]:
    by_category: Dict[str, Dict[str, Any]] = {}
    by_discipline: Dict[str, Dict[str, Any]] = {}
    for item in result_items:
        total = round(float(item.get("total", 0.0) or 0.0), 2)
        category = str(item.get("category") or "other")
        discipline = str(item.get("discipline") or "unknown")
        by_category.setdefault(category, {"total_cost": 0.0, "items": 0})
        by_category[category]["total_cost"] = round(float(by_category[category]["total_cost"]) + total, 2)
        by_category[category]["items"] += 1
        by_discipline.setdefault(discipline, {"total_cost": 0.0, "items": 0})
        by_discipline[discipline]["total_cost"] = round(float(by_discipline[discipline]["total_cost"]) + total, 2)
        by_discipline[discipline]["items"] += 1
    return {"by_category": by_category, "by_discipline": by_discipline}

def _get_sinapi_db_path() -> Path:
    """Get SINAPI database path (resolved at runtime for test monkeypatch)."""
    aurion_data_dir = Path(os.getenv("AURION_DATA_DIR", str(Path.cwd() / "aurion_data")))
    return aurion_data_dir / "sinapi" / "db" / "sinapi.sqlite"


def _budget_snapshot_key(project_id: Optional[str]) -> str:
    """Normalize budget snapshot key to keep per-project state in safe mode."""
    return (project_id or "default").strip() or "default"


def _budget_snapshot_path(project_id: Optional[str]) -> Path:
    ensure_dirs(BUDGET_STATE_DIR)
    return BUDGET_STATE_DIR / f"{_budget_snapshot_key(project_id)}.json"


def _build_budget_quantities(scene: Optional[Dict[str, Any]], result_items: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Extract lightweight quantities for budget versioning."""
    quantities: Dict[str, Any] = {
        "walls": {"count": 0, "area_m2": 0.0},
        "slabs": {"count": 0, "area_m2": 0.0},
        "doors": {"count": 0},
        "windows": {"count": 0},
    }

    if scene:
        walls = scene.get("walls", [])
        slabs = scene.get("slabs", [])
        doors = scene.get("doors", [])
        windows = scene.get("windows", [])
        quantities["walls"]["count"] = len(walls)
        quantities["slabs"]["count"] = len(slabs)
        quantities["doors"]["count"] = len(doors)
        quantities["windows"]["count"] = len(windows)

        wall_area = 0.0
        for wall in walls:
            try:
                wall_area += calc_wall_area_m2(
                    float(wall.get("x1", 0)),
                    float(wall.get("y1", 0)),
                    float(wall.get("x2", 0)),
                    float(wall.get("y2", 0)),
                    float(wall.get("height_m", 3.0)),
                )
            except Exception:
                continue
        quantities["walls"]["area_m2"] = round(wall_area, 6)

        slab_area = 0.0
        for slab in slabs:
            try:
                slab_area += calc_polygon_area_m2(slab.get("polygon", []))
            except Exception:
                continue
        quantities["slabs"]["area_m2"] = round(slab_area, 6)

    for item in result_items:
        category = str(item.get("category") or item.get("id") or "").lower()
        qty = float(item.get("qty", 0) or 0)
        if "wall" in category:
            quantities["walls"]["area_m2"] = round(qty, 6)
        elif "slab" in category:
            quantities["slabs"]["area_m2"] = round(qty, 6)
        elif "door" in category:
            quantities["doors"]["count"] = int(qty)
        elif "window" in category:
            quantities["windows"]["count"] = int(qty)

    return quantities


def _persist_budget_snapshot(
    project_id: Optional[str],
    result: Dict[str, Any],
    scene: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Persist latest budget snapshot for project-aware publish/versioning."""
    snapshot = {
        "schema": "aurion.saturno.budget_snapshot.v1",
        "project_id": project_id,
        "generated_at": result.get("ts", _now_iso()),
        "month": result.get("month"),
        "uf": result.get("uf"),
        "budget_snapshot": result,
        "quantities": _build_budget_quantities(scene, result.get("items", [])),
        "sinapi_refs": sorted(
            {
                str(item.get("sinapi_code"))
                for item in result.get("items", [])
                if item.get("sinapi_code")
            }
        ),
        "total_cost": float(result.get("totals", {}).get("cost_subtotal", 0.0) or 0.0),
    }
    snapshot_path = _budget_snapshot_path(project_id)
    snapshot_path.write_text(json.dumps(snapshot, indent=2, ensure_ascii=False), encoding="utf-8")
    return snapshot


def _load_budget_snapshot(project_id: Optional[str]) -> Optional[Dict[str, Any]]:
    """Load latest persisted budget snapshot for publish/history operations."""
    for candidate in (_budget_snapshot_path(project_id), _budget_snapshot_path(None)):
        if not candidate.exists():
            continue
        try:
            return json.loads(candidate.read_text(encoding="utf-8"))
        except Exception as e:
            log(f"[SATURNO] Error loading budget snapshot {candidate}: {e}")
    return None


def _list_queued_jobs() -> List[str]:
    """List job IDs in the queued folder."""
    q = jobs_dir(ENGINE_NAME, JOB_STATUS_QUEUED)
    if not q.exists():
        return []
    return [p.stem for p in q.glob("*.json")]


def _reset_singletons():
    """Reset global singletons (for testing).

    The various database objects hold open SQLite connections which on
    Windows can prevent temporary directories from being deleted.  Tests
    frequently create ephemeral databases and then monkeypatch
    ``AURION_DATA_DIR``; tearing down those directories fails if the
    connection remains alive.  Previously we merely nulled the globals,
    leaving the underlying ``Connection`` open until garbage-collected.  By
    explicitly calling ``disconnect`` on each and then clearing the reference
    we ensure resources are freed promptly.
    """
    global _sinapi_db, _pricing_resolver
    if _sinapi_db is not None:
        try:
            _sinapi_db.disconnect()
        except Exception:
            pass
    _sinapi_db = None
    _pricing_resolver = None

    global _sinapi_db_full
    if _sinapi_db_full is not None:
        try:
            _sinapi_db_full.disconnect()
        except Exception:
            pass
    _sinapi_db_full = None

def _get_sinapi_db() -> Optional[SinapiDB]:
    """Get or initialize SINAPI database connection."""
    global _sinapi_db
    if _sinapi_db is not None:
        return _sinapi_db

    try:
        db_path = _get_sinapi_db_path()
        if db_path.exists():
            _sinapi_db = SinapiDB(str(db_path))
            _sinapi_db.connect()
            log(f"[SATURNO] SINAPI DB connected: {db_path}")
            return _sinapi_db
        else:
            log(f"[SATURNO] SINAPI DB not found: {db_path}")
            return None
    except Exception as e:
        log(f"[SATURNO] Error initializing SINAPI: {e}")
        return None


def _get_pricing_resolver() -> PricingResolver:
    """Get or initialize pricing resolver."""
    global _pricing_resolver
    if _pricing_resolver is not None:
        return _pricing_resolver
    
    sinapi_db = _get_sinapi_db()
    _pricing_resolver = PricingResolver(sinapi_db=sinapi_db, default_uf=DEFAULT_UF)
    return _pricing_resolver


def _get_sinapi_db_full() -> Optional[Any]:
    """Return a fresh connection to the full SINAPI compositions database.

    For simplicity and test isolation we do **not** cache the instance.  The
    callers are short‑lived HTTP endpoints and closing the connection after
    each request avoids locking the file, which was causing fixture teardown
    failures on Windows.
    """
    if not HAS_COMPOSITIONS:
        return None

    try:
        aurion_data_dir = Path(os.getenv("AURION_DATA_DIR", str(Path.cwd() / "aurion_data")))
        db_path = aurion_data_dir / "saturno" / "saturno.db"
        if not db_path.exists():
            return None
        db_full = SinapiDBFull(str(db_path))
        db_full.connect()
        log(f"[SATURNO] Full SINAPI DB connected: {db_path}")
        return db_full
    except Exception as e:
        log(f"[SATURNO] Error initializing full SINAPI: {e}")
        return None
# ====================================================================
# FastAPI application
# ====================================================================

app = FastAPI(title=f"Aurion {ENGINE_NAME.title()} Engine", version=VERSION)


def init_dirs():
    """Initialize all job status directories and artifacts directory."""
    ensure_dirs(*[jobs_dir(ENGINE_NAME, s) for s in JOB_STATUSES])
    ensure_dirs(ARTIFACTS_DIR)
    log(f"[{ENGINE_NAME.upper()}] initialized: data_dir={ENGINE_DIR}")


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_dirs()
    yield


app.router.lifespan_context = lifespan


# ====================================================================
# Federation endpoints (central model integration)
# ====================================================================

from apps.core.contracts import DisciplineLoadRequest, DisciplineLoadResponse, DisciplinePublishRequest, DisciplinePublishResponse, DisciplineDelta
from apps.core.federation import load_discipline_data, publish_discipline_delta


@app.post("/saturno/projects/{project_id}/publish", response_model=DisciplinePublishResponse)
async def saturno_publish_delta(project_id: str):
    """Publish Saturno budget data as delta to central model."""
    try:
        snapshot = _load_budget_snapshot(project_id)
        delta_payload = {
            "budget_snapshot": snapshot.get("budget_snapshot") if snapshot else None,
            "quantities": snapshot.get("quantities", {}) if snapshot else {},
            "sinapi_refs": snapshot.get("sinapi_refs", []) if snapshot else [],
            "total_cost": snapshot.get("total_cost") if snapshot else 0.0,
            "generated_at": snapshot.get("generated_at") if snapshot else _now_iso(),
        }
        delta = DisciplineDelta(
            discipline="saturno",
            revision_id="",
            operations=[],
            created_at=_now_iso(),
            created_by="saturno",
            timestamp=_now_iso(),
            delta_payload=delta_payload,
        )

        request = DisciplinePublishRequest(
            project_id=project_id,
            discipline="saturno",
            delta=delta
        )

        response = publish_discipline_delta(request)
        return response

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to publish Saturno delta: {str(e)}")


@app.post("/saturno/projects/{project_id}/load", response_model=DisciplineLoadResponse)
async def saturno_load_from_central(project_id: str):
    """Load discipline data from central model (for budget analysis)."""
    try:
        request = DisciplineLoadRequest(
            project_id=project_id,
            discipline="saturno",
            include_geometry=False  # Saturno doesn't need geometry
        )

        response = load_discipline_data(request)
        return response

    except Exception as e:
        raise HTTPException(status_code=404 if "not found" in str(e).lower() else 500,
                          detail=f"Failed to load Saturno data: {str(e)}")


# ====================================================================
# Standard endpoints (health, capabilities, info)
# ====================================================================

@app.get("/capabilities")
async def capabilities():
    """List all capabilities and routes for this engine."""
    return {
        "service": f"engine_{ENGINE_NAME}",
        "version": VERSION,
        "ts": _now_iso(),
        "routes": [
            f"/{ENGINE_NAME}/health (GET)",
            f"/{ENGINE_NAME}/capabilities (GET)",
            f"/{ENGINE_NAME}/info (GET)",
            f"/{ENGINE_NAME}/jobs/submit (POST)",
            f"/{ENGINE_NAME}/jobs/{{job_id}} (GET)",
            f"/{ENGINE_NAME}/jobs/queue (GET)",
            f"/{ENGINE_NAME}/artifacts/{{filename}} (GET)",
            f"/{ENGINE_NAME}/catalog/upsert (POST)",
            f"/{ENGINE_NAME}/budget/from_vesta (POST)",
            f"/{ENGINE_NAME}/budget/from_scene (POST)",
            f"/{ENGINE_NAME}/budget/estimate (POST)",
            f"/{ENGINE_NAME}/sinapi/ingest (POST)",
            f"/{ENGINE_NAME}/sinapi/months (GET)",
            f"/{ENGINE_NAME}/sinapi/regions (GET)",
            f"/{ENGINE_NAME}/sinapi/ufs (GET)",
            f"/{ENGINE_NAME}/sinapi/item/{{code}} (GET)",
            f"/{ENGINE_NAME}/sinapi/price (GET)",
            f"/{ENGINE_NAME}/sinapi/search (GET)",
            f"/{ENGINE_NAME}/sinapi/by-family (GET)",
            f"/{ENGINE_NAME}/sinapi/families (GET)",
            f"/{ENGINE_NAME}/sinapi/family/{{family_type}} (GET)",
            f"/{ENGINE_NAME}/sinapi/coverage/report (GET)",
            f"/{ENGINE_NAME}/sinapi/compositions/search (GET)",
            f"/{ENGINE_NAME}/sinapi/compositions/{{composition_code}} (GET)",
            f"/{ENGINE_NAME}/cost/compute (POST)",
            f"/{ENGINE_NAME}/cost/estimate/from-project (POST)",
        ],
        "data_dir": str(ENGINE_DIR),
        "artifacts_dir": str(ARTIFACTS_DIR),
        "sinapi_available": _get_sinapi_db() is not None,
        "sinapi_db_path": str(_get_sinapi_db_path()),
    }


@app.get(f"/{ENGINE_NAME}/health")
async def health():
    """Health check endpoint."""
    return {"ok": True, "ts": _now_iso()}


@app.get(f"/{ENGINE_NAME}/capabilities")
async def engine_capabilities():
    """Engine-scoped capabilities endpoint."""
    return await capabilities()


@app.get(f"/{ENGINE_NAME}/version")
async def version():
    """Return engine version."""
    return {"service": f"engine_{ENGINE_NAME}", "version": VERSION, "ts": _now_iso()}


@app.get(f"/{ENGINE_NAME}/info")
async def info():
    """Return engine information and configuration."""
    return {
        "service": f"engine_{ENGINE_NAME}",
        "version": VERSION,
        "ts": _now_iso(),
        "data_dir": str(ENGINE_DIR),
        "artifacts_dir": str(ARTIFACTS_DIR),
        "jobs_dir": str(JOBS_ROOT),
    }


@app.get(f"/{ENGINE_NAME}/artifacts/{{filename}}")
async def get_artifact(filename: str):
    """Get artifact file (JSON or other)."""
    try:
        artifact_path = ARTIFACTS_DIR / filename
        if not artifact_path.exists():
            return {"ok": False, "error": f"Artifact not found: {filename}"}
        
        with open(artifact_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        return {"ok": False, "error": str(e)}


# ====================================================================
# Job-related schemas and endpoints
# ====================================================================

class SubmitJobIn(BaseModel):
    kind: str = "noop"
    data: Optional[Dict[str, Any]] = None


@app.post(f"/{ENGINE_NAME}/jobs/submit")
async def submit_job(inp: SubmitJobIn):
    """Submit a new job to the queue."""
    job_id = str(uuid.uuid4())

    # Base job metadata
    job: Dict[str, Any] = {
        "job_id": job_id,
        "status": JOB_STATUS_QUEUED,
        "created_at": _now_iso(),
        "kind": inp.kind,
    }

    job_path = write_job(ENGINE_NAME, job_id, job, status=JOB_STATUS_QUEUED)
    log(f"[{ENGINE_NAME.upper()}] queued job: {job_id}")
    return {"ok": True, "job_id": job_id, "ts": _now_iso()}


@app.get(f"/{ENGINE_NAME}/jobs/{{job_id}}")
async def get_job(job_id: str):
    """Get job status by ID."""
    result = find_job(ENGINE_NAME, job_id)
    if result is None:
        raise HTTPException(status_code=404, detail="job not found")
    status, path, job = result
    job["status"] = status
    if status != JOB_STATUS_DONE:
        job.pop("manifest", None)
    return job


@app.get(f"/{ENGINE_NAME}/jobs/queue")
async def get_queue():
    """List currently queued jobs."""
    queued = _list_queued_jobs()
    return {"queued_jobs": queued, "count": len(queued), "ts": _now_iso()}


# ====================================================================
# Saturno-specific schemas
# ====================================================================

class PricebookItem(BaseModel):
    code: str
    name: str
    unit: str
    unit_cost: float
    category: Optional[str] = None
    description: Optional[str] = None


class EstimateItem(BaseModel):
    code: str
    name: str
    unit: str
    qty: float
    unit_cost: float
    cost: float
    links: Dict[str, Any] = {}


class EstimateOutput(BaseModel):
    ok: bool
    ts: str
    source: str  # "scene_spec" | "ifc"
    totals: Dict[str, Any]
    items: List[EstimateItem]
    notes: List[str] = []


class FromSceneSpecInput(BaseModel):
    scene_spec: Dict[str, Any]


class FromIFCInput(BaseModel):
    ifc_content: Optional[str] = None
    ifc_url: Optional[str] = None


# ====================================================================
# Saturno helper functions
# ====================================================================

PRICEBOOK_PATH = ENGINE_DIR / "pricebook.json"


def load_pricebook() -> Dict[str, PricebookItem]:
    """Load pricebook from file. Returns dict keyed by code."""
    if not PRICEBOOK_PATH.exists():
        # Create default if missing
        _create_default_pricebook()
    
    try:
        data = json.loads(PRICEBOOK_PATH.read_text(encoding="utf-8"))
        items = {}
        for item in data.get("items", []):
            code = item.get("code", "")
            if code:
                items[code] = PricebookItem(**item)
        return items
    except Exception as e:
        log(f"[SATURNO] Error loading pricebook: {e}")
        return {}


def _create_default_pricebook():
    """Create default pricebook if missing."""
    ENGINE_DIR.mkdir(parents=True, exist_ok=True)
    default = {
        "schema": "saturno.pricebook.v1",
        "created_at": _now_iso(),
        "currency": "BRL",
        "items": [
            {
                "code": "SINAPI_001",
                "name": "Parede alvenaria (m2)",
                "category": "wall",
                "unit": "m2",
                "unit_cost": 150.00,
                "description": "Parede de alvenaria com reboco e pintura"
            },
            {
                "code": "SINAPI_002",
                "name": "Laje concreto (m2)",
                "category": "slab",
                "unit": "m2",
                "unit_cost": 200.00,
                "description": "Laje de concreto armado"
            },
            {
                "code": "SINAPI_003",
                "name": "Porta de madeira (un)",
                "category": "door",
                "unit": "un",
                "unit_cost": 500.00,
                "description": "Porta de madeira com dobradiças e fechadura"
            },
            {
                "code": "SINAPI_004",
                "name": "Janela aluminio (un)",
                "category": "window",
                "unit": "un",
                "unit_cost": 300.00,
                "description": "Janela de alumínio com vidro temperado"
            }
        ]
    }
    PRICEBOOK_PATH.write_text(json.dumps(default, indent=2), encoding="utf-8")


def calc_wall_area_m2(x1: float, y1: float, x2: float, y2: float, height: float) -> float:
    """Calculate wall surface area (length × height)."""
    length = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
    return length * height


def calc_polygon_area_m2(polygon: List) -> float:
    """Calculate polygon area using shoelace formula (XY plane)."""
    if len(polygon) < 3:
        return 0.0
    area = 0.0
    for i in range(len(polygon)):
        x1, y1 = polygon[i]
        x2, y2 = polygon[(i + 1) % len(polygon)]
        area += x1 * y2 - x2 * y1
    return abs(area) * 0.5


def estimate_from_scene_spec(scene_spec: Dict[str, Any]) -> EstimateOutput:
    """Calculate estimate from scene_spec."""
    pricebook = load_pricebook()
    items: List[EstimateItem] = []
    notes: List[str] = []
    
    # Process walls
    walls = scene_spec.get("walls", [])
    wall_total_qty = 0.0
    wall_element_ids = []
    
    for wall in walls:
        try:
            x1 = float(wall.get("x1", 0))
            y1 = float(wall.get("y1", 0))
            x2 = float(wall.get("x2", 0))
            y2 = float(wall.get("y2", 0))
            height = float(wall.get("height_m", 3.0))
            wall_id = wall.get("id", "")
            
            area = calc_wall_area_m2(x1, y1, x2, y2, height)
            wall_total_qty += area
            if wall_id:
                wall_element_ids.append(wall_id)
        except Exception as e:
            log(f"[SATURNO] Error processing wall: {e}")
    
    if wall_total_qty > 0:
        code = "SINAPI_001"
        pb_item = pricebook.get(code)
        if pb_item:
            cost = wall_total_qty * pb_item.unit_cost
            items.append(EstimateItem(
                code=code,
                name=pb_item.name,
                unit=pb_item.unit,
                qty=round(wall_total_qty, 2),
                unit_cost=pb_item.unit_cost,
                cost=round(cost, 2),
                links={"element_ids": wall_element_ids}
            ))
    
    # Process slabs
    slabs = scene_spec.get("slabs", [])
    slab_total_qty = 0.0
    slab_element_ids = []
    
    for slab in slabs:
        try:
            polygon = slab.get("polygon", [])
            slab_id = slab.get("id", "")
            area = calc_polygon_area_m2(polygon)
            slab_total_qty += area
            if slab_id:
                slab_element_ids.append(slab_id)
        except Exception as e:
            log(f"[SATURNO] Error processing slab: {e}")
    
    if slab_total_qty > 0:
        code = "SINAPI_002"
        pb_item = pricebook.get(code)
        if pb_item:
            cost = slab_total_qty * pb_item.unit_cost
            items.append(EstimateItem(
                code=code,
                name=pb_item.name,
                unit=pb_item.unit,
                qty=round(slab_total_qty, 2),
                unit_cost=pb_item.unit_cost,
                cost=round(cost, 2),
                links={"element_ids": slab_element_ids}
            ))
    
    # Process doors
    doors = scene_spec.get("doors", [])
    door_count = len(doors)
    door_element_ids = [d.get("id", "") for d in doors if d.get("id")]
    
    if door_count > 0:
        code = "SINAPI_003"
        pb_item = pricebook.get(code)
        if pb_item:
            cost = door_count * pb_item.unit_cost
            items.append(EstimateItem(
                code=code,
                name=pb_item.name,
                unit=pb_item.unit,
                qty=float(door_count),
                unit_cost=pb_item.unit_cost,
                cost=round(cost, 2),
                links={"element_ids": door_element_ids}
            ))
    
    # Process windows
    windows = scene_spec.get("windows", [])
    window_count = len(windows)
    window_element_ids = [w.get("id", "") for w in windows if w.get("id")]
    
    if window_count > 0:
        code = "SINAPI_004"
        pb_item = pricebook.get(code)
        if pb_item:
            cost = window_count * pb_item.unit_cost
            items.append(EstimateItem(
                code=code,
                name=pb_item.name,
                unit=pb_item.unit,
                qty=float(window_count),
                unit_cost=pb_item.unit_cost,
                cost=round(cost, 2),
                links={"element_ids": window_element_ids}
            ))
    
    # Calculate totals
    total_cost = sum(item.cost for item in items)
    
    return EstimateOutput(
        ok=True,
        ts=_now_iso(),
        source="scene_spec",
        totals={"cost_total": round(total_cost, 2), "currency": "BRL"},
        items=items,
        notes=notes
    )


def estimate_from_ifc(ifc_content: str) -> EstimateOutput:
    """Calculate estimate from IFC content (basic parsing)."""
    pricebook = load_pricebook()
    items: List[EstimateItem] = []
    notes: List[str] = ["IFC parsing is basic: counts only"]
    
    # Simple line counting (partial implementation)
    wall_count = ifc_content.count("IfcWall")
    slab_count = ifc_content.count("IfcSlab")
    door_count = ifc_content.count("IfcDoor")
    window_count = ifc_content.count("IfcWindow")
    
    # Assume standard areas/dimensions for IFC counting
    # Walls: average 3.0m height × 4.0m length = 12 m2 per wall
    if wall_count > 0:
        code = "SINAPI_001"
        pb_item = pricebook.get(code)
        if pb_item:
            avg_area_per_wall = 12.0
            qty = wall_count * avg_area_per_wall
            cost = qty * pb_item.unit_cost
            items.append(EstimateItem(
                code=code,
                name=pb_item.name,
                unit=pb_item.unit,
                qty=round(qty, 2),
                unit_cost=pb_item.unit_cost,
                cost=round(cost, 2),
                links={"note": f"Counted {wall_count} IfcWall elements"}
            ))
    
    # Slabs: assume 50 m2 per slab
    if slab_count > 0:
        code = "SINAPI_002"
        pb_item = pricebook.get(code)
        if pb_item:
            avg_area_per_slab = 50.0
            qty = slab_count * avg_area_per_slab
            cost = qty * pb_item.unit_cost
            items.append(EstimateItem(
                code=code,
                name=pb_item.name,
                unit=pb_item.unit,
                qty=round(qty, 2),
                unit_cost=pb_item.unit_cost,
                cost=round(cost, 2),
                links={"note": f"Counted {slab_count} IfcSlab elements"}
            ))
    
    # Doors (unit count)
    if door_count > 0:
        code = "SINAPI_003"
        pb_item = pricebook.get(code)
        if pb_item:
            cost = door_count * pb_item.unit_cost
            items.append(EstimateItem(
                code=code,
                name=pb_item.name,
                unit=pb_item.unit,
                qty=float(door_count),
                unit_cost=pb_item.unit_cost,
                cost=round(cost, 2),
                links={"note": f"Counted {door_count} IfcDoor elements"}
            ))
    
    # Windows (unit count)
    if window_count > 0:
        code = "SINAPI_004"
        pb_item = pricebook.get(code)
        if pb_item:
            cost = window_count * pb_item.unit_cost
            items.append(EstimateItem(
                code=code,
                name=pb_item.name,
                unit=pb_item.unit,
                qty=float(window_count),
                unit_cost=pb_item.unit_cost,
                cost=round(cost, 2),
                links={"note": f"Counted {window_count} IfcWindow elements"}
            ))
    
    # Calculate totals
    total_cost = sum(item.cost for item in items)
    
    return EstimateOutput(
        ok=True,
        ts=_now_iso(),
        source="ifc",
        totals={"cost_total": round(total_cost, 2), "currency": "BRL"},
        items=items,
        notes=notes
    )


# ====================================================================
# Engine-specific routes
# ====================================================================

@app.get(f"/{ENGINE_NAME}/pricebook")
async def get_pricebook():
    """Retrieve current pricebook."""
    pricebook = load_pricebook()
    items = [item.model_dump() for item in pricebook.values()]
    return {
        "ok": True,
        "ts": _now_iso(),
        "schema": "saturno.pricebook.v1",
        "currency": "BRL",
        "items": items,
        "count": len(items)
    }


@app.post(f"/{ENGINE_NAME}/estimate/from_scene_spec")
async def estimate_from_scene_spec_endpoint(inp: FromSceneSpecInput):
    """Estimate cost from scene_spec JSON."""
    try:
        result = estimate_from_scene_spec(inp.scene_spec)
        return result.model_dump()
    except Exception as e:
        log(f"[SATURNO] Error in from_scene_spec: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@app.post(f"/{ENGINE_NAME}/estimate/from_ifc")
async def estimate_from_ifc_endpoint(inp: FromIFCInput):
    """Estimate cost from IFC content (basic parsing)."""
    try:
        if not inp.ifc_content and not inp.ifc_url:
            raise ValueError("Either ifc_content or ifc_url must be provided")
        
        ifc_text = inp.ifc_content or ""
        
        # If URL provided, log it for future async fetching
        if inp.ifc_url:
            log(f"[SATURNO] IFC URL provided (not fetched): {inp.ifc_url}")
        
        result = estimate_from_ifc(ifc_text)
        return result.model_dump()
    except Exception as e:
        log(f"[SATURNO] Error in from_ifc: {e}")
        raise HTTPException(status_code=400, detail=str(e))


# ====================================================================
# SINAPI Integration Endpoints (NEW)
# ====================================================================

class SinapiIngestInput(BaseModel):
    """Ingest SINAPI data from folder."""
    folder_path: Optional[str] = None    # Path to XLSX folder, auto-detected if None
    month: Optional[str] = None          # YYYY-MM, auto-detected from folder name if possible
    uf: Optional[str] = None             # State code, auto-detected from filenames if possible


class SinapiPriceQuery(BaseModel):
    """Query SINAPI price by code."""
    month: Optional[str] = None  # YYYY-MM, defaults to current month
    uf: Optional[str] = None     # State code, defaults to DEFAULT_UF
    code: str                     # SINAPI code


class SinapiSearchQuery(BaseModel):
    """Search SINAPI items."""
    q: str                        # Search term
    month: Optional[str] = None
    uf: Optional[str] = None
    limit: int = 20


class BudgetFromVestaInput(BaseModel):
    """Request for budget calculation from Vesta scene."""
    month: Optional[str] = None
    uf: Optional[str] = None
    project_id: Optional[str] = None
    scene: Optional[Dict[str, Any]] = None  # If provided, use directly
    items: Optional[List[Dict[str, Any]]] = None  # If provided, use directly (budget items)


class CatalogUpsertInput(BaseModel):
    """Upsert price catalog items."""
    items: Dict[str, Dict[str, Any]]  # code -> {unit, unit_price, label}


class BudgetEstimateInput(BaseModel):
    """Direct budget estimation from items."""
    items: List[Dict[str, Any]]  # [{code, quantity, label?}]


class BudgetEstimateResponse(BaseModel):
    """Budget estimation response."""
    ok: bool
    total: float
    currency: str
    line_items: List[Dict[str, Any]]
    missing: List[str]
    notes: List[str] = []


class ProjectCostEstimateInput(BaseModel):
    """Project-level cost estimate using unified revision-aware elements."""
    project_id: str
    revision_id: Optional[str] = None
    month: Optional[str] = None
    uf: Optional[str] = None


# ===== COMPOSITION/COST MODELS =====

class CompositionSearchQuery(BaseModel):
    """Search for compositions."""
    q: str  # Search term
    month: Optional[str] = None
    limit: int = 50


class CompositionBreakdownRequest(BaseModel):
    """Request composition cost breakdown."""
    month: str               # YYYY-MM
    uf: str                  # State code
    composition_code: str    # Composition code
    quantity: float = 1.0    # Quantity to multiply unit cost


class CompositionBreakdownItem(BaseModel):
    """Item in composition breakdown."""
    item_code: str
    description: Optional[str] = None
    coefficient: float
    unit: str
    unit_price: Optional[float] = None
    subtotal: float
    item_kind: str = "insumo"


class CompositionBreakdownResponse(BaseModel):
    """Cost breakdown for a composition."""
    ok: bool
    composition_code: str
    description: Optional[str] = None
    unit: str
    total_cost: float
    items: List[CompositionBreakdownItem]
    missing_items: List[str] = []
    notes: List[str] = []


class BudgetLineItem(BaseModel):
    """Individual budget line based on composition."""
    composition_code: str
    qty: float
    label: Optional[str] = None
    overrides: Optional[Dict[str, float]] = None  # Override prices per item_code


# Explicit rebuild avoids edge cases when the module is loaded dynamically in tests.
for _model in (
    PricebookItem,
    EstimateItem,
    EstimateOutput,
    FromSceneSpecInput,
    FromIFCInput,
    SinapiIngestInput,
    SinapiPriceQuery,
    SinapiSearchQuery,
    BudgetFromVestaInput,
    CatalogUpsertInput,
    BudgetEstimateInput,
    BudgetEstimateResponse,
    ProjectCostEstimateInput,
    CompositionSearchQuery,
    CompositionBreakdownRequest,
    CompositionBreakdownItem,
    CompositionBreakdownResponse,
    BudgetLineItem,
):
    _model.model_rebuild()

# ====================================================================
# New SINAPI endpoints (months, ufs, item, ingest)
# ====================================================================

@app.post(f"/{ENGINE_NAME}/sinapi/ingest")
async def sinapi_ingest(inp: SinapiIngestInput):
    """
    Ingest SINAPI data from XLSX folder.
    
    Request body:
      - folder_path: Optional path to XLSX folder (default: auto-detect)
      - month: Optional YYYY-MM (default: auto-detect from folder name)
      - uf: Optional UF code (default: auto-detect from filenames)
    
    Returns:
      {
        ok: bool,
        ts: ISO timestamp,
        month: str,
        uf: str,
        rows_ingested: int,
        details: {...}
      }
    """
    try:
        # For now, return placeholder (actual ingestion via tools/sinapi_ingest.py)
        return {
            "ok": True,
            "ts": _now_iso(),
            "month": inp.month or "2026-01",
            "uf": inp.uf or "SP",
            "rows_ingested": 0,
            "details": "Ingest via tools/sinapi_ingest.py --month {} --uf {}".format(
                inp.month or "2026-01",
                inp.uf or "SP"
            ),
            "note": "Use tools/sinapi_ingest.py for production ingest; this endpoint is metadata-only"
        }
    except Exception as e:
        log(f"[SATURNO] Error in ingest: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get(f"/{ENGINE_NAME}/sinapi/months")
async def sinapi_list_months():
    """
    List all months available in SINAPI database.
    
    Returns:
      {
        ok: bool,
        ts: ISO timestamp,
        months: [YYYY-MM, ...],
        count: int
      }
    """
    try:
        db = _get_sinapi_db()
        months = db.list_months() if db is not None and hasattr(db, "list_months") else []
        months = [str(item) for item in (months or []) if str(item).strip()]
        fallback_months = [str(item.get("month")) for item in list_supported_sinapi_months() if item.get("month")]
        if not months or months == ["sample"]:
            months = list(dict.fromkeys(fallback_months + months))
        return {
            "ok": True,
            "ts": _now_iso(),
            "months": months,
            "count": len(months),
            "status": "fallback" if months == fallback_months or "sample" in months else "ok",
            "source": "aurion.safe_mode.regionalized" if "2026-03" in months else "sinapi_db",
        }
    except Exception as e:
        log(f"[SATURNO] Error listing months: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get(f"/{ENGINE_NAME}/sinapi/ufs")
async def sinapi_list_ufs(month: Optional[str] = None):
    """
    List all UFs (states) available for a given month.
    
    Query params:
      - month: YYYY-MM (required)
    
    Returns:
      {
        ok: bool,
        ts: ISO timestamp,
        month: str,
        ufs: [UF, ...],
        count: int
      }
    """
    try:
        if not month:
            raise HTTPException(status_code=400, detail="month parameter is required")
        db = _get_sinapi_db()
        ufs = db.list_ufs(month) if db is not None and hasattr(db, "list_ufs") else []
        ufs = [str(item) for item in (ufs or []) if str(item).strip()]
        if not ufs:
            ufs = [str(item.get("uf")) for item in list_supported_sinapi_regions() if item.get("uf")]
        result = {
            "ok": True,
            "ts": _now_iso(),
            "month": month,
            "ufs": ufs,
            "count": len(ufs),
            "status": "fallback" if db is None or not getattr(db, "list_ufs", None) or not db.list_ufs(month) else "ok",
            "source": "aurion.safe_mode.regionalized" if db is None or not db.list_ufs(month) else "sinapi_db",
        }
        return result
    except HTTPException:
        raise
    except Exception as e:
        log(f"[SATURNO] Error listing UFs: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get(f"/{ENGINE_NAME}/sinapi/regions")
async def sinapi_list_regions():
    """List supported regional pricing profiles for SAFE MODE regionalization."""
    items = list_supported_sinapi_regions()
    return {
        "ok": True,
        "ts": _now_iso(),
        "status": "fallback",
        "source": "aurion.safe_mode.regionalized",
        "regions": items,
        "ufs": [str(item.get("uf")) for item in items if item.get("uf")],
        "count": len(items),
    }


@app.get(f"/{ENGINE_NAME}/sinapi/item/{{code}}")
async def sinapi_get_item(code: str, month: Optional[str] = None, uf: Optional[str] = None):
    """
    Get single item by SINAPI code.
    
    Path params:
      - code: SINAPI item code
    
    Query params:
      - month: YYYY-MM (default: current month)
      - uf: State code (default: DEFAULT_UF)
    
    Returns:
      {
        ok: bool,
        ts: ISO timestamp,
        code: str,
        month: str,
        uf: str,
        item: {code, type, description, unit, price, source_file}  or null if not found
      }
    """
    try:
        if not code:
            raise HTTPException(status_code=400, detail="code parameter is required")
        
        if month is None:
            month = datetime.now().strftime("%Y-%m")
        if uf is None:
            uf = DEFAULT_UF
        
        db = _get_sinapi_db()
        if db is None:
            return {
                "ok": False,
                "ts": _now_iso(),
                "code": code,
                "month": month,
                "uf": uf,
                "item": None,
                "error": "SINAPI database not initialized"
            }
        
        item = db.get_item(code, month, uf) if hasattr(db, 'get_item') else None
        
        return {
            "ok": item is not None,
            "ts": _now_iso(),
            "code": code,
            "month": month,
            "uf": uf,
            "item": item
        }
    except HTTPException:
        raise
    except Exception as e:
        log(f"[SATURNO] Error getting item {code}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get(f"/{ENGINE_NAME}/sinapi/price")
async def sinapi_get_price(month: Optional[str] = None, uf: Optional[str] = None, code: str = ""):
    """
    Get price from SINAPI database.
    
    Query params:
      - month: YYYY-MM (default: current month)
      - uf: State code (default: DEFAULT_UF)
      - code: SINAPI code (required)
    """
    if not code:
        raise HTTPException(status_code=400, detail="code parameter is required")
    
    if month is None:
        month = datetime.now().strftime("%Y-%m")
    if uf is None:
        uf = DEFAULT_UF
    
    resolver = _get_pricing_resolver()
    
    result = resolver.get_effective_price(
        item={"sinapi_code": code},
        month=month,
        uf=uf
    )
    
    return {
        "ok": result.get("found", False),
        "ts": _now_iso(),
        "code": code,
        "month": month,
        "uf": uf,
        **result
    }


@app.get(f"/{ENGINE_NAME}/sinapi/search")
async def sinapi_search(q: str = "", month: Optional[str] = None, uf: Optional[str] = None, limit: int = 20):
    """
    Search SINAPI database by keyword.
    
    Query params:
      - q: Search term (required)
      - month: YYYY-MM
      - uf: State code
      - limit: Max results (default: 20)
    """
    if not q:
        raise HTTPException(status_code=400, detail="q parameter is required")
    
    if month is None:
        month = datetime.now().strftime("%Y-%m")
    if uf is None:
        uf = DEFAULT_UF
    
    resolver = _get_pricing_resolver()
    results = resolver.search_sinapi(term=q, month=month, uf=uf, limit=limit)
    
    return {
        "ok": True,
        "ts": _now_iso(),
        "query": q,
        "month": month,
        "uf": uf,
        "count": len(results),
        "items": results
    }


@app.get(f"/{ENGINE_NAME}/sinapi/by-family")
async def sinapi_by_family(
    family_id: str = "",
    discipline: Optional[str] = None,
    category: Optional[str] = None,
    uf: Optional[str] = None,
    month: Optional[str] = None,
):
    """Resolve SINAPI/cost bindings for a given family identifier."""
    if not family_id:
        raise HTTPException(status_code=400, detail="family_id parameter is required")

    binding = resolve_family_sinapi_mapping(
        discipline=discipline,
        category=category,
        family_type=family_id,
        uf=uf,
        month=month,
    )
    return {
        "ok": True,
        "ts": _now_iso(),
        "family_id": family_id,
        "discipline": discipline,
        "category": category,
        "uf": uf,
        "month": month,
        "binding": binding,
        "applicable": bool(binding.get("sinapi_code")),
    }


@app.get(f"/{ENGINE_NAME}/sinapi/families")
async def sinapi_families(
    discipline: Optional[str] = None,
    category: Optional[str] = None,
    q: str = "",
    uf: Optional[str] = None,
    month: Optional[str] = None,
    limit: int = 200,
):
    """List expanded SINAPI families with optional discipline/category filtering."""
    families = list_family_sinapi_bindings(
        discipline=discipline,
        category=category,
        query=q,
        uf=uf,
        month=month,
        limit=limit,
    )
    return {
        "ok": True,
        "ts": _now_iso(),
        "discipline": discipline,
        "category": category,
        "query": q,
        "uf": uf,
        "month": month,
        "count": len(families),
        "items": families,
    }


@app.get(f"/{ENGINE_NAME}/sinapi/family/{{family_type}}")
async def sinapi_family_detail(
    family_type: str,
    uf: Optional[str] = None,
    month: Optional[str] = None,
):
    """Return the normalized expanded SINAPI detail for a family type."""
    detail = get_family_sinapi_detail(family_type, uf=uf, month=month)
    if not detail:
        raise HTTPException(status_code=404, detail=f"Family {family_type} not found")
    return {
        "ok": True,
        "ts": _now_iso(),
        "family_type": family_type,
        "uf": uf,
        "month": month,
        "item": detail,
    }


@app.get(f"/{ENGINE_NAME}/sinapi/coverage/report")
async def sinapi_coverage_report():
    """Return aggregate coverage metrics for SINAPI family mappings."""
    report = get_family_sinapi_coverage_report()
    return {
        "ok": True,
        "ts": _now_iso(),
        **report,
    }


@app.get(f"/{ENGINE_NAME}/sinapi/status")
async def sinapi_status():
    """
    Get SINAPI database status and latest available period.
    
    Returns:
      {
        ok: bool,
        ts: ISO timestamp,
        available: bool,
        latest_period: str (YYYY-MM) or null,
        db_path: str,
      }
    """
    try:
        # Check for latest pointer
        aurion_data_dir = Path(os.getenv("AURION_DATA_DIR", str(Path.cwd() / "aurion_data")))
        latest_pointer_path = aurion_data_dir / "saturno" / "sinapi" / "latest" / "latest.json"
        
        latest_period = None
        if latest_pointer_path.exists():
            try:
                with open(latest_pointer_path, 'r', encoding='utf-8') as f:
                    latest_data = json.load(f)
                    latest_period = latest_data.get("period")
            except Exception:
                pass
        
        db = _get_sinapi_db()
        db_available = db is not None
        
        return {
            "ok": True,
            "ts": _now_iso(),
            "available": db_available,
            "latest_period": latest_period,
            "db_path": str(_get_sinapi_db_path()),
        }
    except Exception as e:
        log(f"[SATURNO] Error getting SINAPI status: {e}")
        return {
            "ok": False,
            "ts": _now_iso(),
            "available": False,
            "latest_period": None,
            "error": str(e),
        }


@app.post(f"/{ENGINE_NAME}/sinapi/reload")
async def sinapi_reload():
    """
    Reload SINAPI database from disk (clear cache, reconnect).
    
    Returns:
      {
        ok: bool,
        ts: ISO timestamp,
        message: str,
      }
    """
    try:
        _reset_singletons()
        
        # Reconnect
        db = _get_sinapi_db()
        
        return {
            "ok": db is not None,
            "ts": _now_iso(),
            "message": "SINAPI database reloaded" if db else "No database found",
        }
    except Exception as e:
        log(f"[SATURNO] Error reloading SINAPI: {e}")
        return {
            "ok": False,
            "ts": _now_iso(),
            "error": str(e),
        }


# ====================================================================
# Composition-based Cost Endpoints (NEW)
# ====================================================================

def compute_composition_cost(month: str, uf: str, composition_code: str, quantity: float = 1.0) -> Dict[str, Any]:
    """Compute composition cost (helper).

    Returns structure:
    {
      composition_code,
      unit_cost,
      quantity,
      total_cost,
      items: [{item_code, coefficient, price, subtotal}],
      missing_prices: [...]
    }
    """
    db_full = _get_sinapi_db_full()
    if db_full is None:
        return {
            "ok": False,
            "composition_code": composition_code,
            "unit_cost": 0.0,
            "quantity": quantity,
            "total_cost": 0.0,
            "items": [],
            "missing_prices": [],
            "error": "Compositions database not available"
        }

    breakdown = db_full.compute_composition_cost(month, composition_code, uf)
    # disconnect promptly to release file lock
    try:
        db_full.disconnect()
    except Exception:
        pass
    unit_cost = float(breakdown.get("total_cost", 0.0)) if breakdown.get("ok", False) else 0.0
    total_cost = round(unit_cost * float(quantity), 2)

    items = []
    for it in breakdown.get("items", []):
        items.append({
            "item_code": it.get("item_code"),
            "coefficient": it.get("coefficient"),
            "price": it.get("unit_price"),
            "subtotal": it.get("subtotal")
        })

    return {
        "ok": breakdown.get("ok", False),
        "composition_code": composition_code,
        "unit_cost": round(unit_cost, 2),
        "quantity": float(quantity),
        "total_cost": total_cost,
        "items": items,
        "missing_prices": breakdown.get("missing_items", []),
    }

@app.get(f"/{ENGINE_NAME}/sinapi/compositions/search")
async def search_compositions(
    q: str = "",
    month: Optional[str] = None,
    limit: int = 50
):
    """Search compositions by keyword."""
    if not q:
        raise HTTPException(status_code=400, detail="q parameter is required")

    if month is None:
        month = datetime.now().strftime("%Y-%m")

    db_full = _get_sinapi_db_full()
    if db_full is None:
        return {
            "ok": False,
            "ts": _now_iso(),
            "query": q,
            "month": month,
            "count": 0,
            "items": [],
            "error": "Compositions database not available"
        }

    compositions = db_full.search_compositions(q, month, limit=limit)
    try:
        db_full.disconnect()
    except Exception:
        pass
    return {
        "ok": True,
        "ts": _now_iso(),
        "query": q,
        "month": month,
        "count": len(compositions),
        "items": compositions
    }


@app.get(f"/{ENGINE_NAME}/sinapi/compositions/{{composition_code}}")
async def get_composition_detail(
    composition_code: str,
    month: Optional[str] = None,
    uf: Optional[str] = None
):
    """Get composition details with cost breakdown."""
    if month is None:
        month = datetime.now().strftime("%Y-%m")
    if uf is None:
        uf = DEFAULT_UF

    db_full = _get_sinapi_db_full()
    if db_full is None:
        return {
            "ok": False,
            "ts": _now_iso(),
            "composition_code": composition_code,
            "month": month,
            "uf": uf,
            "error": "Compositions database not available"
        }

    breakdown = db_full.compute_composition_cost(month, composition_code, uf)
    try:
        db_full.disconnect()
    except Exception:
        pass
    return {
        "ok": breakdown.get("ok", False),
        "ts": _now_iso(),
        "composition_code": composition_code,
        "month": month,
        "uf": uf,
        "description": breakdown.get("description"),
        "unit": breakdown.get("unit"),
        "total_cost_per_unit": breakdown.get("total_cost", 0.0),
        "items": breakdown.get("items", []),
        "missing_items": breakdown.get("missing_items", []),
        "notes": breakdown.get("notes", [])
    }


@app.post(f"/{ENGINE_NAME}/cost/compute")
async def compute_composition_cost_endpoint(req: CompositionBreakdownRequest):
    """Compute cost for a composition."""
    db_full = _get_sinapi_db_full()
    if db_full is None:
        return {
            "ok": False,
            "ts": _now_iso(),
            "composition_code": req.composition_code,
            "error": "Compositions database not available"
        }
    # Use DB helper to compute per-unit breakdown
    breakdown = db_full.compute_composition_cost(req.month, req.composition_code, req.uf)
    try:
        db_full.disconnect()
    except Exception:
        pass

    unit_cost = float(breakdown.get("total_cost", 0.0)) if breakdown.get("ok", False) else 0.0
    quantity = float(req.quantity or 1.0)
    total_cost = round(unit_cost * quantity, 2)

    # Normalize items to requested simplified shape
    items = []
    for it in breakdown.get("items", []):
        items.append({
            "item_code": it.get("item_code"),
            "coefficient": it.get("coefficient"),
            "price": it.get("unit_price"),
            "subtotal": it.get("subtotal")
        })

    return {
        "ok": breakdown.get("ok", False),
        "ts": _now_iso(),
        "month": req.month,
        "uf": req.uf,
        "composition_code": req.composition_code,
        "unit_cost": round(unit_cost, 2),
        "quantity": quantity,
        "total_cost_per_unit": total_cost,
        "items": items,
        "missing_items": breakdown.get("missing_items", []),
        "notes": breakdown.get("notes", [])
    }


@app.post(f"/{ENGINE_NAME}/budget/from_vesta")
async def budget_from_vesta(inp: BudgetFromVestaInput):
    """
    Generate budget from Vesta scene or budget items list.
    
    If scene is not provided, fetches from Vesta via /vesta/scene/summary.
    Maps quantities to budget items and resolves prices via SINAPI/fallback.
    
    Returns:
      {
        ok, ts, month, uf,
        totals: {cost_subtotal, missing_prices_count},
        items: [{id, name, qty, unit, sinapi_code, price, total, source}, ...],
        notes: [warnings]
      }
    """
    try:
        month = inp.month or datetime.now().strftime("%Y-%m")
        uf = inp.uf or DEFAULT_UF
        resolver = _get_pricing_resolver()
        
        # Step 1: Get quantities (from scene or Vesta)
        scene = inp.scene
        if scene is None and inp.items is None:
            # Try to fetch from Vesta
            try:
                vesta_response = requests.get(
                    f"{VESTA_URL}/vesta/scene/summary",
                    timeout=5
                )
                if vesta_response.status_code == 200:
                    scene = vesta_response.json().get("scene", {})
                    log(f"[SATURNO] Fetched scene from Vesta")
                else:
                    log(f"[SATURNO] Vesta returned {vesta_response.status_code}")
            except Exception as e:
                log(f"[SATURNO] Could not fetch from Vesta: {e}")
                raise HTTPException(status_code=400, detail="No scene/items provided and Vesta unavailable")
        
        # Step 2: Build budget items from scene or use provided items
        budget_items: List[Dict[str, Any]] = []
        notes: List[str] = []
        
        if scene:
            # Map scene quantities to budget items
            walls = scene.get("walls", [])
            slabs = scene.get("slabs", [])
            doors = scene.get("doors", [])
            windows = scene.get("windows", [])
            
            # Calculate wall area
            wall_area = 0.0
            for w in walls:
                try:
                    x1 = float(w.get("x1", 0))
                    y1 = float(w.get("y1", 0))
                    x2 = float(w.get("x2", 0))
                    y2 = float(w.get("y2", 0))
                    height = float(w.get("height_m", 3.0))
                    wall_area += calc_wall_area_m2(x1, y1, x2, y2, height)
                except Exception as e:
                    log(f"[SATURNO] Error calculating wall area: {e}")
            
            if wall_area > 0:
                budget_items.append({
                    "id": "budget_walls",
                    "name": "Walls (Area)",
                    "qty": round(wall_area, 2),
                    "unit": "m2",
                    "sinapi_code": "SINAPI_001",
                    "category": "wall"
                })
            
            # Calculate slab area
            slab_area = 0.0
            for s in slabs:
                try:
                    polygon = s.get("polygon", [])
                    slab_area += calc_polygon_area_m2(polygon)
                except Exception as e:
                    log(f"[SATURNO] Error calculating slab area: {e}")
            
            if slab_area > 0:
                budget_items.append({
                    "id": "budget_slabs",
                    "name": "Slabs (Area)",
                    "qty": round(slab_area, 2),
                    "unit": "m2",
                    "sinapi_code": "SINAPI_002",
                    "category": "slab"
                })
            
            # Count doors
            door_count = len(doors)
            if door_count > 0:
                budget_items.append({
                    "id": "budget_doors",
                    "name": "Doors (Units)",
                    "qty": float(door_count),
                    "unit": "un",
                    "sinapi_code": "SINAPI_003",
                    "category": "door"
                })
            
            # Count windows
            window_count = len(windows)
            if window_count > 0:
                budget_items.append({
                    "id": "budget_windows",
                    "name": "Windows (Units)",
                    "qty": float(window_count),
                    "unit": "un",
                    "sinapi_code": "SINAPI_004",
                    "category": "window"
                })
        
        elif inp.items:
            budget_items = inp.items
        
        # Step 3: Resolve prices for each item
        result_items: List[Dict[str, Any]] = []
        cost_subtotal = 0.0
        missing_prices_count = 0
        
        for item in budget_items:
            price_result = resolver.get_effective_price(
                item=item,
                month=month,
                uf=uf
            )

            result_item = _build_budget_result_item(item, price_result, month=month, uf=uf)
            result_items.append(result_item)
            
            if result_item.get("price") is not None:
                cost_subtotal += float(result_item.get("qty", 0.0)) * float(result_item.get("price", 0.0))
            else:
                missing_prices_count += 1
                notes.append(f"Missing price: {item.get('id')} ({item.get('sinapi_code')})")
        
        breakdown = _build_budget_breakdown(result_items)
        result = {
            "ok": True,
            "ts": _now_iso(),
            "month": month,
            "uf": uf,
            "totals": {
                "cost_subtotal": round(cost_subtotal, 2),
                "missing_prices_count": missing_prices_count,
                "currency": "BRL"
            },
            "items": result_items,
            "breakdown": breakdown,
            "regional_preview": {
                "uf": uf,
                "month": month,
                "sinapi_available": resolver.is_sinapi_available,
                "fallback_mode": "explicit" if missing_prices_count > 0 else "clean",
                "source_priority": ["sinapi", "custom", "fallback_catalog", "missing"],
            },
            "cost_visual_status": "pass" if result_items and cost_subtotal > 0 else "warn",
            "notes": notes,
            "sinapi_available": resolver.is_sinapi_available
        }
        _persist_budget_snapshot(inp.project_id, result, scene=scene)
        return result
    
    except HTTPException:
        raise
    except Exception as e:
        log(f"[SATURNO] Error in budget_from_vesta: {e}")
        raise HTTPException(status_code=500, detail=str(e))


class BudgetFromSceneInput(BaseModel):
    """Request for budget calculation from current Vesta scene."""
    month: Optional[str] = None  # e.g. "2024-01"
    uf: Optional[str] = None     # e.g. "SP"
    project_id: Optional[str] = None


BudgetFromSceneInput.model_rebuild()


@app.post(f"/{ENGINE_NAME}/budget/from_scene")
async def budget_from_scene(inp: BudgetFromSceneInput):
    """
    Calculate budget from current Vesta scene and save to budget_live.json artifact.

    Fetches quantities from Vesta, calculates budget, and persists to artifacts/budget_live.json.
    Triggered automatically when scene is updated.

    Returns:
      {
        ok, ts, month, uf,
        totals: {cost_subtotal, missing_prices_count},
        items: [{id, name, qty, unit, sinapi_code, price, total, source}, ...],
        notes: [warnings],
        artifact_path: "budget_live.json"
      }
    """
    try:
        month = inp.month or datetime.now().strftime("%Y-%m")
        uf = inp.uf or DEFAULT_UF
        resolver = _get_pricing_resolver()

        # Step 1: Fetch quantities from Vesta
        try:
            vesta_response = requests.get(
                f"{VESTA_URL}/vesta/scene/quantities",
                timeout=5
            )
            if vesta_response.status_code != 200:
                raise HTTPException(status_code=400, detail=f"Vesta returned {vesta_response.status_code}")
            quantities = vesta_response.json()
            log(f"[SATURNO] Fetched quantities from Vesta")
        except Exception as e:
            log(f"[SATURNO] Could not fetch quantities from Vesta: {e}")
            raise HTTPException(status_code=400, detail="Could not fetch quantities from Vesta")

        # Step 2: Build budget items from quantities
        budget_items: List[Dict[str, Any]] = []
        notes: List[str] = []

        # Wall area
        wall_area = quantities.get("walls", {}).get("area_m2", 0.0)
        if wall_area > 0:
            budget_items.append({
                "id": "budget_walls",
                "name": "Walls (Area)",
                "qty": round(wall_area, 2),
                "unit": "m2",
                "sinapi_code": "SINAPI_001",
                "category": "wall"
            })

        # Slab area
        slab_area = quantities.get("slabs", {}).get("area_m2", 0.0)
        if slab_area > 0:
            budget_items.append({
                "id": "budget_slabs",
                "name": "Slabs (Area)",
                "qty": round(slab_area, 2),
                "unit": "m2",
                "sinapi_code": "SINAPI_002",
                "category": "slab"
            })

        # Door count
        door_count = quantities.get("doors", {}).get("count", 0)
        if door_count > 0:
            budget_items.append({
                "id": "budget_doors",
                "name": "Doors (Units)",
                "qty": float(door_count),
                "unit": "un",
                "sinapi_code": "SINAPI_003",
                "category": "door"
            })

        # Window count
        window_count = quantities.get("windows", {}).get("count", 0)
        if window_count > 0:
            budget_items.append({
                "id": "budget_windows",
                "name": "Windows (Units)",
                "qty": float(window_count),
                "unit": "un",
                "sinapi_code": "SINAPI_004",
                "category": "window"
            })

        # Step 3: Resolve prices and calculate totals
        result_items: List[Dict[str, Any]] = []
        cost_subtotal = 0.0
        missing_prices_count = 0

        for item in budget_items:
            price_result = resolver.get_effective_price(
                item=item,
                month=month,
                uf=uf
            )

            result_item = _build_budget_result_item(item, price_result, month=month, uf=uf)
            result_items.append(result_item)

            if result_item.get("price") is not None:
                cost_subtotal += float(result_item.get("qty", 0.0)) * float(result_item.get("price", 0.0))
            else:
                missing_prices_count += 1
                notes.append(f"Missing price: {item.get('id')} ({item.get('sinapi_code')})")

        # Step 4: Prepare result
        breakdown = _build_budget_breakdown(result_items)
        result = {
            "ok": True,
            "ts": _now_iso(),
            "month": month,
            "uf": uf,
            "totals": {
                "cost_subtotal": round(cost_subtotal, 2),
                "missing_prices_count": missing_prices_count,
                "currency": "BRL"
            },
            "items": result_items,
            "breakdown": breakdown,
            "regional_preview": {
                "uf": uf,
                "month": month,
                "sinapi_available": resolver.is_sinapi_available,
                "fallback_mode": "explicit" if missing_prices_count > 0 else "clean",
                "source_priority": ["sinapi", "custom", "fallback_catalog", "missing"],
            },
            "cost_visual_status": "pass" if result_items and cost_subtotal > 0 else "warn",
            "notes": notes,
            "sinapi_available": resolver.is_sinapi_available,
            "artifact_path": "budget_live.json"
        }

        # Step 5: Save to artifact
        artifact_path = ARTIFACTS_DIR / "budget_live.json"
        try:
            with open(artifact_path, 'w', encoding='utf-8') as f:
                json.dump(result, f, indent=2, ensure_ascii=False)
            log(f"[SATURNO] Saved budget to {artifact_path}")
        except Exception as e:
            log(f"[SATURNO] Failed to save budget artifact: {e}")
            notes.append(f"Failed to save artifact: {e}")

        _persist_budget_snapshot(inp.project_id, result)

        return result

    except HTTPException:
        raise
    except Exception as e:
        log(f"[SATURNO] Error in budget_from_scene: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post(f"/{ENGINE_NAME}/catalog/upsert")
async def catalog_upsert(inp: CatalogUpsertInput):
    """Upsert price catalog items."""
    try:
        catalog = load_catalog()
        items = catalog.get("items", {})
        
        # Merge new items
        for code, item_data in inp.items.items():
            items[code] = {
                "unit": item_data.get("unit", "m2"),
                "unit_price": float(item_data.get("unit_price", 0.0)),
                "label": item_data.get("label", code),
            }
        
        catalog["items"] = items
        
        if save_catalog(catalog):
            return {
                "ok": True,
                "ts": _now_iso(),
                "message": f"Upserted {len(inp.items)} items",
                "total_items": len(items),
            }
        else:
            raise HTTPException(status_code=500, detail="Failed to save catalog")
    except Exception as e:
        log(f"[SATURNO] Error in catalog_upsert: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post(f"/{ENGINE_NAME}/budget/estimate")
async def budget_estimate(inp: BudgetEstimateInput):
    """Direct budget estimation from items."""
    try:
        catalog = load_catalog()
        items_dict = catalog.get("items", {})
        
        total = 0.0
        line_items = []
        missing = []
        
        for item_req in inp.items:
            code = item_req.get("code", "")
            qty = float(item_req.get("quantity", 1.0))
            label = item_req.get("label", code)
            
            item_info = items_dict.get(code)
            if item_info:
                unit_price = float(item_info.get("unit_price", 0.0))
                subtotal = qty * unit_price
                total += subtotal
                line_items.append({
                    "code": code,
                    "label": label,
                    "quantity": qty,
                    "unit": item_info.get("unit", "un"),
                    "unit_price": unit_price,
                    "subtotal": round(subtotal, 2),
                })
            else:
                missing.append(code)
        
        return BudgetEstimateResponse(
            ok=len(missing) == 0,
            total=round(total, 2),
            currency="BRL",
            line_items=line_items,
            missing=missing,
            notes=[f"Missing prices: {missing}"] if missing else [],
        )
    except Exception as e:
        log(f"[SATURNO] Error in budget_estimate: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/cost/estimate/from-project")
@app.post(f"/{ENGINE_NAME}/cost/estimate/from-project")
async def cost_estimate_from_project(inp: ProjectCostEstimateInput):
    """Estimate total project cost from unified revision-aware discipline elements."""
    try:
        result = estimate_project_cost(
            inp.project_id,
            revision_id=inp.revision_id,
            month=inp.month or datetime.now().strftime("%Y-%m"),
            uf=inp.uf or DEFAULT_UF,
        )
        return {
            "ok": True,
            "ts": _now_iso(),
            **result,
        }
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as e:
        log(f"[SATURNO] Error in cost_estimate_from_project: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ====================================================================
# Test Examples (curl commands)
# ====================================================================
"""
# 1. Health check
curl -X GET http://localhost:8001/saturno/health

# 2. Get capabilities
curl -X GET http://localhost:8001/saturno/capabilities

# 3. Upsert catalog items
curl -X POST http://localhost:8001/saturno/catalog/upsert \
  -H "Content-Type: application/json" \
  -d '{
    "items": {
      "CUSTOM:WALL_GENERIC_M2": {
        "unit": "m2",
        "unit_price": 50.0,
        "label": "Wall (generic)"
      },
      "CUSTOM:SLAB_GENERIC_M2": {
        "unit": "m2",
        "unit_price": 80.0,
        "label": "Slab (generic)"
      }
    }
  }'

# 4. Estimate budget from items
curl -X POST http://localhost:8001/saturno/budget/estimate \
  -H "Content-Type: application/json" \
  -d '{
    "items": [
      {"code": "CUSTOM:WALL_GENERIC_M2", "quantity": 20.0, "label": "Wall area"},
      {"code": "CUSTOM:SLAB_GENERIC_M2", "quantity": 10.0, "label": "Slab area"}
    ]
  }'

# 5. Estimate from IFC (basic counting example)
curl -X POST http://localhost:8001/saturno/estimate/from_ifc \
  -H "Content-Type: application/json" \
  -d '{
    "ifc_content": "IfcWall\nIfcWall\nIfcSlab\nIfcDoor\nIfcDoor\nIfcWindow"
  }'

# 6. Estimate from IFC with URL (stored for future async fetch)
curl -X POST http://localhost:8001/saturno/estimate/from_ifc \
  -H "Content-Type: application/json" \
  -d '{
    "ifc_url": "https://example.com/model.ifc"
  }'
"""


