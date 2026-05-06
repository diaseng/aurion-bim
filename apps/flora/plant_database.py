from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from aurion_core import engine_root, ensure_dirs

# Local plant database cache (JSON) for quick lookup and persistence.
DATA_DIR = engine_root("flora")
DB_FILE = DATA_DIR / "plant_database.json"
ensure_dirs(DATA_DIR)


DEFAULT_PLANT_DATABASE: List[Dict[str, Any]] = [
    {
        "id": "palmeira_imperial",
        "name": "Palmeira Imperial",
        "species": "Roystonea oleracea",
        "biome": "tropical",
        "height_m": 15.0,
        "growth_rate": "moderate",
        "water_need": "medium",
        "sun_need": "full_sun",
        "commercial_use": "landscape",
        "root_profile": "deep",
        "source_type": "flora_real",
    },
    {
        "id": "ipe_amarelo",
        "name": "Ipê Amarelo",
        "species": "Handroanthus albus",
        "biome": "cerrado",
        "height_m": 10.0,
        "growth_rate": "slow",
        "water_need": "low",
        "sun_need": "full_sun",
        "commercial_use": "ornamental",
        "root_profile": "shallow",
        "source_type": "flora_real",
    },
    {
        "id": "pau_brasil",
        "name": "Pau-Brasil",
        "species": "Paubrasilia echinata",
        "biome": "mata_atlantica",
        "height_m": 12.0,
        "growth_rate": "slow",
        "water_need": "medium",
        "sun_need": "partial_shade",
        "commercial_use": "historic",
        "root_profile": "taproot",
        "source_type": "flora_real",
    },
]


def _ensure_db_file() -> None:
    if not DB_FILE.exists():
        DB_FILE.write_text(json.dumps(DEFAULT_PLANT_DATABASE, ensure_ascii=False, indent=2), encoding="utf-8")


def load_plant_database() -> List[Dict[str, Any]]:
    """Load the plant database (creates it with defaults if missing)."""
    _ensure_db_file()
    try:
        return json.loads(DB_FILE.read_text(encoding="utf-8"))
    except Exception:
        return DEFAULT_PLANT_DATABASE.copy()


def list_plants() -> List[Dict[str, Any]]:
    return load_plant_database()


def get_plant(plant_id: str) -> Optional[Dict[str, Any]]:
    plants = load_plant_database()
    for plant in plants:
        if str(plant.get("id")) == str(plant_id):
            return plant
    return None


def add_plant(plant: Dict[str, Any]) -> Dict[str, Any]:
    plants = load_plant_database()
    plants = [p for p in plants if str(p.get("id")) != str(plant.get("id"))]
    plants.append(plant)
    DB_FILE.write_text(json.dumps(plants, ensure_ascii=False, indent=2), encoding="utf-8")
    return plant
