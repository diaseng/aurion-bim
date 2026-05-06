from __future__ import annotations

import json
import os
from collections import defaultdict
from copy import deepcopy
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Tuple

from apps.catalog.contracts_unified import apply_unified_element_contract
from apps.core.revision_discipline_storage import load_discipline_store
from apps.core.revisions import get_latest_revision


DEFAULT_PRICEBOOK = {
    "SINAPI_001": {"unit_cost": 150.0, "unit": "m2", "name": "Parede alvenaria"},
    "SINAPI_002": {"unit_cost": 200.0, "unit": "m2", "name": "Concreto estrutural"},
    "SINAPI_003": {"unit_cost": 500.0, "unit": "un", "name": "Porta de madeira"},
    "SINAPI_004": {"unit_cost": 300.0, "unit": "un", "name": "Janela de aluminio"},
    "CUSTOM_ARCH_ROOF_LIGHT": {"unit_cost": 180.0, "unit": "m2", "name": "Cobertura leve"},
    "CUSTOM_ARCH_STAIR": {"unit_cost": 2200.0, "unit": "un", "name": "Escada de concreto"},
    "CUSTOM_STRUCT_FOUNDATION": {"unit_cost": 420.0, "unit": "m3", "name": "Fundacao em concreto armado"},
    "CUSTOM_ELEC_OUTLET": {"unit_cost": 95.0, "unit": "un", "name": "Ponto de tomada"},
    "CUSTOM_ELEC_LIGHT": {"unit_cost": 135.0, "unit": "un", "name": "Ponto de iluminacao"},
    "CUSTOM_ELEC_CIRCUIT": {"unit_cost": 220.0, "unit": "un", "name": "Circuito eletrico"},
    "CUSTOM_ELEC_PANEL": {"unit_cost": 680.0, "unit": "un", "name": "Quadro de distribuicao"},
    "CUSTOM_ELEC_CONDUIT": {"unit_cost": 12.0, "unit": "m", "name": "Eletroduto"},
    "CUSTOM_ELEC_SWITCH": {"unit_cost": 38.0, "unit": "un", "name": "Interruptor"},
    "CUSTOM_ELEC_CABLE": {"unit_cost": 9.5, "unit": "m", "name": "Cabo eletrico"},
    "CUSTOM_ELEC_SPDA": {"unit_cost": 240.0, "unit": "un", "name": "Componente SPDA"},
    "CUSTOM_ELEC_GROUNDING": {"unit_cost": 180.0, "unit": "un", "name": "Aterramento"},
    "CUSTOM_HYD_PIPE": {"unit_cost": 16.0, "unit": "m", "name": "Tubulacao hidraulica"},
    "CUSTOM_HYD_FITTING": {"unit_cost": 24.0, "unit": "un", "name": "Conexao hidraulica"},
    "CUSTOM_HYD_FIXTURE": {"unit_cost": 260.0, "unit": "un", "name": "Louca ou metal sanitario"},
    "CUSTOM_HYD_PUMP": {"unit_cost": 1450.0, "unit": "un", "name": "Bomba hidraulica"},
    "CUSTOM_HYD_RESERVOIR": {"unit_cost": 890.0, "unit": "un", "name": "Reservatorio hidraulico"},
    "CUSTOM_HYD_POOL": {"unit_cost": 128.0, "unit": "m2", "name": "Piscina e impermeabilizacao"},
    "CUSTOM_HYD_VALVE": {"unit_cost": 62.0, "unit": "un", "name": "Valvula hidraulica"},
    "CUSTOM_HYD_DRAINAGE": {"unit_cost": 84.0, "unit": "un", "name": "Drenagem e caixas"},
    "CUSTOM_ARCH_FINISH": {"unit_cost": 72.0, "unit": "m2", "name": "Acabamento arquitetonico"},
    "CUSTOM_ARCH_CEILING": {"unit_cost": 68.0, "unit": "m2", "name": "Forro arquitetonico"},
    "CUSTOM_ARCH_RAILING": {"unit_cost": 210.0, "unit": "m", "name": "Guarda-corpo ou corrimao"},
    "CUSTOM_STRUCT_FORMWORK": {"unit_cost": 98.0, "unit": "m2", "name": "Forma estrutural"},
    "CUSTOM_STRUCT_REBAR": {"unit_cost": 11.5, "unit": "kg", "name": "Armadura estrutural"},
    "CUSTOM_INTERIOR_JOINERY": {"unit_cost": 420.0, "unit": "m", "name": "Marcenaria fixa"},
    "CUSTOM_LANDSCAPE_ITEM": {"unit_cost": 145.0, "unit": "un", "name": "Item paisagistico"},
    "CUSTOM_POOL_WATERPROOFING": {"unit_cost": 128.0, "unit": "m2", "name": "Impermeabilizacao e piscina"},
    "CUSTOM_TERRAIN_INFRA": {"unit_cost": 58.0, "unit": "m2", "name": "Infraestrutura externa"},
}

SINAPI_TABLE_PATH = Path(__file__).with_name("sinapi_table.json")
SINAPI_EXPANDED_TABLE_PATH = Path(__file__).with_name("sinapi_expanded_table.json")
SINAPI_FAMILY_MAPPING_PATH = Path(__file__).with_name("sinapi_family_mapping.json")
SINAPI_UNIT_RULES_PATH = Path(__file__).with_name("sinapi_unit_rules.json")

FAMILY_BINDINGS: Dict[Tuple[str, str], Dict[str, Any]] = {
    ("interior", "wall"): {"sinapi_code": "SINAPI_001", "unit": "m2", "quantity_method": "area"},
    ("interior", "door"): {"sinapi_code": "SINAPI_003", "unit": "un", "quantity_method": "count"},
    ("interior", "window"): {"sinapi_code": "SINAPI_004", "unit": "un", "quantity_method": "count"},
    ("structural", "slab"): {"sinapi_code": "SINAPI_002", "unit": "m2", "quantity_method": "area"},
    ("structural", "beam"): {"sinapi_code": "SINAPI_002", "unit": "m", "quantity_method": "length"},
    ("structural", "column"): {"sinapi_code": "SINAPI_002", "unit": "m", "quantity_method": "height"},
    ("structural", "foundation"): {"sinapi_code": "CUSTOM_STRUCT_FOUNDATION", "unit": "m3", "quantity_method": "volume"},
    ("vesta", "roof"): {"sinapi_code": "CUSTOM_ARCH_ROOF_LIGHT", "unit": "m2", "quantity_method": "area"},
    ("vesta", "stair"): {"sinapi_code": "CUSTOM_ARCH_STAIR", "unit": "un", "quantity_method": "count"},
    ("electrical", "outlet"): {"sinapi_code": "CUSTOM_ELEC_OUTLET", "unit": "un", "quantity_method": "count"},
    ("electrical", "light"): {"sinapi_code": "CUSTOM_ELEC_LIGHT", "unit": "un", "quantity_method": "count"},
    ("electrical", "circuit"): {"sinapi_code": "CUSTOM_ELEC_CIRCUIT", "unit": "un", "quantity_method": "count"},
    ("electrical", "panel"): {"sinapi_code": "CUSTOM_ELEC_PANEL", "unit": "un", "quantity_method": "count"},
    ("electrical", "conduit"): {"sinapi_code": "CUSTOM_ELEC_CONDUIT", "unit": "m", "quantity_method": "length"},
    ("electrical", "switch"): {"sinapi_code": "CUSTOM_ELEC_SWITCH", "unit": "un", "quantity_method": "count"},
    ("electrical", "cable"): {"sinapi_code": "CUSTOM_ELEC_CABLE", "unit": "m", "quantity_method": "length"},
    ("electrical", "spda"): {"sinapi_code": "CUSTOM_ELEC_SPDA", "unit": "un", "quantity_method": "count"},
    ("electrical", "grounding"): {"sinapi_code": "CUSTOM_ELEC_GROUNDING", "unit": "un", "quantity_method": "count"},
    ("hydraulic", "pipe"): {"sinapi_code": "CUSTOM_HYD_PIPE", "unit": "m", "quantity_method": "length"},
    ("hydraulic", "fitting"): {"sinapi_code": "CUSTOM_HYD_FITTING", "unit": "un", "quantity_method": "count"},
    ("hydraulic", "sanitary"): {"sinapi_code": "CUSTOM_HYD_FIXTURE", "unit": "un", "quantity_method": "count"},
    ("hydraulic", "pump"): {"sinapi_code": "CUSTOM_HYD_PUMP", "unit": "un", "quantity_method": "count"},
    ("hydraulic", "reservoir"): {"sinapi_code": "CUSTOM_HYD_RESERVOIR", "unit": "un", "quantity_method": "count"},
    ("hydraulic", "valve"): {"sinapi_code": "CUSTOM_HYD_VALVE", "unit": "un", "quantity_method": "count"},
    ("hydraulic", "drainage"): {"sinapi_code": "CUSTOM_HYD_DRAINAGE", "unit": "un", "quantity_method": "count"},
    ("hydraulic", "pool"): {"sinapi_code": "CUSTOM_HYD_POOL", "unit": "m2", "quantity_method": "area"},
    ("interior", "cabinetry"): {"sinapi_code": "CUSTOM_INTERIOR_JOINERY", "unit": "m", "quantity_method": "length"},
    ("interior", "bench"): {"sinapi_code": "CUSTOM_INTERIOR_JOINERY", "unit": "m", "quantity_method": "length"},
    ("interior", "wardrobe"): {"sinapi_code": "CUSTOM_INTERIOR_JOINERY", "unit": "m", "quantity_method": "length"},
    ("interior", "furniture"): {"sinapi_code": "CUSTOM_INTERIOR_JOINERY", "unit": "un", "quantity_method": "count"},
    ("vesta", "floor_finish"): {"sinapi_code": "CUSTOM_ARCH_FINISH", "unit": "m2", "quantity_method": "area"},
    ("vesta", "ceiling"): {"sinapi_code": "CUSTOM_ARCH_CEILING", "unit": "m2", "quantity_method": "area"},
    ("vesta", "railing"): {"sinapi_code": "CUSTOM_ARCH_RAILING", "unit": "m", "quantity_method": "length"},
    ("structural", "formwork"): {"sinapi_code": "CUSTOM_STRUCT_FORMWORK", "unit": "m2", "quantity_method": "area"},
    ("structural", "rebar"): {"sinapi_code": "CUSTOM_STRUCT_REBAR", "unit": "kg", "quantity_method": "count"},
    ("flora", "vegetation"): {"sinapi_code": "CUSTOM_LANDSCAPE_ITEM", "unit": "un", "quantity_method": "count"},
    ("flora", "irrigation"): {"sinapi_code": "CUSTOM_TERRAIN_INFRA", "unit": "m", "quantity_method": "length"},
    ("naiade", "pool"): {"sinapi_code": "CUSTOM_POOL_WATERPROOFING", "unit": "m2", "quantity_method": "area"},
    ("topos", "external_flooring"): {"sinapi_code": "CUSTOM_TERRAIN_INFRA", "unit": "m2", "quantity_method": "area"},
    ("topos", "excavation"): {"sinapi_code": "CUSTOM_TERRAIN_INFRA", "unit": "m3", "quantity_method": "volume"},
}

DEFAULT_UNIT_RULES: Dict[str, Dict[str, Any]] = {
    "wall": {"unit": "m2", "quantity_method": "area"},
    "slab": {"unit": "m2", "quantity_method": "area"},
    "roof": {"unit": "m2", "quantity_method": "area"},
    "floor_finish": {"unit": "m2", "quantity_method": "area"},
    "ceiling": {"unit": "m2", "quantity_method": "area"},
    "external_flooring": {"unit": "m2", "quantity_method": "area"},
    "beam": {"unit": "m", "quantity_method": "length"},
    "column": {"unit": "m", "quantity_method": "height"},
    "foundation": {"unit": "m3", "quantity_method": "volume"},
    "formwork": {"unit": "m2", "quantity_method": "area"},
    "rebar": {"unit": "kg", "quantity_method": "count"},
    "excavation": {"unit": "m3", "quantity_method": "volume"},
    "door": {"unit": "un", "quantity_method": "count"},
    "window": {"unit": "un", "quantity_method": "count"},
    "stair": {"unit": "un", "quantity_method": "count"},
    "railing": {"unit": "m", "quantity_method": "length"},
    "accessibility": {"unit": "un", "quantity_method": "count"},
    "outlet": {"unit": "un", "quantity_method": "count"},
    "switch": {"unit": "un", "quantity_method": "count"},
    "panel": {"unit": "un", "quantity_method": "count"},
    "conduit": {"unit": "m", "quantity_method": "length"},
    "cable": {"unit": "m", "quantity_method": "length"},
    "light": {"unit": "un", "quantity_method": "count"},
    "spda": {"unit": "un", "quantity_method": "count"},
    "grounding": {"unit": "un", "quantity_method": "count"},
    "pipe": {"unit": "m", "quantity_method": "length"},
    "hot_water_pipe": {"unit": "m", "quantity_method": "length"},
    "sewage_pipe": {"unit": "m", "quantity_method": "length"},
    "rainwater_pipe": {"unit": "m", "quantity_method": "length"},
    "fitting": {"unit": "un", "quantity_method": "count"},
    "sanitary": {"unit": "un", "quantity_method": "count"},
    "valve": {"unit": "un", "quantity_method": "count"},
    "pump": {"unit": "un", "quantity_method": "count"},
    "reservoir": {"unit": "un", "quantity_method": "count"},
    "drainage": {"unit": "un", "quantity_method": "count"},
    "cabinetry": {"unit": "m", "quantity_method": "length"},
    "bench": {"unit": "m", "quantity_method": "length"},
    "wardrobe": {"unit": "m", "quantity_method": "length"},
    "furniture": {"unit": "un", "quantity_method": "count"},
    "vegetation": {"unit": "un", "quantity_method": "count"},
    "irrigation": {"unit": "m", "quantity_method": "length"},
    "pool": {"unit": "m2", "quantity_method": "area"},
}

SAFE_MODE_DEFAULT_UF = "SP"
SAFE_MODE_DEFAULT_MONTH = "2026-03"
SAFE_MODE_MONTH_FACTORS: Dict[str, float] = {
    "sample": 1.0,
    "2026-01": 0.985,
    "2026-02": 0.993,
    "2026-03": 1.0,
}
SAFE_MODE_REGION_PROFILES: Dict[str, Dict[str, Any]] = {
    "AC": {"macro_region": "Norte", "price_multiplier": 1.11},
    "AL": {"macro_region": "Nordeste", "price_multiplier": 0.97},
    "AM": {"macro_region": "Norte", "price_multiplier": 1.09},
    "AP": {"macro_region": "Norte", "price_multiplier": 1.1},
    "BA": {"macro_region": "Nordeste", "price_multiplier": 0.98},
    "CE": {"macro_region": "Nordeste", "price_multiplier": 0.97},
    "DF": {"macro_region": "Centro-Oeste", "price_multiplier": 1.03},
    "ES": {"macro_region": "Sudeste", "price_multiplier": 1.01},
    "GO": {"macro_region": "Centro-Oeste", "price_multiplier": 0.99},
    "MA": {"macro_region": "Nordeste", "price_multiplier": 0.96},
    "MG": {"macro_region": "Sudeste", "price_multiplier": 0.98},
    "MS": {"macro_region": "Centro-Oeste", "price_multiplier": 0.99},
    "MT": {"macro_region": "Centro-Oeste", "price_multiplier": 1.0},
    "PA": {"macro_region": "Norte", "price_multiplier": 1.05},
    "PB": {"macro_region": "Nordeste", "price_multiplier": 0.96},
    "PE": {"macro_region": "Nordeste", "price_multiplier": 0.97},
    "PI": {"macro_region": "Nordeste", "price_multiplier": 0.95},
    "PR": {"macro_region": "Sul", "price_multiplier": 0.99},
    "RJ": {"macro_region": "Sudeste", "price_multiplier": 1.06},
    "RN": {"macro_region": "Nordeste", "price_multiplier": 0.97},
    "RO": {"macro_region": "Norte", "price_multiplier": 1.08},
    "RR": {"macro_region": "Norte", "price_multiplier": 1.11},
    "RS": {"macro_region": "Sul", "price_multiplier": 1.0},
    "SC": {"macro_region": "Sul", "price_multiplier": 0.99},
    "SE": {"macro_region": "Nordeste", "price_multiplier": 0.96},
    "SP": {"macro_region": "Sudeste", "price_multiplier": 1.0},
    "TO": {"macro_region": "Norte", "price_multiplier": 0.98},
}


def _safe_text(value: Any, fallback: str = "") -> str:
    text = str(value or "").strip()
    return text or fallback


def _safe_number(value: Any, fallback: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return fallback


def _resolve_safe_mode_uf(uf: str | None) -> str:
    normalized = _safe_text(uf).upper()
    return normalized if normalized in SAFE_MODE_REGION_PROFILES else SAFE_MODE_DEFAULT_UF


def _resolve_safe_mode_month(month: str | None) -> str:
    normalized = _safe_text(month)
    return normalized if normalized in SAFE_MODE_MONTH_FACTORS else SAFE_MODE_DEFAULT_MONTH


def _safe_mode_region_profile(uf: str | None) -> Dict[str, Any]:
    resolved_uf = _resolve_safe_mode_uf(uf)
    profile = dict(SAFE_MODE_REGION_PROFILES.get(resolved_uf, SAFE_MODE_REGION_PROFILES[SAFE_MODE_DEFAULT_UF]))
    profile["uf"] = resolved_uf
    return profile


def _safe_mode_month_profile(month: str | None) -> Dict[str, Any]:
    resolved_month = _resolve_safe_mode_month(month)
    return {
        "month": resolved_month,
        "price_factor": _safe_number(SAFE_MODE_MONTH_FACTORS.get(resolved_month), 1.0),
    }


def _pricebook_path() -> Path:
    aurion_data_dir = Path(os.getenv("AURION_DATA_DIR", str(Path.cwd() / "aurion_data")))
    return aurion_data_dir / "saturno" / "pricebook.json"


def _load_pricebook() -> Dict[str, Dict[str, Any]]:
    path = _pricebook_path()
    if path.exists():
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            items = payload.get("items") if isinstance(payload.get("items"), list) else []
            result = {}
            for item in items:
                if not isinstance(item, Mapping):
                    continue
                code = _safe_text(item.get("code"))
                if code:
                    result[code] = dict(item)
            if result:
                return result
        except Exception:
            pass
    return {code: dict(item) for code, item in DEFAULT_PRICEBOOK.items()}


def _load_json_table(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        return payload if isinstance(payload, Mapping) else {}
    except Exception:
        return {}


def _load_unit_rules() -> Dict[str, Dict[str, Any]]:
    payload = _load_json_table(SINAPI_UNIT_RULES_PATH)
    rules = payload.get("category_rules") if isinstance(payload.get("category_rules"), Mapping) else payload
    merged = {key: dict(value) for key, value in DEFAULT_UNIT_RULES.items()}
    for category, value in rules.items() if isinstance(rules, Mapping) else []:
        if isinstance(value, Mapping):
            merged[_safe_text(category).lower()] = dict(value)
    return merged


def _category_unit_rule(discipline: str | None, category: str | None) -> Dict[str, Any]:
    normalized_category = _safe_text(category).lower()
    rules = _load_unit_rules()
    rule = dict(rules.get(normalized_category, {}))
    if rule:
        return rule
    normalized_discipline = _safe_text(discipline).lower()
    binding = dict(FAMILY_BINDINGS.get((normalized_discipline, normalized_category), {}))
    if binding:
        return {
            "unit": binding.get("unit"),
            "quantity_method": binding.get("quantity_method"),
        }
    return {"unit": "un", "quantity_method": "count"}


def list_supported_sinapi_regions() -> List[Dict[str, Any]]:
    return [
        {
            "uf": uf,
            "macro_region": str(profile.get("macro_region") or "Brasil"),
            "price_multiplier": _safe_number(profile.get("price_multiplier"), 1.0),
            "source": "aurion.safe_mode.regionalized",
        }
        for uf, profile in sorted(SAFE_MODE_REGION_PROFILES.items())
    ]


def list_supported_sinapi_months() -> List[Dict[str, Any]]:
    return [
        {
            "month": month,
            "price_factor": _safe_number(factor, 1.0),
            "source": "aurion.safe_mode.regionalized",
        }
        for month, factor in sorted(SAFE_MODE_MONTH_FACTORS.items())
    ]


def _resolve_entry_price_code(payload: Mapping[str, Any]) -> str | None:
    sinapi_code = _safe_text(payload.get("sinapi_code"))
    if sinapi_code:
        return sinapi_code
    fallback = payload.get("fallback_price_logic") if isinstance(payload.get("fallback_price_logic"), Mapping) else {}
    base_code = _safe_text(fallback.get("base_code"))
    return base_code or None


def _build_region_month_applicability(payload: Mapping[str, Any]) -> Dict[str, Any]:
    existing = payload.get("region_month_applicability") if isinstance(payload.get("region_month_applicability"), Mapping) else {}
    default_uf = _resolve_safe_mode_uf(existing.get("default_uf") or existing.get("uf"))
    default_month = _resolve_safe_mode_month(existing.get("default_month") or existing.get("reference_month"))
    return {
        "default_uf": default_uf,
        "default_month": default_month,
        "available_ufs": sorted(SAFE_MODE_REGION_PROFILES.keys()),
        "available_months": sorted(SAFE_MODE_MONTH_FACTORS.keys()),
        "source": _safe_text(existing.get("source"), "aurion.safe_mode.regionalized"),
        "macro_region": _safe_text(_safe_mode_region_profile(default_uf).get("macro_region"), "Brasil"),
    }


def _regional_price_band(base_unit_cost: float) -> Dict[str, float]:
    min_region = min(_safe_number(item.get("price_multiplier"), 1.0) for item in SAFE_MODE_REGION_PROFILES.values())
    max_region = max(_safe_number(item.get("price_multiplier"), 1.0) for item in SAFE_MODE_REGION_PROFILES.values())
    min_month = min(_safe_number(value, 1.0) for value in SAFE_MODE_MONTH_FACTORS.values())
    max_month = max(_safe_number(value, 1.0) for value in SAFE_MODE_MONTH_FACTORS.values())
    return {
        "min_unit_cost": round(base_unit_cost * min_region * min_month, 2),
        "max_unit_cost": round(base_unit_cost * max_region * max_month, 2),
    }


def build_family_regional_price_preview(
    payload: Mapping[str, Any],
    *,
    uf: str | None = None,
    month: str | None = None,
) -> Dict[str, Any]:
    resolved_uf = _resolve_safe_mode_uf(uf or (payload.get("region_month_applicability") or {}).get("default_uf"))
    resolved_month = _resolve_safe_mode_month(month or (payload.get("region_month_applicability") or {}).get("default_month"))
    region_profile = _safe_mode_region_profile(resolved_uf)
    month_profile = _safe_mode_month_profile(resolved_month)
    pricebook = _load_pricebook()
    price_code = _resolve_entry_price_code(payload)
    base_unit_cost = _safe_number((pricebook.get(price_code or "") or {}).get("unit_cost"), 0.0)
    combined_factor = round(
        _safe_number(region_profile.get("price_multiplier"), 1.0) * _safe_number(month_profile.get("price_factor"), 1.0),
        6,
    )
    return {
        "status": "safe_mode_regionalized",
        "source": "aurion.safe_mode.regionalized",
        "code": price_code,
        "uf": resolved_uf,
        "month": resolved_month,
        "macro_region": region_profile.get("macro_region"),
        "region_multiplier": _safe_number(region_profile.get("price_multiplier"), 1.0),
        "month_factor": _safe_number(month_profile.get("price_factor"), 1.0),
        "combined_factor": combined_factor,
        "base_unit_cost": round(base_unit_cost, 2) if base_unit_cost > 0 else None,
        "regional_unit_cost": round(base_unit_cost * combined_factor, 2) if base_unit_cost > 0 else None,
        "price_band": _regional_price_band(base_unit_cost) if base_unit_cost > 0 else {},
    }


def _normalize_family_entry(
    family_id: str,
    payload: Mapping[str, Any],
    *,
    source: str,
) -> Dict[str, Any]:
    discipline = _safe_text(payload.get("discipline")).lower() or None
    category = _safe_text(payload.get("category")).lower() or None
    unit_rule = _category_unit_rule(discipline, category)
    composition = payload.get("composition") if isinstance(payload.get("composition"), list) else payload.get("coefficients")
    coefficients = composition if isinstance(composition, list) else []
    region_month_applicability = _build_region_month_applicability(payload)
    price_code = _resolve_entry_price_code(payload)
    base_unit_cost = _safe_number((_load_pricebook().get(price_code or "") or {}).get("unit_cost"), 0.0)
    return {
        "family_type": _safe_text(payload.get("family_type"), family_id).lower(),
        "human_label": _safe_text(payload.get("human_label")) or _safe_text(payload.get("label")) or family_id.replace("_", " ").title(),
        "discipline": discipline,
        "category": category,
        "sinapi_code": _safe_text(payload.get("sinapi_code")) or None,
        "composition_code": _safe_text(payload.get("composition_code")) or None,
        "unit": _safe_text(payload.get("unit"), _safe_text(unit_rule.get("unit"), "un")),
        "quantity_method": _safe_text(payload.get("quantity_method"), _safe_text(unit_rule.get("quantity_method"), "count")),
        "composition": deepcopy(coefficients),
        "coefficients": deepcopy(coefficients),
        "fallback_price_logic": deepcopy(payload.get("fallback_price_logic")) if isinstance(payload.get("fallback_price_logic"), Mapping) else {},
        "region_month_applicability": region_month_applicability,
        "price_band": _regional_price_band(base_unit_cost) if base_unit_cost > 0 else {},
        "abnt_norms_applicable": list(payload.get("abnt_norms_applicable") or []),
        "market_group": _safe_text(payload.get("market_group")) or None,
        "source": source,
    }


def _load_family_sinapi_table() -> Dict[str, Dict[str, Any]]:
    table: Dict[str, Dict[str, Any]] = {}
    for family_id, item in _load_json_table(SINAPI_TABLE_PATH).items():
        if isinstance(item, Mapping):
            normalized_family = _safe_text(family_id).lower()
            if normalized_family:
                table[normalized_family] = _normalize_family_entry(normalized_family, item, source="sinapi_table")
    for family_id, item in _load_json_table(SINAPI_EXPANDED_TABLE_PATH).items():
        if isinstance(item, Mapping):
            normalized_family = _safe_text(family_id).lower()
            if normalized_family and normalized_family not in table:
                table[normalized_family] = _normalize_family_entry(normalized_family, item, source="sinapi_expanded_table")
    for family_id, item in _load_json_table(SINAPI_FAMILY_MAPPING_PATH).items():
        if isinstance(item, Mapping):
            normalized_family = _safe_text(family_id).lower()
            if normalized_family and normalized_family not in table:
                table[normalized_family] = _normalize_family_entry(normalized_family, item, source="sinapi_family_mapping")
    return table


def list_family_sinapi_bindings(
    *,
    discipline: str | None = None,
    category: str | None = None,
    query: str | None = None,
    uf: str | None = None,
    month: str | None = None,
    limit: int = 200,
) -> List[Dict[str, Any]]:
    normalized_discipline = _safe_text(discipline).lower()
    normalized_category = _safe_text(category).lower()
    normalized_query = _safe_text(query).lower()
    items = []
    for item in _load_family_sinapi_table().values():
        if normalized_discipline and _safe_text(item.get("discipline")).lower() != normalized_discipline:
            continue
        if normalized_category and _safe_text(item.get("category")).lower() != normalized_category:
            continue
        search_blob = " ".join(
            [
                _safe_text(item.get("family_type")),
                _safe_text(item.get("human_label")),
                _safe_text(item.get("sinapi_code")),
                _safe_text(item.get("composition_code")),
                _safe_text(item.get("market_group")),
            ]
        ).lower()
        if normalized_query and normalized_query not in search_blob:
            continue
        items.append(
            {
                **dict(item),
                "regional_price_preview": build_family_regional_price_preview(item, uf=uf, month=month),
            }
        )
    items.sort(key=lambda current: (_safe_text(current.get("discipline")), _safe_text(current.get("category")), _safe_text(current.get("human_label"))))
    return items[: max(1, int(limit or 200))]


def get_family_sinapi_detail(
    family_type: str,
    *,
    uf: str | None = None,
    month: str | None = None,
) -> Dict[str, Any] | None:
    normalized_family = _safe_text(family_type).lower()
    if not normalized_family:
        return None
    detail = deepcopy(_load_family_sinapi_table().get(normalized_family))
    if not isinstance(detail, dict):
        return None
    detail["regional_price_preview"] = build_family_regional_price_preview(detail, uf=uf, month=month)
    return detail


def get_family_sinapi_coverage_report() -> Dict[str, Any]:
    table = _load_family_sinapi_table()
    by_discipline: Dict[str, int] = defaultdict(int)
    by_category: Dict[str, int] = defaultdict(int)
    by_source: Dict[str, int] = defaultdict(int)
    for item in table.values():
        by_discipline[_safe_text(item.get("discipline"), "unknown")] += 1
        by_category[_safe_text(item.get("category"), "unknown")] += 1
        by_source[_safe_text(item.get("source"), "unknown")] += 1
    return {
        "family_count": len(table),
        "region_month_enriched_count": len([item for item in table.values() if item.get("region_month_applicability")]),
        "supported_uf_count": len(SAFE_MODE_REGION_PROFILES),
        "supported_month_count": len(SAFE_MODE_MONTH_FACTORS),
        "discipline_counts": dict(sorted(by_discipline.items())),
        "category_counts": dict(sorted(by_category.items())),
        "source_counts": dict(sorted(by_source.items())),
        "sample_families": sorted(table.keys())[:20],
    }


def resolve_family_sinapi_mapping(
    *,
    discipline: str | None,
    category: str | None,
    family_type: str | None = None,
    uf: str | None = None,
    month: str | None = None,
) -> Dict[str, Any]:
    normalized_family = _safe_text(family_type).lower()
    normalized_category = _safe_text(category).lower()
    table = _load_family_sinapi_table()

    if normalized_family and normalized_family in table:
        entry = dict(table[normalized_family])
        return {
            "sinapi_code": _safe_text(entry.get("sinapi_code")) or None,
            "unit": _safe_text(entry.get("unit"), "un"),
            "quantity_method": _safe_text(entry.get("quantity_method"), _safe_text(_category_unit_rule(entry.get("discipline"), normalized_category).get("quantity_method"), "count")),
            "family_type": normalized_family or None,
            "composition": list(entry.get("composition") or []),
            "composition_code": _safe_text(entry.get("composition_code")) or None,
            "human_label": _safe_text(entry.get("human_label")) or None,
            "discipline": _safe_text(entry.get("discipline")) or discipline,
            "category": _safe_text(entry.get("category")) or category,
            "fallback_price_logic": deepcopy(entry.get("fallback_price_logic")) if isinstance(entry.get("fallback_price_logic"), Mapping) else {},
            "region_month_applicability": deepcopy(entry.get("region_month_applicability")) if isinstance(entry.get("region_month_applicability"), Mapping) else {},
            "price_band": deepcopy(entry.get("price_band")) if isinstance(entry.get("price_band"), Mapping) else {},
            "regional_price_preview": build_family_regional_price_preview(entry, uf=uf, month=month),
            "source": "sinapi_table" if _safe_text(entry.get("source")) == "sinapi_expanded_table" else _safe_text(entry.get("source"), "sinapi_table"),
        }

    return suggest_family_cost_binding(
        discipline=discipline,
        category=category,
        family_type=family_type,
        uf=uf,
        month=month,
    )


def suggest_family_cost_binding(
    *,
    discipline: str | None,
    category: str | None,
    family_type: str | None = None,
    uf: str | None = None,
    month: str | None = None,
) -> Dict[str, Any]:
    table_binding = None
    normalized_family = _safe_text(family_type).lower()
    if normalized_family:
        table = _load_family_sinapi_table()
        if normalized_family in table:
            entry = dict(table[normalized_family])
            table_binding = {
                "sinapi_code": _safe_text(entry.get("sinapi_code")) or None,
                "unit": _safe_text(entry.get("unit"), "un"),
                "quantity_method": _safe_text(entry.get("quantity_method"), "count"),
                "family_type": normalized_family or None,
                "composition": list(entry.get("composition") or []),
                "composition_code": _safe_text(entry.get("composition_code")) or None,
                "human_label": _safe_text(entry.get("human_label")) or None,
                "discipline": _safe_text(entry.get("discipline")) or discipline,
                "category": _safe_text(entry.get("category")) or category,
                "fallback_price_logic": deepcopy(entry.get("fallback_price_logic")) if isinstance(entry.get("fallback_price_logic"), Mapping) else {},
                "region_month_applicability": deepcopy(entry.get("region_month_applicability")) if isinstance(entry.get("region_month_applicability"), Mapping) else {},
                "price_band": deepcopy(entry.get("price_band")) if isinstance(entry.get("price_band"), Mapping) else {},
                "regional_price_preview": build_family_regional_price_preview(entry, uf=uf, month=month),
                "source": "sinapi_table" if _safe_text(entry.get("source")) == "sinapi_expanded_table" else _safe_text(entry.get("source"), "sinapi_table"),
            }
    if table_binding:
        return table_binding

    normalized_discipline = _safe_text(discipline).lower()
    normalized_category = _safe_text(category).lower()
    binding = dict(FAMILY_BINDINGS.get((normalized_discipline, normalized_category), {}))
    if binding:
        binding["source"] = "family_binding"
        binding["family_type"] = _safe_text(family_type) or None
        binding["regional_price_preview"] = build_family_regional_price_preview(
            {
                "sinapi_code": binding.get("sinapi_code"),
                "fallback_price_logic": {"base_code": binding.get("sinapi_code")},
            },
            uf=uf,
            month=month,
        )
        return binding
    fallback_binding = {
        "door": {"sinapi_code": "SINAPI_003", "unit": "un", "quantity_method": "count"},
        "window": {"sinapi_code": "SINAPI_004", "unit": "un", "quantity_method": "count"},
        "wall": {"sinapi_code": "SINAPI_001", "unit": "m2", "quantity_method": "area"},
        "slab": {"sinapi_code": "SINAPI_002", "unit": "m2", "quantity_method": "area"},
        "beam": {"sinapi_code": "SINAPI_002", "unit": "m", "quantity_method": "length"},
        "column": {"sinapi_code": "SINAPI_002", "unit": "m", "quantity_method": "height"},
        "roof": {"sinapi_code": "CUSTOM_ARCH_ROOF_LIGHT", "unit": "m2", "quantity_method": "area"},
        "stair": {"sinapi_code": "CUSTOM_ARCH_STAIR", "unit": "un", "quantity_method": "count"},
        "foundation": {"sinapi_code": "CUSTOM_STRUCT_FOUNDATION", "unit": "m3", "quantity_method": "volume"},
        "outlet": {"sinapi_code": "CUSTOM_ELEC_OUTLET", "unit": "un", "quantity_method": "count"},
        "light": {"sinapi_code": "CUSTOM_ELEC_LIGHT", "unit": "un", "quantity_method": "count"},
        "panel": {"sinapi_code": "CUSTOM_ELEC_PANEL", "unit": "un", "quantity_method": "count"},
        "conduit": {"sinapi_code": "CUSTOM_ELEC_CONDUIT", "unit": "m", "quantity_method": "length"},
        "pipe": {"sinapi_code": "CUSTOM_HYD_PIPE", "unit": "m", "quantity_method": "length"},
        "fitting": {"sinapi_code": "CUSTOM_HYD_FITTING", "unit": "un", "quantity_method": "count"},
        "sanitary": {"sinapi_code": "CUSTOM_HYD_FIXTURE", "unit": "un", "quantity_method": "count"},
        "pump": {"sinapi_code": "CUSTOM_HYD_PUMP", "unit": "un", "quantity_method": "count"},
        "reservoir": {"sinapi_code": "CUSTOM_HYD_RESERVOIR", "unit": "un", "quantity_method": "count"},
    }.get(normalized_category, {})
    return {
        "sinapi_code": fallback_binding.get("sinapi_code"),
        "unit": fallback_binding.get("unit", "un"),
        "quantity_method": fallback_binding.get("quantity_method", "count"),
        "source": "minerva_safe_suggestion",
        "family_type": _safe_text(family_type) or None,
        "regional_price_preview": build_family_regional_price_preview(
            {
                "sinapi_code": fallback_binding.get("sinapi_code"),
                "fallback_price_logic": {"base_code": fallback_binding.get("sinapi_code")},
            },
            uf=uf,
            month=month,
        ),
    }


def bind_unified_cost_fields(payload: Mapping[str, Any]) -> Dict[str, Any]:
    normalized = dict(payload)
    suggestion = suggest_family_cost_binding(
        discipline=_safe_text(payload.get("discipline")),
        category=_safe_text(payload.get("category") or payload.get("type")),
        family_type=_safe_text(payload.get("family_id") or payload.get("family_type")),
    )
    normalized.setdefault("sinapi_code", suggestion.get("sinapi_code"))
    normalized.setdefault(
        "cost_composition",
        {
            "code": suggestion.get("sinapi_code"),
            "unit": suggestion.get("unit"),
            "quantity_method": suggestion.get("quantity_method"),
            "source": suggestion.get("source"),
            "regionalization_available": True,
        },
    )
    return normalized


def _length_from_points(start: Iterable[Any], end: Iterable[Any]) -> float:
    start_values = list(start)
    end_values = list(end)
    dx = _safe_number(end_values[0] if len(end_values) > 0 else 0.0) - _safe_number(start_values[0] if len(start_values) > 0 else 0.0)
    dy = _safe_number(end_values[1] if len(end_values) > 1 else 0.0) - _safe_number(start_values[1] if len(start_values) > 1 else 0.0)
    dz = _safe_number(end_values[2] if len(end_values) > 2 else 0.0) - _safe_number(start_values[2] if len(start_values) > 2 else 0.0)
    return max((dx * dx + dy * dy + dz * dz) ** 0.5, 0.0)


def _element_quantity(element: Mapping[str, Any]) -> float:
    cost_composition = element.get("cost_composition") if isinstance(element.get("cost_composition"), Mapping) else {}
    quantity_method = _safe_text(cost_composition.get("quantity_method"), "count")
    category = _safe_text(element.get("type") or element.get("category")).lower()

    if quantity_method == "area":
        dimensions = element.get("dimensions") if isinstance(element.get("dimensions"), (list, tuple)) else []
        geometry_ref = element.get("geometry_ref") if isinstance(element.get("geometry_ref"), Mapping) else {}
        dimensions_m = geometry_ref.get("dimensions_m") if isinstance(geometry_ref.get("dimensions_m"), Mapping) else {}
        width = _safe_number(dimensions_m.get("width") or dimensions_m.get("length") or (dimensions[0] if len(dimensions) > 0 else 0.0), 0.0)
        height = _safe_number(dimensions_m.get("height") or (dimensions[2] if len(dimensions) > 2 else 0.0), 0.0)
        depth = _safe_number(dimensions_m.get("depth") or (dimensions[1] if len(dimensions) > 1 else 0.0), 0.0)
        if category in {"slab", "pool", "roof"}:
            return round(max(width, 0.0) * max(depth, 0.0), 3)
        return round(max(width, 0.0) * max(height, 0.0), 3)

    if quantity_method == "length":
        if isinstance(element.get("start"), (list, tuple)) and isinstance(element.get("end"), (list, tuple)):
            return round(_length_from_points(element.get("start", []), element.get("end", [])), 3)
        dimensions = element.get("dimensions") if isinstance(element.get("dimensions"), (list, tuple)) else []
        geometry_ref = element.get("geometry_ref") if isinstance(element.get("geometry_ref"), Mapping) else {}
        dimensions_m = geometry_ref.get("dimensions_m") if isinstance(geometry_ref.get("dimensions_m"), Mapping) else {}
        return round(_safe_number(dimensions_m.get("length") or (dimensions[0] if len(dimensions) > 0 else 0.0), 1.0), 3)

    if quantity_method == "height":
        dimensions = element.get("dimensions") if isinstance(element.get("dimensions"), (list, tuple)) else []
        geometry_ref = element.get("geometry_ref") if isinstance(element.get("geometry_ref"), Mapping) else {}
        dimensions_m = geometry_ref.get("dimensions_m") if isinstance(geometry_ref.get("dimensions_m"), Mapping) else {}
        return round(_safe_number(dimensions_m.get("height") or element.get("height_m") or (dimensions[2] if len(dimensions) > 2 else 0.0), 1.0), 3)

    if quantity_method == "volume":
        width = _safe_number(element.get("width_m"), 0.0)
        depth = _safe_number(element.get("depth_m"), 0.0)
        height = _safe_number(element.get("height_m"), 0.0)
        if not width or not depth or not height:
            geometry_ref = element.get("geometry_ref") if isinstance(element.get("geometry_ref"), Mapping) else {}
            dimensions_m = geometry_ref.get("dimensions_m") if isinstance(geometry_ref.get("dimensions_m"), Mapping) else {}
            width = width or _safe_number(dimensions_m.get("width"), 0.0)
            depth = depth or _safe_number(dimensions_m.get("depth"), 0.0)
            height = height or _safe_number(dimensions_m.get("height"), 0.0)
        return round(max(width, 0.0) * max(depth, 0.0) * max(height, 0.0), 3)

    return 1.0


def _interior_elements(project_id: str, revision_id: str) -> List[Dict[str, Any]]:
    store = load_discipline_store(project_id, revision_id, "interior", {"layouts": []})
    elements: List[Dict[str, Any]] = []
    for layout in store.get("layouts", []):
        if not isinstance(layout, Mapping):
            continue
        for item in layout.get("furniture", []):
            if not isinstance(item, Mapping):
                continue
            normalized = apply_unified_element_contract(
                bind_unified_cost_fields(
                    {
                        **dict(item),
                        "category": item.get("category") or item.get("type"),
                        "type": item.get("type"),
                        "discipline": "interior",
                    }
                ),
                element_id=item.get("id"),
                discipline="interior",
            )
            elements.append(normalized)
    return elements


def _electrical_elements(project_id: str, revision_id: str) -> List[Dict[str, Any]]:
    store = load_discipline_store(project_id, revision_id, "electrical", {"points": [], "circuits": [], "conduits": []})
    elements: List[Dict[str, Any]] = []
    for collection, category_key in (("points", "point_type"), ("circuits", None), ("conduits", None)):
        for item in store.get(collection, []):
            if not isinstance(item, Mapping):
                continue
            normalized = apply_unified_element_contract(
                bind_unified_cost_fields(
                    {
                        **dict(item),
                        "category": _safe_text(item.get(category_key) if category_key else collection[:-1], collection[:-1]),
                        "type": _safe_text(item.get(category_key) if category_key else collection[:-1], collection[:-1]),
                        "discipline": "electrical",
                    }
                ),
                element_id=item.get("id"),
                discipline="electrical",
            )
            elements.append(normalized)
    return elements


def _hydraulic_elements(project_id: str, revision_id: str) -> List[Dict[str, Any]]:
    store = load_discipline_store(project_id, revision_id, "hydraulic", {"networks": []})
    elements: List[Dict[str, Any]] = []
    for network in store.get("networks", []):
        if not isinstance(network, Mapping):
            continue
        for collection, category in (
            ("segments", "pipe"),
            ("reservoirs", "reservoir"),
            ("pumps", "pump"),
            ("fixtures", "sanitary"),
        ):
            for item in network.get(collection, []):
                if not isinstance(item, Mapping):
                    continue
                normalized = apply_unified_element_contract(
                    bind_unified_cost_fields(
                        {
                            **dict(item),
                            "category": category,
                            "type": category,
                            "discipline": "hydraulic",
                        }
                    ),
                    element_id=item.get("id"),
                    discipline="hydraulic",
                )
                elements.append(normalized)
    return elements


def _structural_elements(project_id: str, revision_id: str) -> List[Dict[str, Any]]:
    store = load_discipline_store(project_id, revision_id, "structural", {"analyses": []})
    elements: List[Dict[str, Any]] = []
    for analysis in store.get("analyses", []):
        if not isinstance(analysis, Mapping):
            continue
        for collection, category in (("columns", "column"), ("beams", "beam"), ("foundations", "foundation")):
            for item in analysis.get(collection, []):
                if not isinstance(item, Mapping):
                    continue
                normalized = apply_unified_element_contract(
                    bind_unified_cost_fields(
                        {
                            **dict(item),
                            "category": category,
                            "type": category,
                            "discipline": "structural",
                        }
                    ),
                    element_id=item.get("id"),
                    discipline="structural",
                )
                elements.append(normalized)
    return elements


def _all_project_elements(project_id: str, revision_id: str) -> List[Dict[str, Any]]:
    return [
        *_interior_elements(project_id, revision_id),
        *_electrical_elements(project_id, revision_id),
        *_hydraulic_elements(project_id, revision_id),
        *_structural_elements(project_id, revision_id),
    ]


def estimate_project_cost(
    project_id: str,
    *,
    revision_id: str | None = None,
    month: str | None = None,
    uf: str | None = None,
) -> Dict[str, Any]:
    resolved_revision = revision_id
    if not resolved_revision:
        latest = get_latest_revision(project_id)
        if latest is None:
            raise ValueError(f"Project {project_id} has no revisions")
        resolved_revision = latest.revision_id

    resolved_month = _resolve_safe_mode_month(month)
    resolved_uf = _resolve_safe_mode_uf(uf)
    region_profile = _safe_mode_region_profile(resolved_uf)
    month_profile = _safe_mode_month_profile(resolved_month)
    regional_factor = round(
        _safe_number(region_profile.get("price_multiplier"), 1.0) * _safe_number(month_profile.get("price_factor"), 1.0),
        6,
    )
    pricebook = _load_pricebook()
    items = _all_project_elements(project_id, resolved_revision)
    breakdown: List[Dict[str, Any]] = []
    discipline_totals: Dict[str, Dict[str, Any]] = defaultdict(lambda: {"count": 0, "priced_count": 0, "subtotal": 0.0})
    total_cost = 0.0
    missing_prices = 0

    for element in items:
        sinapi_code = _safe_text(element.get("sinapi_code"))
        category = _safe_text(element.get("type") or element.get("category"))
        pricing = pricebook.get(sinapi_code or "")
        quantity = _element_quantity(element)
        unit = _safe_text((element.get("cost_composition") or {}).get("unit"), "un")
        base_unit_price = _safe_number((pricing or {}).get("unit_cost"), -1.0)
        unit_price = round(base_unit_price * regional_factor, 2) if base_unit_price >= 0 else -1.0
        subtotal = round(quantity * unit_price, 2) if unit_price >= 0 else None
        if subtotal is None:
            missing_prices += 1
        else:
            total_cost += subtotal

        discipline = _safe_text(element.get("discipline"), "unknown")
        discipline_totals[discipline]["count"] += 1
        if subtotal is not None:
            discipline_totals[discipline]["priced_count"] += 1
            discipline_totals[discipline]["subtotal"] = round(
                _safe_number(discipline_totals[discipline]["subtotal"]) + subtotal,
                2,
            )

        breakdown.append(
            {
                "element_id": _safe_text(element.get("element_id") or element.get("id")),
                "discipline": discipline,
                "category": category,
                "family_id": _safe_text(element.get("family_id")),
                "catalog_item_id": _safe_text(element.get("catalog_item_id")) or None,
                "sinapi_code": sinapi_code or None,
                "unit": unit,
                "quantity": quantity,
                "base_unit_price": None if base_unit_price < 0 else base_unit_price,
                "unit_price": None if unit_price < 0 else unit_price,
                "subtotal": subtotal,
                "priced": subtotal is not None,
                "cost_composition": dict(element.get("cost_composition") or {}),
                "suggestion_source": _safe_text((element.get("cost_composition") or {}).get("source")) or None,
                "regional_context": {
                    "uf": resolved_uf,
                    "month": resolved_month,
                    "macro_region": region_profile.get("macro_region"),
                    "region_multiplier": _safe_number(region_profile.get("price_multiplier"), 1.0),
                    "month_factor": _safe_number(month_profile.get("price_factor"), 1.0),
                    "combined_factor": regional_factor,
                },
                "recommendation": (
                    "Completar binding real com SINAPI ou aceitar sugestao SAFE MODE do Minerva."
                    if subtotal is None
                    else None
                ),
            }
        )

    return {
        "project_id": project_id,
        "revision_id": resolved_revision,
        "month": resolved_month,
        "uf": resolved_uf,
        "currency": "BRL",
        "discipline_totals": discipline_totals,
        "elements": breakdown,
        "total_cost": round(total_cost, 2),
        "missing_prices_count": missing_prices,
        "regionalization": {
            "status": "safe_mode_regionalized",
            "uf": resolved_uf,
            "month": resolved_month,
            "macro_region": region_profile.get("macro_region"),
            "region_multiplier": _safe_number(region_profile.get("price_multiplier"), 1.0),
            "month_factor": _safe_number(month_profile.get("price_factor"), 1.0),
            "combined_factor": regional_factor,
            "source": "aurion.safe_mode.regionalized",
        },
        "safe_mode": True,
    }
