"""AURION BIM — Backend (Sprint 124).

Implements the ProjectStore: persistence for the central BIM model
(walls, doors, windows, furniture, pools, decks) plus catalog and
Saturno quantities/budget endpoints.
"""

from fastapi import FastAPI, APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
import re
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, conlist
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

mongo_url = os.environ["MONGO_URL"]
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ["DB_NAME"]]

app = FastAPI(title="AURION BIM API", version="1.24.0")
api_router = APIRouter(prefix="/api")


# ---------- Models ----------

class ProjectMeta(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    description: str = ""
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ProjectCreate(BaseModel):
    name: str
    description: str = ""


# SEC-002 mitigation: cap arrays to prevent DoS via unbounded payloads.
MAX_ELEMENTS = 5000
MAX_LEVELS = 50


class ProjectData(BaseModel):
    """Full BIM document — Family/Type/Instance model."""
    walls:     conlist(Dict[str, Any], max_length=MAX_ELEMENTS) = []  # type: ignore
    doors:     conlist(Dict[str, Any], max_length=MAX_ELEMENTS) = []  # type: ignore
    windows:   conlist(Dict[str, Any], max_length=MAX_ELEMENTS) = []  # type: ignore
    furniture: conlist(Dict[str, Any], max_length=MAX_ELEMENTS) = []  # type: ignore
    pools:     conlist(Dict[str, Any], max_length=MAX_ELEMENTS) = []  # type: ignore
    decks:     conlist(Dict[str, Any], max_length=MAX_ELEMENTS) = []  # type: ignore
    outdoor:   conlist(Dict[str, Any], max_length=MAX_ELEMENTS) = []  # type: ignore
    levels:    conlist(Dict[str, Any], max_length=MAX_LEVELS) = [{"id": "level-0", "name": "Térreo", "elevation": 0}]  # type: ignore
    settings: Dict[str, Any] = {"unit": "m", "gridSize": 50, "snapEnabled": True}


class Project(ProjectMeta):
    data: ProjectData = Field(default_factory=ProjectData)


class ProjectSavePayload(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    data: ProjectData


# ---------- Helpers ----------

def _serialize(project: dict) -> dict:
    """Strip Mongo _id and coerce datetimes."""
    project.pop("_id", None)
    for k in ("created_at", "updated_at"):
        v = project.get(k)
        if isinstance(v, str):
            try:
                project[k] = datetime.fromisoformat(v)
            except ValueError:
                pass
    return project


# ---------- Endpoints ----------

@api_router.get("/")
async def root():
    return {"service": "AURION BIM", "version": "1.24.0", "status": "READY"}


@api_router.get("/health")
async def health():
    return {"status": "ok", "ts": datetime.now(timezone.utc).isoformat()}


@api_router.post("/projects", response_model=Project)
async def create_project(payload: ProjectCreate):
    project = Project(name=payload.name, description=payload.description)
    doc = project.model_dump()
    doc["created_at"] = doc["created_at"].isoformat()
    doc["updated_at"] = doc["updated_at"].isoformat()
    await db.projects.insert_one(doc)
    return project


@api_router.get("/projects", response_model=List[ProjectMeta])
async def list_projects():
    cursor = db.projects.find({}, {"_id": 0, "data": 0}).sort("updated_at", -1)
    rows = await cursor.to_list(500)
    return [_serialize(r) for r in rows]


@api_router.get("/projects/{project_id}", response_model=Project)
async def get_project(project_id: str):
    _validate_id(project_id)
    doc = await db.projects.find_one({"id": project_id}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Projeto não encontrado")
    return _serialize(doc)


@api_router.put("/projects/{project_id}", response_model=Project)
async def save_project(project_id: str, payload: ProjectSavePayload):
    _validate_id(project_id)
    existing = await db.projects.find_one({"id": project_id}, {"_id": 0})
    if not existing:
        raise HTTPException(status_code=404, detail="Projeto não encontrado")

    update = {
        "data": payload.data.model_dump(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    if payload.name is not None:
        update["name"] = payload.name
    if payload.description is not None:
        update["description"] = payload.description

    await db.projects.update_one({"id": project_id}, {"$set": update})
    doc = await db.projects.find_one({"id": project_id}, {"_id": 0})
    return _serialize(doc)


@api_router.delete("/projects/{project_id}")
async def delete_project(project_id: str):
    _validate_id(project_id)
    res = await db.projects.delete_one({"id": project_id})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Projeto não encontrado")
    return {"deleted": project_id}


# ---------- Catalogs (Lares / Naiade) ----------

LARES_CATALOG = [
    {"id": "sofa-3l", "family": "Sofá", "type": "3 Lugares", "w": 220, "h": 90, "color": "#71717a"},
    {"id": "sofa-2l", "family": "Sofá", "type": "2 Lugares", "w": 160, "h": 90, "color": "#71717a"},
    {"id": "poltrona", "family": "Poltrona", "type": "Padrão", "w": 90, "h": 90, "color": "#a1a1aa"},
    {"id": "cama-casal", "family": "Cama", "type": "Casal", "w": 200, "h": 150, "color": "#e4e4e7"},
    {"id": "cama-solteiro", "family": "Cama", "type": "Solteiro", "w": 190, "h": 90, "color": "#e4e4e7"},
    {"id": "mesa-jantar-6", "family": "Mesa de Jantar", "type": "6 Lugares", "w": 180, "h": 90, "color": "#d4d4d8"},
    {"id": "mesa-jantar-4", "family": "Mesa de Jantar", "type": "4 Lugares", "w": 120, "h": 80, "color": "#d4d4d8"},
    {"id": "cadeira", "family": "Cadeira", "type": "Padrão", "w": 45, "h": 45, "color": "#a1a1aa"},
    {"id": "escrivaninha", "family": "Escrivaninha", "type": "Home Office", "w": 140, "h": 60, "color": "#d4d4d8"},
    {"id": "armario-2p", "family": "Armário", "type": "2 Portas", "w": 100, "h": 55, "color": "#a1a1aa"},
    {"id": "armario-4p", "family": "Armário", "type": "4 Portas", "w": 200, "h": 55, "color": "#a1a1aa"},
    {"id": "geladeira", "family": "Geladeira", "type": "Duplex", "w": 75, "h": 70, "color": "#e4e4e7"},
    {"id": "fogao", "family": "Fogão", "type": "4 Bocas", "w": 60, "h": 60, "color": "#71717a"},
    {"id": "pia-cozinha", "family": "Pia Cozinha", "type": "Padrão", "w": 120, "h": 55, "color": "#d4d4d8"},
    {"id": "vaso", "family": "Vaso Sanitário", "type": "Padrão", "w": 40, "h": 60, "color": "#f4f4f5"},
    {"id": "lavatorio", "family": "Lavatório", "type": "Padrão", "w": 55, "h": 45, "color": "#f4f4f5"},
    {"id": "box-chuveiro", "family": "Box Chuveiro", "type": "Padrão", "w": 90, "h": 90, "color": "#60a5fa"},
]

NAIADE_CATALOG = [
    {"id": "piscina-retangular-p", "family": "Piscina", "type": "Retangular P", "w": 400, "h": 250, "color": "#38bdf8"},
    {"id": "piscina-retangular-m", "family": "Piscina", "type": "Retangular M", "w": 600, "h": 350, "color": "#38bdf8"},
    {"id": "piscina-retangular-g", "family": "Piscina", "type": "Retangular G", "w": 900, "h": 500, "color": "#38bdf8"},
    {"id": "piscina-redonda", "family": "Piscina", "type": "Redonda", "w": 400, "h": 400, "color": "#38bdf8"},
    {"id": "deck-madeira", "family": "Deck", "type": "Madeira", "w": 300, "h": 200, "color": "#a16207"},
    {"id": "deck-composto", "family": "Deck", "type": "Composto", "w": 400, "h": 300, "color": "#78350f"},
    {"id": "espreguicadeira", "family": "Mobiliário Externo", "type": "Espreguiçadeira", "w": 190, "h": 60, "color": "#a1a1aa"},
    {"id": "guarda-sol", "family": "Mobiliário Externo", "type": "Guarda-Sol", "w": 80, "h": 80, "color": "#f59e0b"},
    {"id": "mesa-externa", "family": "Mobiliário Externo", "type": "Mesa Externa", "w": 140, "h": 90, "color": "#71717a"},
    {"id": "churrasqueira", "family": "Churrasqueira", "type": "Padrão", "w": 120, "h": 80, "color": "#525252"},
]


@api_router.get("/catalog/lares")
async def catalog_lares():
    return LARES_CATALOG


@api_router.get("/catalog/naiade")
async def catalog_naiade():
    return NAIADE_CATALOG


# ---------- Saturno (quantities & budget) ----------

# Preços demonstrativos por m² / unidade (BRL)
PRICES = {
    "wall_per_m": 180.0,           # parede em alvenaria (por metro linear)
    "door_unit": 850.0,
    "window_unit": 620.0,
    "furniture_unit": 450.0,        # média demonstrativa
    "pool_per_m2": 1800.0,
    "deck_per_m2": 320.0,
    "outdoor_unit": 380.0,
}


def _pt(p: Any) -> Optional[Dict[str, float]]:
    """Safely coerce {x,y} point. Returns None on any malformation (HARD-02 mitigation)."""
    if not isinstance(p, dict):
        return None
    try:
        return {"x": float(p["x"]), "y": float(p["y"])}
    except (KeyError, TypeError, ValueError):
        return None


def _distance(a: Dict[str, Any], b: Dict[str, Any]) -> float:
    return ((a["x"] - b["x"]) ** 2 + (a["y"] - b["y"]) ** 2) ** 0.5


UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.IGNORECASE)


def _validate_id(project_id: str) -> None:
    """Reject anything that is not a plain UUID string. Defense-in-depth."""
    if not UUID_RE.match(project_id or ""):
        raise HTTPException(status_code=400, detail="ID de projeto inválido")


@api_router.get("/projects/{project_id}/saturno")
async def saturno_report(project_id: str):
    _validate_id(project_id)
    doc = await db.projects.find_one({"id": project_id}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Projeto não encontrado")

    data = doc.get("data", {}) or {}
    walls_raw = data.get("walls", []) or []
    doors = data.get("doors", []) or []
    windows = data.get("windows", []) or []
    furniture = data.get("furniture", []) or []
    pools = data.get("pools", []) or []
    decks = data.get("decks", []) or []
    outdoor = data.get("outdoor", []) or []

    # HARD-02 mitigation: validate wall geometry, silently skip malformed
    walls = []
    for w in walls_raw:
        if not isinstance(w, dict):
            continue
        a, b = _pt(w.get("a")), _pt(w.get("b"))
        if a is None or b is None:
            continue
        walls.append({"a": a, "b": b})

    # 1 unidade canvas = 1 cm (100 = 1m)
    total_wall_length_m = 0.0
    for w in walls:
        d = _distance(w["a"], w["b"]) / 100.0
        total_wall_length_m += d

    # Área construída — polígono aproximado pelas paredes (envoltória convexa dos endpoints)
    points = []
    for w in walls:
        points.append((w["a"]["x"], w["a"]["y"]))
        points.append((w["b"]["x"], w["b"]["y"]))

    def _polygon_area(pts):
        if len(pts) < 3:
            return 0.0
        # Envoltória convexa (Andrew's monotone chain)
        pts = sorted(set(pts))
        if len(pts) < 3:
            return 0.0
        lower = []
        for p in pts:
            while len(lower) >= 2 and (lower[-1][0] - lower[-2][0]) * (p[1] - lower[-2][1]) - (lower[-1][1] - lower[-2][1]) * (p[0] - lower[-2][0]) <= 0:
                lower.pop()
            lower.append(p)
        upper = []
        for p in reversed(pts):
            while len(upper) >= 2 and (upper[-1][0] - upper[-2][0]) * (p[1] - upper[-2][1]) - (upper[-1][1] - upper[-2][1]) * (p[0] - upper[-2][0]) <= 0:
                upper.pop()
            upper.append(p)
        hull = lower[:-1] + upper[:-1]
        # Shoelace em cm² -> converter para m²
        n = len(hull)
        s = 0.0
        for i in range(n):
            x1, y1 = hull[i]
            x2, y2 = hull[(i + 1) % n]
            s += x1 * y2 - x2 * y1
        return abs(s) / 2.0 / 10000.0

    area_construida_m2 = _polygon_area(points)

    # Área piscina/deck (cada elemento tem w,h em cm)
    def _area_items_m2(items):
        return sum((it.get("w", 0) * it.get("h", 0)) / 10000.0 for it in items)

    pool_area = _area_items_m2(pools)
    deck_area = _area_items_m2(decks)

    quantities = {
        "area_construida_m2": round(area_construida_m2, 2),
        "wall_length_m": round(total_wall_length_m, 2),
        "wall_count": len(walls),
        "door_count": len(doors),
        "window_count": len(windows),
        "furniture_count": len(furniture),
        "pool_count": len(pools),
        "pool_area_m2": round(pool_area, 2),
        "deck_count": len(decks),
        "deck_area_m2": round(deck_area, 2),
        "outdoor_count": len(outdoor),
    }

    budget_items = [
        {"item": "Paredes (alvenaria)", "unit": "m", "qty": quantities["wall_length_m"], "unit_price": PRICES["wall_per_m"], "total": round(quantities["wall_length_m"] * PRICES["wall_per_m"], 2)},
        {"item": "Portas", "unit": "un", "qty": quantities["door_count"], "unit_price": PRICES["door_unit"], "total": round(quantities["door_count"] * PRICES["door_unit"], 2)},
        {"item": "Janelas", "unit": "un", "qty": quantities["window_count"], "unit_price": PRICES["window_unit"], "total": round(quantities["window_count"] * PRICES["window_unit"], 2)},
        {"item": "Mobiliário interno", "unit": "un", "qty": quantities["furniture_count"], "unit_price": PRICES["furniture_unit"], "total": round(quantities["furniture_count"] * PRICES["furniture_unit"], 2)},
        {"item": "Piscinas", "unit": "m²", "qty": quantities["pool_area_m2"], "unit_price": PRICES["pool_per_m2"], "total": round(quantities["pool_area_m2"] * PRICES["pool_per_m2"], 2)},
        {"item": "Decks", "unit": "m²", "qty": quantities["deck_area_m2"], "unit_price": PRICES["deck_per_m2"], "total": round(quantities["deck_area_m2"] * PRICES["deck_per_m2"], 2)},
        {"item": "Mobiliário externo", "unit": "un", "qty": quantities["outdoor_count"], "unit_price": PRICES["outdoor_unit"], "total": round(quantities["outdoor_count"] * PRICES["outdoor_unit"], 2)},
    ]
    grand_total = round(sum(x["total"] for x in budget_items), 2)

    return {
        "project_id": project_id,
        "quantities": quantities,
        "budget": {"items": budget_items, "total": grand_total, "currency": "BRL"},
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


# ---------- App wiring ----------

app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
