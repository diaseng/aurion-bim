from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import generate_system_report as gsr


DOCS_DIR = ROOT / "docs"
REPORTS_DIR = DOCS_DIR / "reports"
CATALOG_PATH = ROOT / "catalog" / "catalog.json"
PRICEBOOK_PATH = ROOT / "aurion_data" / "saturno" / "pricebook.json"
SINAPI_EXPANDED_TABLE_PATH = ROOT / "apps" / "saturno" / "sinapi_expanded_table.json"
SINAPI_FAMILY_MAPPING_PATH = ROOT / "apps" / "saturno" / "sinapi_family_mapping.json"
SINAPI_UNIT_RULES_PATH = ROOT / "apps" / "saturno" / "sinapi_unit_rules.json"

MARKET_MATRIX_MD_PATH = DOCS_DIR / "MODULE_FUNCTION_MATRIX_MARKET_GRADE.md"
MARKET_MATRIX_JSON_PATH = DOCS_DIR / "MODULE_FUNCTION_MATRIX_MARKET_GRADE.json"
CATALOG_TECHNICAL_COVERAGE_PATH = REPORTS_DIR / "catalog_technical_coverage.json"
MODULE_REFINEMENT_REPORT_PATH = REPORTS_DIR / "module_refinement_report.md"

TECHNICAL_SPECS_DIR = ROOT / "catalog" / "technical_specs"
FAMILY_TEMPLATES_DIR = ROOT / "catalog" / "family_templates"
MATERIAL_PROFILES_DIR = ROOT / "catalog" / "material_profiles"
IFC_BINDINGS_DIR = ROOT / "catalog" / "ifc_bindings"
SINAPI_BINDINGS_DIR = ROOT / "catalog" / "sinapi_bindings"


CANONICAL_MODULE_ORDER = [
    "vesta",
    "structural",
    "hydraulic",
    "electrical",
    "interior",
    "topos",
    "flora",
    "naiade",
    "saturno",
    "catalog",
    "ifc",
    "core",
    "orchestrator",
    "knowledge",
    "ai",
    "stadium",
    "apolo",
    "athena",
    "minerva",
    "apollo",
    "poseidon",
    "hephaestus",
]


PRICE_GROUPS: Dict[str, Dict[str, Any]] = {
    "SINAPI_001": {"name": "Parede e vedacao base", "category": "wall", "unit": "m2", "unit_cost": 150.0},
    "SINAPI_002": {"name": "Estrutura de concreto base", "category": "slab", "unit": "m2", "unit_cost": 200.0},
    "SINAPI_003": {"name": "Porta base", "category": "door", "unit": "un", "unit_cost": 500.0},
    "SINAPI_004": {"name": "Janela base", "category": "window", "unit": "un", "unit_cost": 300.0},
    "CUSTOM_ARCH_ROOF_LIGHT": {"name": "Cobertura leve", "category": "roof", "unit": "m2", "unit_cost": 180.0},
    "CUSTOM_ARCH_STAIR": {"name": "Escada arquitetonica", "category": "stair", "unit": "un", "unit_cost": 2200.0},
    "CUSTOM_STRUCT_FOUNDATION": {"name": "Fundacao em concreto", "category": "foundation", "unit": "m3", "unit_cost": 420.0},
    "CUSTOM_STRUCT_FORMWORK": {"name": "Forma estrutural", "category": "formwork", "unit": "m2", "unit_cost": 98.0},
    "CUSTOM_STRUCT_REBAR": {"name": "Armadura estrutural", "category": "rebar", "unit": "kg", "unit_cost": 11.5},
    "CUSTOM_ELEC_OUTLET": {"name": "Ponto de tomada", "category": "outlet", "unit": "un", "unit_cost": 95.0},
    "CUSTOM_ELEC_SWITCH": {"name": "Interruptor", "category": "switch", "unit": "un", "unit_cost": 38.0},
    "CUSTOM_ELEC_PANEL": {"name": "Quadro eletrico", "category": "panel", "unit": "un", "unit_cost": 680.0},
    "CUSTOM_ELEC_CONDUIT": {"name": "Eletroduto", "category": "conduit", "unit": "m", "unit_cost": 12.0},
    "CUSTOM_ELEC_CABLE": {"name": "Cabo eletrico", "category": "cable", "unit": "m", "unit_cost": 9.5},
    "CUSTOM_ELEC_LIGHT": {"name": "Luminaria", "category": "light", "unit": "un", "unit_cost": 135.0},
    "CUSTOM_ELEC_SPDA": {"name": "Componente SPDA", "category": "spda", "unit": "un", "unit_cost": 240.0},
    "CUSTOM_ELEC_GROUNDING": {"name": "Aterramento", "category": "grounding", "unit": "un", "unit_cost": 180.0},
    "CUSTOM_HYD_PIPE": {"name": "Tubulacao hidraulica", "category": "pipe", "unit": "m", "unit_cost": 16.0},
    "CUSTOM_HYD_FITTING": {"name": "Conexao hidraulica", "category": "fitting", "unit": "un", "unit_cost": 24.0},
    "CUSTOM_HYD_FIXTURE": {"name": "Louca e metal", "category": "sanitary", "unit": "un", "unit_cost": 260.0},
    "CUSTOM_HYD_VALVE": {"name": "Valvula hidraulica", "category": "valve", "unit": "un", "unit_cost": 62.0},
    "CUSTOM_HYD_PUMP": {"name": "Bomba", "category": "pump", "unit": "un", "unit_cost": 1450.0},
    "CUSTOM_HYD_RESERVOIR": {"name": "Reservatorio", "category": "reservoir", "unit": "un", "unit_cost": 890.0},
    "CUSTOM_HYD_DRAINAGE": {"name": "Drenagem e caixa", "category": "drainage", "unit": "un", "unit_cost": 84.0},
    "CUSTOM_INTERIOR_JOINERY": {"name": "Marcenaria e mobiliario fixo", "category": "cabinetry", "unit": "m", "unit_cost": 420.0},
    "CUSTOM_LANDSCAPE_ITEM": {"name": "Paisagismo construido", "category": "vegetation", "unit": "un", "unit_cost": 145.0},
    "CUSTOM_POOL_WATERPROOFING": {"name": "Piscina e impermeabilizacao", "category": "pool", "unit": "m2", "unit_cost": 128.0},
    "CUSTOM_TERRAIN_INFRA": {"name": "Infraestrutura externa", "category": "external_flooring", "unit": "m2", "unit_cost": 58.0},
    "CUSTOM_ARCH_FINISH": {"name": "Acabamento arquitetonico", "category": "floor_finish", "unit": "m2", "unit_cost": 72.0},
    "CUSTOM_ARCH_CEILING": {"name": "Forro", "category": "ceiling", "unit": "m2", "unit_cost": 68.0},
    "CUSTOM_ARCH_RAILING": {"name": "Guarda-corpo e corrimao", "category": "railing", "unit": "m", "unit_cost": 210.0},
}


CATEGORY_PRICE_CODE = {
    "wall": "SINAPI_001",
    "floor_finish": "CUSTOM_ARCH_FINISH",
    "ceiling": "CUSTOM_ARCH_CEILING",
    "roof": "CUSTOM_ARCH_ROOF_LIGHT",
    "slab": "SINAPI_002",
    "door": "SINAPI_003",
    "window": "SINAPI_004",
    "stair": "CUSTOM_ARCH_STAIR",
    "railing": "CUSTOM_ARCH_RAILING",
    "accessibility": "CUSTOM_ARCH_FINISH",
    "beam": "SINAPI_002",
    "column": "SINAPI_002",
    "foundation": "CUSTOM_STRUCT_FOUNDATION",
    "formwork": "CUSTOM_STRUCT_FORMWORK",
    "rebar": "CUSTOM_STRUCT_REBAR",
    "excavation": "CUSTOM_TERRAIN_INFRA",
    "outlet": "CUSTOM_ELEC_OUTLET",
    "switch": "CUSTOM_ELEC_SWITCH",
    "panel": "CUSTOM_ELEC_PANEL",
    "conduit": "CUSTOM_ELEC_CONDUIT",
    "cable": "CUSTOM_ELEC_CABLE",
    "light": "CUSTOM_ELEC_LIGHT",
    "spda": "CUSTOM_ELEC_SPDA",
    "grounding": "CUSTOM_ELEC_GROUNDING",
    "pipe": "CUSTOM_HYD_PIPE",
    "hot_water_pipe": "CUSTOM_HYD_PIPE",
    "sewage_pipe": "CUSTOM_HYD_PIPE",
    "rainwater_pipe": "CUSTOM_HYD_PIPE",
    "fitting": "CUSTOM_HYD_FITTING",
    "sanitary": "CUSTOM_HYD_FIXTURE",
    "valve": "CUSTOM_HYD_VALVE",
    "pump": "CUSTOM_HYD_PUMP",
    "reservoir": "CUSTOM_HYD_RESERVOIR",
    "drainage": "CUSTOM_HYD_DRAINAGE",
    "cabinetry": "CUSTOM_INTERIOR_JOINERY",
    "bench": "CUSTOM_INTERIOR_JOINERY",
    "wardrobe": "CUSTOM_INTERIOR_JOINERY",
    "furniture": "CUSTOM_INTERIOR_JOINERY",
    "vegetation": "CUSTOM_LANDSCAPE_ITEM",
    "irrigation": "CUSTOM_TERRAIN_INFRA",
    "pool": "CUSTOM_POOL_WATERPROOFING",
    "external_flooring": "CUSTOM_TERRAIN_INFRA",
}


UNIT_RULES = {
    "wall": {"unit": "m2", "quantity_method": "area"},
    "floor_finish": {"unit": "m2", "quantity_method": "area"},
    "ceiling": {"unit": "m2", "quantity_method": "area"},
    "roof": {"unit": "m2", "quantity_method": "area"},
    "slab": {"unit": "m2", "quantity_method": "area"},
    "door": {"unit": "un", "quantity_method": "count"},
    "window": {"unit": "un", "quantity_method": "count"},
    "stair": {"unit": "un", "quantity_method": "count"},
    "railing": {"unit": "m", "quantity_method": "length"},
    "accessibility": {"unit": "un", "quantity_method": "count"},
    "beam": {"unit": "m", "quantity_method": "length"},
    "column": {"unit": "m", "quantity_method": "height"},
    "foundation": {"unit": "m3", "quantity_method": "volume"},
    "formwork": {"unit": "m2", "quantity_method": "area"},
    "rebar": {"unit": "kg", "quantity_method": "count"},
    "excavation": {"unit": "m3", "quantity_method": "volume"},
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
    "external_flooring": {"unit": "m2", "quantity_method": "area"},
}


IFC_CLASS_BY_CATEGORY = {
    "wall": "IfcWall",
    "door": "IfcDoor",
    "window": "IfcWindow",
    "slab": "IfcSlab",
    "roof": "IfcRoof",
    "stair": "IfcStair",
    "railing": "IfcRailing",
    "beam": "IfcBeam",
    "column": "IfcColumn",
    "foundation": "IfcFooting",
    "outlet": "IfcOutlet",
    "switch": "IfcSwitchingDevice",
    "panel": "IfcElectricDistributionBoard",
    "conduit": "IfcCableCarrierSegment",
    "cable": "IfcCableSegment",
    "light": "IfcLightFixture",
    "pipe": "IfcPipeSegment",
    "hot_water_pipe": "IfcPipeSegment",
    "sewage_pipe": "IfcPipeSegment",
    "rainwater_pipe": "IfcPipeSegment",
    "fitting": "IfcPipeFitting",
    "sanitary": "IfcSanitaryTerminal",
    "valve": "IfcValve",
    "pump": "IfcPump",
    "reservoir": "IfcTank",
    "drainage": "IfcWasteTerminal",
    "furniture": "IfcFurniture",
    "cabinetry": "IfcFurniture",
    "bench": "IfcFurniture",
    "wardrobe": "IfcFurniture",
    "vegetation": "IfcGeographicElement",
    "irrigation": "IfcDistributionControlElement",
    "pool": "IfcBuildingElementProxy",
    "external_flooring": "IfcCovering",
}


RULES_BY_CATEGORY = {
    "wall": ["wall-hosting", "quantity-check"],
    "door": ["hosted-openings", "clear-opening"],
    "window": ["hosted-openings", "room-daylight"],
    "slab": ["level-anchor", "quantity-check"],
    "roof": ["drainage-hint", "slope-check"],
    "stair": ["rise-run-balance", "access-route"],
    "beam": ["pre-dimensioning", "load-path"],
    "column": ["pre-dimensioning", "continuity-check"],
    "foundation": ["soil-support-hint", "volume-check"],
    "outlet": ["circuit-balance", "room-demand"],
    "switch": ["switching-logic", "accessibility-height"],
    "panel": ["panel-sizing", "breaker-suggestion"],
    "conduit": ["routing-hint", "material-summary"],
    "cable": ["cable-sizing", "load-summary"],
    "light": ["lighting-density", "emergency-check"],
    "pipe": ["pressure-check", "continuity-check"],
    "hot_water_pipe": ["pressure-check", "temperature-class"],
    "sewage_pipe": ["slope-check", "continuity-check"],
    "rainwater_pipe": ["rainfall-capacity", "drainage-check"],
    "fitting": ["network-junction", "pressure-check"],
    "sanitary": ["fixture-connection", "room-preset"],
    "valve": ["maintenance-access", "network-control"],
    "pump": ["hydraulic-summary", "equipment-sizing"],
    "reservoir": ["storage-capacity", "hydraulic-summary"],
    "drainage": ["external-drainage", "inspection-access"],
    "furniture": ["ergonomic-clearance", "room-template"],
    "cabinetry": ["kitchen-template", "joinery-fit"],
    "bench": ["counter-height", "wet-area-fit"],
    "wardrobe": ["storage-template", "clearance-check"],
    "vegetation": ["landscape-grouping", "terrain-anchor"],
    "irrigation": ["irrigation-grouping", "terrain-anchor"],
    "pool": ["waterproofing-hook", "hydraulic-integration"],
    "external_flooring": ["external-access", "terrain-anchor"],
}


NORMS_BY_CATEGORY = {
    "wall": ["NBR 15575", "NBR 15961"],
    "door": ["NBR 9050", "NBR 15930"],
    "window": ["NBR 10821", "NBR 15575"],
    "slab": ["NBR 6118", "NBR 6120"],
    "roof": ["NBR 15575", "NBR 9575"],
    "floor_finish": ["NBR 15575", "NBR 9050"],
    "ceiling": ["NBR 15575"],
    "stair": ["NBR 9050", "NBR 9077"],
    "railing": ["NBR 14718", "NBR 9050"],
    "accessibility": ["NBR 9050"],
    "beam": ["NBR 6118", "NBR 7480"],
    "column": ["NBR 6118", "NBR 7480"],
    "foundation": ["NBR 6122", "NBR 6118"],
    "formwork": ["NBR 15696", "NBR 6118"],
    "rebar": ["NBR 7480", "NBR 6118"],
    "excavation": ["NBR 12266"],
    "outlet": ["NBR 5410", "NBR 9050"],
    "switch": ["NBR 5410", "NBR 9050"],
    "panel": ["NBR 5410", "NBR IEC 61439"],
    "conduit": ["NBR 5410"],
    "cable": ["NBR 5410", "NBR 7288"],
    "light": ["NBR 5413", "NBR 5410"],
    "spda": ["NBR 5419"],
    "grounding": ["NBR 5410", "NBR 5419"],
    "pipe": ["NBR 5626"],
    "hot_water_pipe": ["NBR 5626"],
    "sewage_pipe": ["NBR 8160"],
    "rainwater_pipe": ["NBR 10844"],
    "fitting": ["NBR 5626", "NBR 8160"],
    "sanitary": ["NBR 9050", "NBR 8160"],
    "valve": ["NBR 5626"],
    "pump": ["NBR 5626"],
    "reservoir": ["NBR 5626"],
    "drainage": ["NBR 10844", "NBR 8160"],
    "furniture": ["NBR 15575", "NBR 9050"],
    "cabinetry": ["NBR 15575", "NBR 9050"],
    "bench": ["NBR 9050"],
    "wardrobe": ["NBR 15575"],
    "vegetation": ["NBR 9050"],
    "irrigation": ["NBR 9050"],
    "pool": ["NBR 10339", "NBR 9575"],
    "external_flooring": ["NBR 9050"],
}


MARKET_REFERENCE_BY_MODULE = {
    "vesta": ["Revit", "Edificius"],
    "structural": ["Eberick", "Edificius"],
    "hydraulic": ["Hydros", "Edificius"],
    "electrical": ["Lumine", "Edificius"],
    "interior": ["Promob", "Revit"],
    "topos": ["Edificius", "Civil context"],
    "flora": ["Edificius", "Landscape workflow"],
    "naiade": ["Edificius", "Pool workflow"],
    "saturno": ["SINAPI", "5D workflow"],
    "catalog": ["Revit", "Promob", "Marketplace"],
    "ifc": ["Revit", "Edificius", "OpenBIM"],
    "core": ["Revit cloud coordination", "SaaS workspace"],
    "orchestrator": ["SaaS integration"],
    "knowledge": ["Knowledge base", "Prompted assistance"],
    "ai": ["AI co-pilot"],
    "stadium": ["Sports layout workflow"],
    "apolo": ["Solar workflow"],
    "athena": ["AI analysis"],
    "minerva": ["AI review"],
    "apollo": ["Rendering workflow"],
    "poseidon": ["Structural compute"],
    "hephaestus": ["Constructive workflow"],
}


def _ts() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return deepcopy(default)
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return deepcopy(default)


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip() + "\n", encoding="utf-8")


def _safe_text(value: Any, fallback: str = "") -> str:
    text = str(value or "").strip()
    return text or fallback


def _composition_code(discipline: str, category: str, index: int) -> str:
    return f"{discipline[:4].upper()}-{category[:4].upper()}-{index:03d}"


def _family_payload(
    *,
    family_type: str,
    human_label: str,
    discipline: str,
    category: str,
    index: int,
    modifier: float = 1.0,
    composition_items: List[Dict[str, Any]] | None = None,
    market_group: str | None = None,
) -> Dict[str, Any]:
    price_code = CATEGORY_PRICE_CODE[category]
    unit_rule = UNIT_RULES[category]
    coeffs = composition_items or [{"item": family_type, "coef": round(modifier, 3)}]
    return {
        "family_type": family_type,
        "human_label": human_label,
        "sinapi_code": price_code,
        "composition_code": _composition_code(discipline, category, index),
        "unit": unit_rule["unit"],
        "quantity_method": unit_rule["quantity_method"],
        "coefficients": coeffs,
        "discipline": discipline,
        "category": category,
        "fallback_price_logic": {
            "strategy": "grouped_pricebook_modifier",
            "base_code": price_code,
            "modifier": round(modifier, 3),
            "reason": "market_grade_safe_mode_binding",
        },
        "region_month_applicability": {
            "uf": "BR",
            "reference_month": "sample",
            "source": "aurion.safe_mode.market_grade",
        },
        "market_group": market_group or discipline,
        "abnt_norms_applicable": NORMS_BY_CATEGORY.get(category, []),
    }


def _expand_sinapi_families() -> Dict[str, Dict[str, Any]]:
    families: Dict[str, Dict[str, Any]] = {}
    counters: Dict[str, int] = defaultdict(int)

    def add(
        family_type: str,
        human_label: str,
        discipline: str,
        category: str,
        *,
        modifier: float = 1.0,
        composition_items: List[Dict[str, Any]] | None = None,
        market_group: str | None = None,
    ) -> None:
        counters[f"{discipline}:{category}"] += 1
        families[family_type] = _family_payload(
            family_type=family_type,
            human_label=human_label,
            discipline=discipline,
            category=category,
            index=counters[f"{discipline}:{category}"],
            modifier=modifier,
            composition_items=composition_items,
            market_group=market_group,
        )

    for thickness, modifier in ((9, 0.92), (11, 0.97), (14, 1.0), (19, 1.08)):
        for finish_key, finish_label, finish_modifier in (
            ("raw", "sem revestimento", 0.96),
            ("plastered", "com chapisco e reboco", 1.04),
            ("painted", "com pintura PVA", 1.1),
        ):
            add(
                f"wall_ceramic_{thickness}cm_{finish_key}",
                f"Alvenaria ceramica {thickness} cm {finish_label}",
                "vesta",
                "wall",
                modifier=round(modifier * finish_modifier, 3),
                market_group="architecture",
            )
    add("wall_brick_14cm", "Alvenaria ceramica 14 cm base Aurion", "vesta", "wall", modifier=1.0, market_group="architecture")
    for thickness, modifier in ((14, 1.02), (19, 1.08)):
        for suffix, label, extra in (
            ("base", "vedacao base", 1.0),
            ("structural", "bloco estrutural", 1.12),
            ("acoustic", "bloco de desempenho acustico", 1.18),
        ):
            add(
                f"wall_concrete_block_{thickness}cm_{suffix}",
                f"Bloco de concreto {thickness} cm {label}",
                "vesta",
                "wall",
                modifier=round(modifier * extra, 3),
                market_group="architecture",
            )
    add("wall_block_19cm", "Bloco de concreto 19 cm base Aurion", "vesta", "wall", modifier=1.08, market_group="architecture")
    for thickness, modifier in ((70, 0.94), (90, 1.0), (115, 1.08)):
        for suffix, label, extra in (
            ("standard", "drywall standard", 1.0),
            ("moisture", "drywall RU", 1.09),
            ("acoustic", "drywall acustico", 1.13),
        ):
            add(
                f"wall_drywall_{thickness}mm_{suffix}",
                f"Parede drywall {thickness} mm {label}",
                "vesta",
                "wall",
                modifier=round(modifier * extra, 3),
                market_group="architecture",
            )

    for family_type, human_label, modifier in (
        ("floor_finish_ceramic_standard", "Piso ceramico standard", 1.0),
        ("floor_finish_porcelain_polished", "Porcelanato polido", 1.18),
        ("floor_finish_porcelain_acoustic", "Porcelanato alto trafego", 1.24),
        ("floor_finish_vinyl_commercial", "Piso vinilico comercial", 1.14),
        ("floor_finish_laminate_residential", "Piso laminado residencial", 1.08),
        ("floor_finish_epoxy_industrial", "Piso industrial em resina", 1.22),
        ("floor_finish_concrete_smoothed", "Piso em concreto desempenado", 0.96),
        ("floor_finish_natural_stone", "Piso em pedra natural", 1.36),
        ("floor_finish_non_slip_bathroom", "Piso antiderrapante area molhada", 1.12),
        ("floor_finish_interlocked_paver", "Pavimento intertravado externo", 1.05),
        ("floor_finish_tactile_accessibility", "Piso tatil acessibilidade", 1.15),
        ("external_flooring_pool_deck", "Deck externo para piscina", 1.19),
    ):
        add(
            family_type,
            human_label,
            "vesta" if not family_type.startswith("external_") else "topos",
            "floor_finish" if not family_type.startswith("external_") else "external_flooring",
            modifier=modifier,
            market_group="architecture",
        )

    for family_type, human_label, modifier in (
        ("slab_concrete_10cm", "Laje macica 10 cm", 0.96),
        ("slab_concrete_12cm", "Laje macica 12 cm base Aurion", 1.0),
        ("slab_concrete_15cm", "Laje macica 15 cm", 1.08),
        ("slab_ribbed_light", "Laje nervurada leve", 1.05),
        ("slab_composite_light", "Laje mista leve base Aurion", 1.02),
        ("slab_steel_deck", "Steel deck", 1.12),
        ("slab_hollow_core", "Laje alveolar", 1.14),
        ("slab_technical_waterproofed", "Laje tecnica impermeabilizada", 1.18),
    ):
        add(family_type, human_label, "vesta", "slab", modifier=modifier, market_group="architecture")

    for family_type, human_label, modifier in (
        ("roof_fibercement_light", "Cobertura fibrocimento leve base Aurion", 1.0),
        ("roof_ceramic_gable", "Cobertura ceramica duas aguas base Aurion", 1.16),
        ("roof_metal_zip", "Cobertura metalica zipada base Aurion", 1.22),
        ("roof_sandwich_panel", "Cobertura painel sanduiche", 1.28),
        ("roof_polycarbonate_light", "Cobertura policarbonato leve", 1.2),
        ("roof_flat_waterproofed", "Cobertura plana impermeabilizada", 1.18),
        ("roof_green_extensive", "Cobertura verde extensiva", 1.34),
        ("roof_technical_access", "Cobertura tecnica acessivel", 1.26),
    ):
        add(family_type, human_label, "vesta", "roof", modifier=modifier, market_group="architecture")

    for family_type, human_label, modifier in (
        ("door_single_standard", "Porta de abrir standard base Aurion", 1.0),
        ("door_sliding_standard", "Porta de correr standard base Aurion", 1.12),
        ("door_pivot_standard", "Porta pivotante standard base Aurion", 1.18),
        ("door_fire_standard", "Porta corta-fogo standard base Aurion", 1.42),
        ("door_accessible_90cm", "Porta acessivel 90 cm", 1.14),
        ("door_solid_core_office", "Porta miolo solido corporativa", 1.26),
        ("door_aluminum_balcony", "Porta de aluminio para varanda", 1.22),
        ("door_glass_tempered", "Porta de vidro temperado", 1.24),
        ("door_laminate_interior", "Porta laminada interna", 1.1),
        ("door_service_metal", "Porta metalica de servico", 1.18),
        ("door_double_leaf_access", "Porta dupla de acesso", 1.45),
        ("door_acoustic_suite", "Porta acustica para suite", 1.38),
        ("door_fire_120", "Porta corta-fogo 120 min", 1.52),
        ("door_shaft_technical", "Porta tecnica para shaft", 1.2),
    ):
        add(family_type, human_label, "vesta", "door", modifier=modifier, market_group="architecture")

    for family_type, human_label, modifier in (
        ("window_sliding_standard", "Janela de correr standard base Aurion", 1.0),
        ("window_casement_standard", "Janela de abrir standard base Aurion", 1.08),
        ("window_fixed_standard", "Janela fixa standard base Aurion", 0.94),
        ("window_maxim_air_standard", "Janela maxim-ar standard base Aurion", 1.04),
        ("window_aluminum_acoustic", "Janela de aluminio com vedacao acustica", 1.22),
        ("window_floor_to_ceiling", "Esquadria piso teto", 1.34),
        ("window_bathroom_frosted", "Janela de banheiro com vidro fosco", 1.0),
        ("window_balcony_door", "Porta-janela de varanda", 1.28),
        ("window_technical_vent", "Janela tecnica de ventilacao", 0.98),
        ("window_shading_brise", "Esquadria com brise integrado", 1.31),
        ("window_fire_resistant", "Esquadria resistente ao fogo", 1.38),
        ("window_accessible_low_sill", "Esquadria peitoril reduzido", 1.12),
        ("window_curtain_wall_module", "Modulo de fachada cortina", 1.42),
        ("window_louvered_service", "Janela veneziana de servico", 1.06),
    ):
        add(family_type, human_label, "vesta", "window", modifier=modifier, market_group="architecture")

    for family_type, human_label, modifier in (
        ("stair_concrete_basic", "Escada de concreto base Aurion", 1.0),
        ("stair_steel_u", "Escada metalica em U base Aurion", 1.2),
        ("stair_compact_u", "Escada compacta em U base Aurion", 1.08),
        ("stair_l_straight", "Escada em L", 1.06),
        ("stair_fire_escape", "Escada de emergencia", 1.28),
        ("stair_accessible_platform", "Escada com plataforma acessivel", 1.35),
    ):
        add(family_type, human_label, "vesta", "stair", modifier=modifier, market_group="architecture")

    for family_type, human_label, modifier in (
        ("railing_metal_standard", "Guarda-corpo metalico standard", 1.0),
        ("railing_glass_standard", "Guarda-corpo em vidro", 1.22),
        ("railing_concrete_balcony", "Parapeito em concreto", 1.08),
        ("railing_access_ramp", "Corrimao para rampa acessivel", 1.12),
    ):
        add(family_type, human_label, "vesta", "railing", modifier=modifier, market_group="architecture")

    for family_type, human_label, modifier in (
        ("ceiling_gypsum_board", "Forro em gesso acartonado", 1.0),
        ("ceiling_mineral_modular", "Forro modular mineral", 1.08),
        ("ceiling_pvc_standard", "Forro em PVC", 0.94),
        ("ceiling_wood_slatted", "Forro ripado de madeira", 1.24),
    ):
        add(family_type, human_label, "vesta", "ceiling", modifier=modifier, market_group="architecture")

    for family_type, human_label, modifier in (
        ("accessibility_tactile_warning", "Piso tatil de alerta", 1.0),
        ("accessibility_handrail_pair", "Par de corrimaos acessiveis", 1.12),
        ("accessibility_guardian_bar", "Barra de apoio acessivel", 1.08),
        ("accessibility_contrast_signage", "Sinalizacao acessivel de contraste", 1.04),
    ):
        add(family_type, human_label, "vesta", "accessibility", modifier=modifier, market_group="architecture")

    for family_type, human_label, modifier in (
        ("beam_rc_rect", "Viga retangular concreto armado base Aurion", 1.0),
        ("beam_rc_rect_20x50", "Viga concreto 20x50", 1.06),
        ("beam_rc_rect_25x50", "Viga concreto 25x50", 1.12),
        ("beam_rc_rect_30x60", "Viga concreto 30x60", 1.21),
        ("beam_rc_inverted", "Viga invertida concreto", 1.16),
        ("beam_rc_transfer", "Viga de transicao", 1.32),
        ("beam_steel_i", "Viga I metalica base Aurion", 1.18),
        ("beam_steel_w", "Viga W metalica", 1.22),
        ("beam_steel_box", "Viga caixao metalica", 1.28),
        ("beam_steel_truss", "Viga trelicada metalica", 1.3),
        ("beam_steel_composite", "Viga mista aco-concreto", 1.34),
        ("beam_prestressed", "Viga protendida", 1.38),
    ):
        add(family_type, human_label, "structural", "beam", modifier=modifier, market_group="structural")

    for family_type, human_label, modifier in (
        ("column_rc_rect", "Pilar retangular concreto armado base Aurion", 1.0),
        ("column_rc_rect_20x40", "Pilar concreto 20x40", 1.04),
        ("column_rc_rect_25x50", "Pilar concreto 25x50", 1.12),
        ("column_rc_square_25", "Pilar quadrado 25x25", 1.0),
        ("column_rc_square_30", "Pilar quadrado 30x30", 1.08),
        ("column_rc_circular_40", "Pilar circular 40 cm", 1.18),
        ("column_steel_h", "Pilar H metalico base Aurion", 1.2),
        ("column_steel_box", "Pilar caixao metalico", 1.28),
        ("column_steel_tubular", "Pilar tubular metalico", 1.26),
        ("column_precast", "Pilar pre-moldado", 1.22),
    ):
        add(family_type, human_label, "structural", "column", modifier=modifier, market_group="structural")

    for family_type, human_label, modifier in (
        ("foundation_footing_rc", "Sapata isolada base Aurion", 1.0),
        ("foundation_strip_rc", "Sapata corrida base Aurion", 1.08),
        ("foundation_raft_rc", "Radier", 1.18),
        ("foundation_pilecap_2", "Bloco sobre estacas 2 apoios", 1.22),
        ("foundation_pilecap_4", "Bloco sobre estacas 4 apoios", 1.28),
        ("foundation_pile_drilled", "Estaca escavada", 1.34),
        ("foundation_pile_driven", "Estaca pre-moldada cravada", 1.38),
        ("foundation_grade_beam", "Viga baldrame", 1.12),
        ("foundation_retaining_base", "Base de muro de arrimo", 1.3),
        ("foundation_anchor_block", "Bloco de ancoragem", 1.16),
    ):
        add(family_type, human_label, "structural", "foundation", modifier=modifier, market_group="structural")

    for family_type, human_label, modifier in (
        ("formwork_beam_standard", "Forma para vigas", 1.0),
        ("formwork_column_standard", "Forma para pilares", 1.02),
        ("formwork_slab_standard", "Forma para lajes", 0.98),
        ("formwork_foundation_standard", "Forma para fundacoes", 1.04),
    ):
        add(family_type, human_label, "structural", "formwork", modifier=modifier, market_group="structural")

    for family_type, human_label, modifier in (
        ("rebar_longitudinal_ca50", "Armadura longitudinal CA50", 1.0),
        ("rebar_stirrup_ca60", "Estribo CA60", 0.94),
        ("rebar_welded_mesh", "Tela soldada", 0.98),
        ("rebar_foundation_bundle", "Grupo de armacao de fundacao", 1.08),
    ):
        add(family_type, human_label, "structural", "rebar", modifier=modifier, market_group="structural")

    for family_type, human_label, modifier in (
        ("excavation_manual_foundation", "Escavacao manual para fundacao", 1.0),
        ("excavation_mechanical_foundation", "Escavacao mecanizada para fundacao", 0.92),
        ("excavation_trench_drainage", "Vala para drenagem", 0.96),
        ("excavation_shoring_support", "Escoramento para escavacao", 1.16),
    ):
        add(family_type, human_label, "structural", "excavation", modifier=modifier, market_group="structural")

    for family_type, human_label, modifier in (
        ("electrical_outlet_standard", "Tomada 10A standard base Aurion", 1.0),
        ("electrical_outlet_floor", "Tomada de piso base Aurion", 1.18),
        ("electrical_outlet_20a", "Tomada 20A", 1.08),
        ("electrical_outlet_double", "Tomada dupla", 1.14),
        ("electrical_outlet_usb", "Tomada com USB", 1.22),
        ("electrical_outlet_weatherproof", "Tomada uso externo", 1.2),
        ("electrical_outlet_it", "Tomada estabilizada TI", 1.26),
        ("electrical_outlet_bench", "Tomada para bancada", 1.1),
        ("electrical_outlet_hospital", "Tomada hospitalar", 1.34),
        ("electrical_outlet_industrial", "Tomada industrial", 1.42),
    ):
        add(family_type, human_label, "electrical", "outlet", modifier=modifier, market_group="electrical")

    for family_type, human_label, modifier in (
        ("electrical_switch_single", "Interruptor simples", 1.0),
        ("electrical_switch_double", "Interruptor duplo", 1.08),
        ("electrical_switch_three_way", "Interruptor paralelo", 1.12),
        ("electrical_switch_four_way", "Interruptor intermediario", 1.16),
        ("electrical_switch_dimmer", "Interruptor dimmer", 1.2),
        ("electrical_switch_touch", "Interruptor touch", 1.28),
        ("electrical_switch_weatherproof", "Interruptor externo", 1.18),
        ("electrical_switch_hotel_card", "Modulo cartao hotel", 1.34),
    ):
        add(family_type, human_label, "electrical", "switch", modifier=modifier, market_group="electrical")

    for family_type, human_label, modifier in (
        ("electrical_panel_board_small", "Quadro de distribuicao pequeno base Aurion", 1.0),
        ("electrical_panel_main", "Quadro geral base Aurion", 1.18),
        ("electrical_panel_embedded", "Quadro embutido", 1.04),
        ("electrical_panel_surface", "Quadro sobrepor", 1.0),
        ("electrical_panel_tta", "Quadro TTA", 1.36),
        ("electrical_panel_subdistribution", "Quadro de subdistribuicao", 1.12),
    ):
        add(family_type, human_label, "electrical", "panel", modifier=modifier, market_group="electrical")

    for family_type, human_label, modifier in (
        ("electrical_conduit_pvc_25mm", "Eletroduto PVC 25 mm base Aurion", 1.0),
        ("electrical_conduit_pvc_32mm", "Eletroduto PVC 32 mm base Aurion", 1.08),
        ("electrical_conduit_pvc_40mm", "Eletroduto PVC 40 mm", 1.14),
        ("electrical_conduit_flexible_25mm", "Eletroduto flexivel 25 mm", 1.06),
        ("electrical_conduit_galvanized_25mm", "Eletroduto galvanizado 25 mm", 1.22),
        ("electrical_conduit_heavy_duty", "Eletroduto reforcado", 1.28),
    ):
        add(family_type, human_label, "electrical", "conduit", modifier=modifier, market_group="electrical")

    for family_type, human_label, modifier in (
        ("electrical_cable_2p5mm", "Cabo 2,5 mm2", 1.0),
        ("electrical_cable_4mm", "Cabo 4 mm2", 1.08),
        ("electrical_cable_6mm", "Cabo 6 mm2", 1.12),
        ("electrical_cable_10mm", "Cabo 10 mm2", 1.18),
        ("electrical_cable_16mm", "Cabo 16 mm2", 1.24),
        ("electrical_cable_flexible", "Cabo flexivel", 1.1),
        ("electrical_cable_fire_resistant", "Cabo resistente ao fogo", 1.32),
        ("electrical_cable_data_path", "Cabo de infraestrutura dados", 1.14),
    ):
        add(family_type, human_label, "electrical", "cable", modifier=modifier, market_group="electrical")

    for family_type, human_label, modifier in (
        ("electrical_light_led_panel", "Painel LED base Aurion", 1.0),
        ("electrical_light_linear", "Luminaria linear base Aurion", 1.04),
        ("electrical_light_downlight", "Downlight LED", 0.98),
        ("electrical_light_track", "Luminaria de trilho", 1.16),
        ("electrical_light_pendant", "Luminaria pendente", 1.18),
        ("electrical_light_wall_sconce", "Arandela", 1.08),
        ("electrical_light_external_projector", "Projetor externo", 1.24),
        ("electrical_light_industrial_highbay", "Luminaria industrial high-bay", 1.32),
    ):
        add(family_type, human_label, "electrical", "light", modifier=modifier, market_group="electrical")

    for family_type, human_label, modifier in (
        ("electrical_spda_captor", "Captor SPDA", 1.0),
        ("electrical_spda_downconductor", "Descida SPDA", 1.06),
        ("electrical_spda_bonding", "Equalizacao de potencial", 1.12),
        ("electrical_spda_accessory", "Acessorio SPDA", 1.08),
    ):
        add(family_type, human_label, "electrical", "spda", modifier=modifier, market_group="electrical")

    for family_type, human_label, modifier in (
        ("electrical_grounding_rod", "Haste de aterramento", 1.0),
        ("electrical_grounding_box", "Caixa de inspecao de aterramento", 1.08),
        ("electrical_grounding_bar", "Barra de equipotencializacao", 1.16),
        ("electrical_grounding_mesh", "Malha de aterramento", 1.22),
    ):
        add(family_type, human_label, "electrical", "grounding", modifier=modifier, market_group="electrical")

    for family_type, human_label, modifier in (
        ("hydraulic_pipe_pvc_25mm", "Tubo PVC agua fria 25 mm base Aurion", 1.0),
        ("hydraulic_pipe_ppr_32mm", "Tubo PPR agua fria 32 mm base Aurion", 1.08),
        ("hydraulic_pipe_pvc_32mm", "Tubo PVC agua fria 32 mm", 1.04),
        ("hydraulic_pipe_pvc_40mm", "Tubo PVC agua fria 40 mm", 1.1),
        ("hydraulic_pipe_ppr_25mm", "Tubo PPR agua fria 25 mm", 1.12),
        ("hydraulic_pipe_cpvc_22mm", "Tubo CPVC agua quente 22 mm", 1.18),
        ("hydraulic_pipe_cpvc_28mm", "Tubo CPVC agua quente 28 mm", 1.22),
        ("hydraulic_pipe_pead_external", "Tubulacao PEAD externa", 1.26),
    ):
        category = "hot_water_pipe" if "cpvc" in family_type else "pipe"
        add(family_type, human_label, "hydraulic", category, modifier=modifier, market_group="hydraulic")

    for family_type, human_label, modifier in (
        ("hydraulic_sewage_pvc_100mm", "Tubo esgoto PVC 100 mm", 1.0),
        ("hydraulic_sewage_pvc_75mm", "Tubo esgoto PVC 75 mm", 0.96),
        ("hydraulic_sewage_pvc_50mm", "Tubo esgoto PVC 50 mm", 0.92),
        ("hydraulic_sewage_hdpe_100mm", "Tubo esgoto HDPE 100 mm", 1.2),
        ("hydraulic_sewage_vent_stack", "Coluna de ventilacao sanitaria", 1.08),
        ("hydraulic_sewage_grease_line", "Ramal de gordura", 1.1),
    ):
        add(family_type, human_label, "hydraulic", "sewage_pipe", modifier=modifier, market_group="hydraulic")

    for family_type, human_label, modifier in (
        ("hydraulic_rainwater_pvc_100mm", "Tubo aguas pluviais PVC 100 mm", 1.0),
        ("hydraulic_rainwater_pvc_150mm", "Tubo aguas pluviais PVC 150 mm", 1.08),
        ("hydraulic_rainwater_downpipe", "Condutor vertical pluvial", 1.06),
        ("hydraulic_rainwater_collecting_line", "Coletor horizontal pluvial", 1.12),
    ):
        add(family_type, human_label, "hydraulic", "rainwater_pipe", modifier=modifier, market_group="hydraulic")

    for family_type, human_label, modifier in (
        ("hydraulic_fitting_elbow_90", "Joelho 90 graus base Aurion", 1.0),
        ("hydraulic_fitting_tee", "Te hidraulico base Aurion", 1.06),
        ("hydraulic_fitting_reducer", "Reducao hidraulica", 1.04),
        ("hydraulic_fitting_union", "Uniao hidraulica", 1.08),
        ("hydraulic_fitting_flange", "Flange hidraulica", 1.16),
        ("hydraulic_fitting_adapter_thread", "Adaptador roscavel", 1.02),
        ("hydraulic_fitting_siphon", "Sifao", 1.12),
        ("hydraulic_fitting_cleanout", "Ponto de limpeza", 1.14),
    ):
        add(family_type, human_label, "hydraulic", "fitting", modifier=modifier, market_group="hydraulic")

    for family_type, human_label, modifier in (
        ("hydraulic_fixture_basin", "Lavatario base Aurion", 1.0),
        ("hydraulic_fixture_sink", "Cuba base Aurion", 1.06),
        ("hydraulic_fixture_toilet", "Bacia sanitaria base Aurion", 1.12),
        ("hydraulic_fixture_shower", "Chuveiro", 1.08),
        ("hydraulic_fixture_urinal", "Mictorio", 1.14),
        ("hydraulic_fixture_tank", "Tanque de servico", 1.1),
        ("hydraulic_fixture_drinking_fountain", "Bebedouro", 1.18),
        ("hydraulic_fixture_floor_drain", "Ralo", 0.94),
    ):
        add(family_type, human_label, "hydraulic", "sanitary", modifier=modifier, market_group="hydraulic")

    for family_type, human_label, modifier in (
        ("hydraulic_valve_pressure_reducer", "Valvula redutora de pressao", 1.0),
        ("hydraulic_valve_check", "Valvula de retencao", 1.06),
        ("hydraulic_valve_gate", "Registro gaveta", 1.08),
        ("hydraulic_valve_ball", "Registro esfera", 1.02),
    ):
        add(family_type, human_label, "hydraulic", "valve", modifier=modifier, market_group="hydraulic")

    for family_type, human_label, modifier in (
        ("hydraulic_pump_booster", "Bomba pressurizadora base Aurion", 1.0),
        ("hydraulic_pump_recirculation", "Bomba de recirculacao base Aurion", 1.08),
        ("hydraulic_pump_fire", "Bomba de incendio", 1.42),
        ("hydraulic_pump_pool", "Bomba de piscina", 1.18),
    ):
        add(family_type, human_label, "hydraulic", "pump", modifier=modifier, market_group="hydraulic")

    for family_type, human_label, modifier in (
        ("hydraulic_reservoir_upper_polyethylene", "Reservatorio superior polietileno", 1.0),
        ("hydraulic_reservoir_lower_concrete", "Reservatorio inferior concreto", 1.18),
        ("hydraulic_reservoir_pressure_tank", "Tanque de pressao", 1.24),
        ("hydraulic_reservoir_fire", "Reservatorio tecnico de incendio", 1.36),
    ):
        add(family_type, human_label, "hydraulic", "reservoir", modifier=modifier, market_group="hydraulic")

    for family_type, human_label, modifier in (
        ("hydraulic_drainage_inspection_box", "Caixa de inspecao", 1.0),
        ("hydraulic_drainage_grease_box", "Caixa de gordura", 1.08),
        ("hydraulic_drainage_sand_box", "Caixa de areia", 1.12),
        ("hydraulic_drainage_linear_drain", "Canaleta linear", 1.14),
    ):
        add(family_type, human_label, "hydraulic", "drainage", modifier=modifier, market_group="hydraulic")

    for family_type, human_label, modifier in (
        ("furniture_workstation", "Estacao de trabalho base Aurion", 1.0),
        ("furniture_compact_sofa", "Sofa compacto base Aurion", 1.04),
        ("furniture_modular_shelf", "Estante modular base Aurion", 1.02),
        ("furniture_meeting_table", "Mesa de reuniao base Aurion", 1.08),
        ("furniture_bed_standard", "Cama standard", 1.06),
        ("furniture_desk_homeoffice", "Mesa home office", 0.98),
    ):
        add(family_type, human_label, "interior", "furniture", modifier=modifier, market_group="interior")

    for family_type, human_label, modifier in (
        ("cabinetry_kitchen_lower", "Armario inferior de cozinha", 1.0),
        ("cabinetry_kitchen_upper", "Armario superior de cozinha", 0.96),
        ("cabinetry_bathroom_base", "Gabinete de banheiro", 1.02),
        ("cabinetry_service_tower", "Torre de servico", 1.14),
        ("cabinetry_commercial_counter", "Balcao comercial", 1.18),
    ):
        add(family_type, human_label, "interior", "cabinetry", modifier=modifier, market_group="interior")

    for family_type, human_label, modifier in (
        ("bench_granite_wet_area", "Bancada de granito area molhada", 1.0),
        ("bench_quartz_kitchen", "Bancada de quartzo cozinha", 1.16),
    ):
        add(family_type, human_label, "interior", "bench", modifier=modifier, market_group="interior")

    for family_type, human_label, modifier in (
        ("wardrobe_modular_two_doors", "Guarda-roupa modular 2 portas", 1.0),
        ("wardrobe_modular_sliding", "Guarda-roupa modular portas de correr", 1.08),
        ("wardrobe_walkin_module", "Modulo walk-in closet", 1.18),
    ):
        add(family_type, human_label, "interior", "wardrobe", modifier=modifier, market_group="interior")

    for family_type, human_label, modifier in (
        ("tree_native_medium", "Arvore nativa medio porte base Aurion", 1.0),
        ("tree_tropical_tall", "Arvore tropical grande porte base Aurion", 1.18),
        ("tree_palmornamental", "Palmeira ornamental", 1.16),
        ("tree_shade_large", "Arvore de sombra grande porte", 1.22),
        ("shrub_ornamental_round", "Arbusto ornamental base Aurion", 0.94),
        ("shrub_flowering_border", "Arbusto florifero de borda", 1.02),
        ("grass_bermuda_roll", "Grama bermuda em tapete base Aurion", 0.88),
        ("vegetation_groundcover_native", "Forracao nativa", 0.9),
    ):
        add(family_type, human_label, "flora", "vegetation", modifier=modifier, market_group="landscape")

    for family_type, human_label, modifier in (
        ("irrigation_drip_line", "Linha de irrigacao por gotejamento", 1.0),
        ("irrigation_sprinkler_zone", "Zona de irrigacao por aspersao", 1.08),
        ("irrigation_controller_basic", "Controlador de irrigacao", 1.16),
        ("irrigation_valve_box", "Caixa de valvulas de irrigacao", 1.1),
    ):
        add(family_type, human_label, "flora", "irrigation", modifier=modifier, market_group="landscape")

    for family_type, human_label, modifier in (
        ("pool_skimmer_concrete", "Piscina em concreto com skimmer", 1.0),
        ("pool_overflow_concrete", "Piscina em concreto com transbordo", 1.12),
        ("pool_spa_compact", "Spa compacto", 1.24),
        ("pool_waterproofing_system", "Sistema de impermeabilizacao para piscina", 0.96),
    ):
        add(family_type, human_label, "naiade", "pool", modifier=modifier, market_group="water")

    return dict(sorted(families.items()))


def _build_family_aliases(expanded: Mapping[str, Mapping[str, Any]]) -> Dict[str, Dict[str, Any]]:
    alias_pairs = {
        "wall_generic": "wall_brick_14cm",
        "wall_internal_standard": "wall_ceramic_14cm_plastered",
        "door_generic": "door_single_standard",
        "door_fire": "door_fire_standard",
        "window_generic": "window_sliding_standard",
        "slab_generic": "slab_concrete_12cm",
        "roof_generic": "roof_fibercement_light",
        "stair_generic": "stair_concrete_basic",
        "beam_generic": "beam_rc_rect",
        "column_generic": "column_rc_rect",
        "foundation_generic": "foundation_footing_rc",
        "outlet_generic": "electrical_outlet_standard",
        "panel_generic": "electrical_panel_board_small",
        "conduit_generic": "electrical_conduit_pvc_25mm",
        "light_generic": "electrical_light_led_panel",
        "pipe_generic": "hydraulic_pipe_pvc_25mm",
        "fitting_generic": "hydraulic_fitting_elbow_90",
        "sanitary_generic": "hydraulic_fixture_toilet",
        "pump_generic": "hydraulic_pump_booster",
        "reservoir_generic": "hydraulic_reservoir_upper_polyethylene",
        "furniture_generic": "furniture_workstation",
        "cabinetry_generic": "cabinetry_kitchen_lower",
        "vegetation_generic": "tree_native_medium",
        "pool_generic": "pool_skimmer_concrete",
    }
    aliases: Dict[str, Dict[str, Any]] = {}
    for alias, canonical in alias_pairs.items():
        item = expanded.get(canonical)
        if not item:
            continue
        payload = dict(item)
        payload["family_type"] = alias
        payload["human_label"] = f"{item['human_label']} (alias)"
        payload["canonical_family_type"] = canonical
        aliases[alias] = payload
    return aliases


def _dimensions_from_item(item: Mapping[str, Any], category: str) -> Dict[str, float]:
    dims = item.get("dimensions_m") if isinstance(item.get("dimensions_m"), Mapping) else {}
    geom = item.get("geometry_ref") if isinstance(item.get("geometry_ref"), Mapping) else {}
    geom_dims = geom.get("dimensions_m") if isinstance(geom.get("dimensions_m"), Mapping) else {}
    merged = {**dims, **geom_dims}
    length = float(merged.get("length") or merged.get("width") or 0.0)
    width = float(merged.get("width") or length or 0.0)
    height = float(merged.get("height") or 0.0)
    depth = float(merged.get("depth") or 0.0)

    if category == "wall":
        return {"width": round(length, 3), "height": round(height, 3), "thickness": round(depth, 3)}
    if category in {"door", "window", "panel", "light", "sanitary", "furniture", "cabinetry", "bench", "wardrobe"}:
        return {"width": round(width, 3), "height": round(height, 3), "depth": round(depth, 3)}
    if category in {"slab", "roof", "external_flooring"}:
        return {"width": round(width or length, 3), "depth": round(depth, 3), "thickness": round(height, 3)}
    if category == "beam":
        return {"width": round(width, 3), "height": round(height, 3), "depth": round(length, 3)}
    if category in {"column", "foundation"}:
        return {"width": round(width, 3), "height": round(height, 3), "depth": round(depth, 3)}
    if category in {"pipe", "hot_water_pipe", "sewage_pipe", "rainwater_pipe", "conduit", "cable"}:
        diameter = depth or width or 0.025
        return {"diameter": round(diameter, 3), "depth": round(length or 3.0, 3)}
    if category in {"fitting", "outlet", "switch", "valve", "pump", "reservoir", "drainage"}:
        return {"width": round(width, 3), "height": round(height, 3), "depth": round(depth, 3)}
    if category == "vegetation":
        return {"width": round(width or 0.9, 3), "height": round(height or 2.4, 3), "depth": round(depth or 0.9, 3)}
    if category == "stair":
        return {"width": round(width, 3), "height": round(height, 3), "depth": round(depth, 3)}
    if category == "railing":
        return {"width": round(length or width, 3), "height": round(height or 1.1, 3), "depth": round(depth or 0.08, 3)}
    return {"width": round(width, 3), "height": round(height, 3), "depth": round(depth, 3)}


def _performance_fields(category: str, family_type: str, dimensions: Mapping[str, Any]) -> Dict[str, Any]:
    width = float(dimensions.get("width") or 0.0)
    height = float(dimensions.get("height") or 0.0)
    thickness = float(dimensions.get("thickness") or dimensions.get("depth") or 0.0)
    if category == "wall":
        return {"fire_rating": "60min", "acoustic_rating": f"Rw {36 + int(thickness * 10)} dB", "thermal_hint": f"vedacao {max(thickness, 0.09):.2f}m"}
    if category == "door":
        return {"fire_rating": "90min" if "fire" in family_type else "30min", "acoustic_rating": "Rw 32 dB", "thermal_hint": f"folha {width:.2f}x{height:.2f}m"}
    if category == "window":
        return {"acoustic_rating": "Rw 28 dB", "thermal_hint": f"esquadria {width:.2f}x{height:.2f}m"}
    if category in {"slab", "beam", "column", "foundation"}:
        return {"structural_class": "C25 / CA50", "fire_rating": "120min"}
    if category in {"outlet", "switch", "panel", "light", "conduit", "cable", "spda", "grounding"}:
        return {"voltage_current": "127/220V", "structural_class": "instalacao leve"}
    if category in {"pipe", "hot_water_pipe", "sewage_pipe", "rainwater_pipe", "fitting", "valve", "pump", "reservoir", "drainage", "sanitary"}:
        return {"pressure_class": "PN 12.5", "thermal_hint": "rede predial"}
    if category in {"furniture", "cabinetry", "bench", "wardrobe"}:
        return {"acoustic_rating": "uso interno", "thermal_hint": "ambiente interno"}
    if category in {"vegetation", "irrigation", "pool"}:
        return {"thermal_hint": "uso externo", "structural_class": "implantacao"}
    return {"thermal_hint": "safe-mode technical profile"}


def _ifc_properties(item: Mapping[str, Any], family: Mapping[str, Any], dimensions: Mapping[str, Any]) -> Dict[str, Any]:
    return {
        "Pset_AurionCatalog": {
            "FamilyType": family.get("family_type"),
            "SINAPICode": family.get("sinapi_code"),
            "CompositionCode": family.get("composition_code"),
            "LOD": item.get("lod"),
            "Rules": list(item.get("rules_applicable") or []),
        },
        "Pset_AurionDimensions": dict(dimensions),
    }


def _enrich_catalog(expanded: Mapping[str, Mapping[str, Any]]) -> Dict[str, Any]:
    payload = _load_json(CATALOG_PATH, default={})
    items = payload.get("items") if isinstance(payload.get("items"), list) else []
    enriched_items: List[Dict[str, Any]] = []
    material_profiles: Dict[str, Dict[str, Any]] = {}
    ifc_bindings: Dict[str, Dict[str, Any]] = {}
    sinapi_bindings: Dict[str, Dict[str, Any]] = {}
    family_templates: Dict[str, Dict[str, Any]] = {}
    specs_written: Dict[str, str] = {}

    for item in items:
        if not isinstance(item, Mapping):
            continue
        enriched = dict(item)
        family_type = _safe_text(item.get("family_id") or item.get("family_type")).lower()
        category = _safe_text(item.get("category")).lower()
        family = dict(expanded.get(family_type) or {})
        if not family and category == "slab":
            family = dict(expanded.get("slab_concrete_12cm") or {})
        if not family and category == "wall":
            family = dict(expanded.get("wall_brick_14cm") or {})
        if not family and category == "door":
            family = dict(expanded.get("door_single_standard") or {})
        if not family and category == "window":
            family = dict(expanded.get("window_sliding_standard") or {})
        if not family:
            enriched_items.append(enriched)
            continue

        dimensions = _dimensions_from_item(item, family.get("category") or category)
        technical_spec_path = f"catalog/technical_specs/{family['discipline']}/{family['family_type']}.json"
        manufacturer = _safe_text(item.get("manufacturer")) or "Aurion Base Brasil"
        performance_fields = _performance_fields(family["category"], family["family_type"], dimensions)
        rules_applicable = sorted(set([*(item.get("rules_applicable") or []), *RULES_BY_CATEGORY.get(family["category"], [])]))
        abnt_norms = sorted(set([*(item.get("abnt_norms_applicable") or []), *NORMS_BY_CATEGORY.get(family["category"], [])]))
        ifc_class = _safe_text(item.get("ifc_class")) or IFC_CLASS_BY_CATEGORY.get(family["category"], "IfcBuildingElementProxy")

        cost_composition = dict(item.get("cost_composition") or {})
        cost_composition.update(
            {
                "code": family["sinapi_code"],
                "composition_code": family["composition_code"],
                "unit": family["unit"],
                "quantity_method": family["quantity_method"],
                "source": "market_grade_catalog_enrichment",
                "confidence": "grouped",
                "fallback_reason": "expanded_family_binding",
                "composition": list(family.get("coefficients") or []),
            }
        )

        material_profile = dict(item.get("material_profile") or {})
        material_profile.setdefault("material_id", f"{family['family_type']}_material")
        material_profile.setdefault("label", family["human_label"])
        material_profile.setdefault("category", family["category"])
        material_profile.setdefault("finish", "technical")

        enriched.update(
            {
                "family_id": family["family_type"],
                "family_type": family["family_type"],
                "sinapi_code": family["sinapi_code"],
                "manufacturer": manufacturer,
                "technical_name": family["human_label"],
                "technical_spec_path": technical_spec_path,
                "dimensions": dimensions,
                "material_profile": material_profile,
                "performance_fields": performance_fields,
                "ifc_class": ifc_class,
                "ifc_properties": _ifc_properties({**item, "lod": item.get("lod")}, {**family, "rules_applicable": rules_applicable}, dimensions),
                "cost_composition": cost_composition,
                "rules_applicable": rules_applicable,
                "abnt_norms_applicable": abnt_norms,
                "tags": sorted(set([*(item.get("tags") or []), "market-grade", family["discipline"], family["category"], family["family_type"]])),
                "preview_asset": item.get("preview_asset") or ((item.get("geometry_ref") or {}).get("asset_representations") or {}).get("hero_glb"),
            }
        )
        generation_metadata = dict(item.get("generation_metadata") or {})
        generation_metadata["market_grade_enriched_at"] = _ts()
        generation_metadata["catalog_trace"] = {
            "family_type": family["family_type"],
            "sinapi_code": family["sinapi_code"],
            "composition_code": family["composition_code"],
        }
        enriched["generation_metadata"] = generation_metadata
        enriched_items.append(enriched)

        specs_written[family["family_type"]] = technical_spec_path
        material_profiles[family["family_type"]] = material_profile
        ifc_bindings[family["family_type"]] = {"ifc_class": ifc_class, "ifc_properties": enriched["ifc_properties"]}
        sinapi_bindings[family["family_type"]] = {
            "sinapi_code": family["sinapi_code"],
            "composition_code": family["composition_code"],
            "unit": family["unit"],
            "quantity_method": family["quantity_method"],
        }
        family_templates[family["family_type"]] = {
            "family_type": family["family_type"],
            "discipline": family["discipline"],
            "category": family["category"],
            "technical_name": family["human_label"],
            "dimensions": dimensions,
            "rules_applicable": rules_applicable,
            "abnt_norms_applicable": abnt_norms,
        }

    payload["catalog_id"] = "codex_catalog_market_grade_sprint47_v1"
    payload["generated_at"] = _ts()
    payload["notes"] = [
        "Market-grade refinement generated by tools/codex_refine_market_modules.py.",
        "Catalog items preserve existing IDs and endpoints while adding technical fields, IFC bindings and expanded SINAPI lineage.",
        "SINAPI coverage uses grouped safe-mode pricing where local official granularity is not yet available.",
    ]
    payload["items"] = enriched_items
    _write_json(CATALOG_PATH, payload)

    for family_type, family in expanded.items():
        spec_path = TECHNICAL_SPECS_DIR / family["discipline"] / f"{family_type}.json"
        dimensions = next((dict(item.get("dimensions") or {}) for item in enriched_items if item.get("family_type") == family_type), {})
        spec_payload = {
            "family_type": family_type,
            "human_label": family["human_label"],
            "discipline": family["discipline"],
            "category": family["category"],
            "sinapi_code": family["sinapi_code"],
            "composition_code": family["composition_code"],
            "unit": family["unit"],
            "quantity_method": family["quantity_method"],
            "dimensions": dimensions,
            "abnt_norms_applicable": family.get("abnt_norms_applicable", []),
            "rules_applicable": RULES_BY_CATEGORY.get(family["category"], []),
        }
        _write_json(spec_path, spec_payload)

    _write_json(FAMILY_TEMPLATES_DIR / "market_grade_family_templates.json", {"generated_at": _ts(), "items": list(family_templates.values())})
    _write_json(MATERIAL_PROFILES_DIR / "market_grade_material_profiles.json", {"generated_at": _ts(), "items": list(material_profiles.values())})
    _write_json(IFC_BINDINGS_DIR / "market_grade_ifc_bindings.json", {"generated_at": _ts(), "items": [{"family_type": key, **value} for key, value in sorted(ifc_bindings.items())]})
    _write_json(SINAPI_BINDINGS_DIR / "market_grade_sinapi_bindings.json", {"generated_at": _ts(), "items": [{"family_type": key, **value} for key, value in sorted(sinapi_bindings.items())]})

    total = len(enriched_items)
    technical_coverage = {
        "generated_at": _ts(),
        "catalog_count": total,
        "technical_name_count": sum(1 for item in enriched_items if item.get("technical_name")),
        "manufacturer_count": sum(1 for item in enriched_items if item.get("manufacturer")),
        "dimensions_count": sum(1 for item in enriched_items if item.get("dimensions")),
        "performance_fields_count": sum(1 for item in enriched_items if item.get("performance_fields")),
        "ifc_binding_count": sum(1 for item in enriched_items if item.get("ifc_class") and item.get("ifc_properties")),
        "sinapi_binding_count": sum(1 for item in enriched_items if item.get("sinapi_code")),
        "rules_count": sum(1 for item in enriched_items if item.get("rules_applicable")),
        "norms_count": sum(1 for item in enriched_items if item.get("abnt_norms_applicable")),
        "spec_count": len(expanded),
        "discipline_counts": dict(sorted(Counter(str(item.get("discipline") or "unknown") for item in enriched_items).items())),
        "category_counts": dict(sorted(Counter(str(item.get("category") or "unknown") for item in enriched_items).items())),
    }
    _write_json(CATALOG_TECHNICAL_COVERAGE_PATH, technical_coverage)
    return technical_coverage


def _update_pricebook() -> Dict[str, Any]:
    payload = _load_json(PRICEBOOK_PATH, default={"schema": "saturno.pricebook.v1", "created_at": _ts(), "currency": "BRL", "items": []})
    items = payload.get("items") if isinstance(payload.get("items"), list) else []
    by_code = {str(item.get("code")): dict(item) for item in items if isinstance(item, Mapping) and item.get("code")}
    for code, entry in PRICE_GROUPS.items():
        by_code[code] = {
            "code": code,
            "name": entry["name"],
            "category": entry["category"],
            "unit": entry["unit"],
            "unit_cost": entry["unit_cost"],
            "description": f"Grouped market-grade pricing for {entry['name'].lower()}",
        }
    payload["items"] = [by_code[key] for key in sorted(by_code)]
    payload["updated_at"] = _ts()
    _write_json(PRICEBOOK_PATH, payload)
    return payload


def _build_module_expectations() -> Dict[str, List[Dict[str, Any]]]:
    return {
        "vesta": [
            {"function": "walls multilayer", "endpoints": ["/vesta/walls"], "payloads": ["wall geometry, levels, material layers"], "outputs": ["walls, quantities"], "refs": ["Revit", "Edificius"], "priority": "high", "status_hint": "partial", "relations": {"catalog": True, "ifc": True, "sinapi": True, "rules": True, "viewer": True, "documentation": True}},
            {"function": "hosted doors/windows", "endpoints": ["/vesta/doors", "/vesta/windows"], "payloads": ["opening host, offsets"], "outputs": ["hosted openings"], "refs": ["Revit", "Edificius"], "priority": "high", "status_hint": "implemented", "relations": {"catalog": True, "ifc": True, "sinapi": True, "rules": True, "viewer": True, "documentation": True}},
            {"function": "roofs", "endpoints": ["/vesta/roofs"], "payloads": ["roof sketches"], "outputs": ["roof geometry"], "refs": ["Revit", "Edificius"], "priority": "high", "status_hint": "implemented", "relations": {"catalog": True, "ifc": True, "sinapi": True, "rules": True, "viewer": True, "documentation": True}},
            {"function": "stairs", "endpoints": ["/vesta/stairs"], "payloads": ["stair presets"], "outputs": ["stairs"], "refs": ["Revit", "Edificius"], "priority": "medium", "status_hint": "implemented", "relations": {"catalog": True, "ifc": True, "sinapi": True, "rules": True, "viewer": True, "documentation": True}},
            {"function": "levels and grids", "endpoints": ["/vesta/scene/summary"], "payloads": ["scene state"], "outputs": ["level summary"], "refs": ["Revit"], "priority": "medium", "status_hint": "partial", "relations": {"catalog": False, "ifc": True, "sinapi": False, "rules": True, "viewer": True, "documentation": True}},
            {"function": "rooms", "endpoints": ["/vesta/scene/summary", "/vesta/scene/quantities"], "payloads": ["scene"], "outputs": ["room data, quantities"], "refs": ["Revit", "Edificius"], "priority": "high", "status_hint": "partial", "relations": {"catalog": False, "ifc": True, "sinapi": True, "rules": True, "viewer": True, "documentation": True}},
            {"function": "massing to building", "endpoints": ["/vesta/massing"], "payloads": ["massing seed"], "outputs": ["building geometry"], "refs": ["Edificius", "Revit"], "priority": "high", "status_hint": "implemented", "relations": {"catalog": True, "ifc": True, "sinapi": True, "rules": True, "viewer": True, "documentation": True}},
            {"function": "documentation generate", "endpoints": ["/vesta/documentation"], "payloads": ["scene, sheet options"], "outputs": ["pdf, json"], "refs": ["Revit", "Edificius"], "priority": "high", "status_hint": "implemented", "relations": {"catalog": False, "ifc": True, "sinapi": False, "rules": True, "viewer": False, "documentation": True}},
            {"function": "library placements", "endpoints": ["/vesta/library/catalog", "/vesta/library/placements"], "payloads": ["catalog item, host context"], "outputs": ["placements"], "refs": ["Revit", "Promob"], "priority": "high", "status_hint": "implemented", "relations": {"catalog": True, "ifc": True, "sinapi": True, "rules": True, "viewer": True, "documentation": True}},
        ],
        "structural": [
            {"function": "beams columns foundations", "endpoints": ["/projects/{project_id}/revisions/{revision_id}/structural/analysis"], "payloads": ["loads, grid, presets"], "outputs": ["members, analysis"], "refs": ["Eberick", "Edificius"], "priority": "high", "status_hint": "implemented", "relations": {"catalog": True, "ifc": True, "sinapi": True, "rules": True, "viewer": True, "documentation": True}},
            {"function": "pre-dimensioning", "endpoints": ["/projects/{project_id}/revisions/{revision_id}/structural/analysis"], "payloads": ["spans, loads"], "outputs": ["section hints"], "refs": ["Eberick"], "priority": "high", "status_hint": "partial", "relations": {"catalog": True, "ifc": False, "sinapi": True, "rules": True, "viewer": True, "documentation": False}},
            {"function": "load path explainability", "endpoints": ["/projects/{project_id}/revisions/{revision_id}/analysis/structural"], "payloads": ["revision"], "outputs": ["warnings, summaries"], "refs": ["Eberick"], "priority": "medium", "status_hint": "partial", "relations": {"catalog": False, "ifc": False, "sinapi": False, "rules": True, "viewer": True, "documentation": False}},
            {"function": "NBR 6118 validation", "endpoints": ["/projects/{project_id}/revisions/{revision_id}/analysis/structural"], "payloads": ["analysis state"], "outputs": ["issue list"], "refs": ["Eberick"], "priority": "high", "status_hint": "partial", "relations": {"catalog": False, "ifc": False, "sinapi": False, "rules": True, "viewer": True, "documentation": True}},
        ],
        "hydraulic": [
            {"function": "water network", "endpoints": ["/projects/{project_id}/revisions/{revision_id}/hydraulic/network"], "payloads": ["fixtures, floors"], "outputs": ["segments, summary"], "refs": ["Hydros", "Edificius"], "priority": "high", "status_hint": "implemented", "relations": {"catalog": True, "ifc": True, "sinapi": True, "rules": True, "viewer": True, "documentation": True}},
            {"function": "sewage and rain separation", "endpoints": ["/projects/{project_id}/revisions/{revision_id}/hydraulic/network"], "payloads": ["network seeds"], "outputs": ["network classes"], "refs": ["Hydros"], "priority": "high", "status_hint": "partial", "relations": {"catalog": True, "ifc": False, "sinapi": True, "rules": True, "viewer": True, "documentation": True}},
            {"function": "pressure and slope hints", "endpoints": ["/projects/{project_id}/revisions/{revision_id}/analysis/hydraulic"], "payloads": ["hydraulic revision"], "outputs": ["warnings"], "refs": ["Hydros"], "priority": "high", "status_hint": "partial", "relations": {"catalog": False, "ifc": False, "sinapi": False, "rules": True, "viewer": True, "documentation": False}},
            {"function": "fixture presets brasileiros", "endpoints": ["/lares/furniture", "/catalog/items"], "payloads": ["catalog filters"], "outputs": ["fixture presets"], "refs": ["Hydros", "Promob"], "priority": "medium", "status_hint": "partial", "relations": {"catalog": True, "ifc": True, "sinapi": True, "rules": True, "viewer": True, "documentation": False}},
        ],
        "electrical": [
            {"function": "points circuits conduits", "endpoints": ["/projects/{project_id}/revisions/{revision_id}/electrical/points", "/projects/{project_id}/revisions/{revision_id}/electrical/circuits", "/projects/{project_id}/revisions/{revision_id}/electrical/condutos"], "payloads": ["room intent, panel template"], "outputs": ["points, circuits, conduits"], "refs": ["Lumine", "Edificius"], "priority": "high", "status_hint": "implemented", "relations": {"catalog": True, "ifc": True, "sinapi": True, "rules": True, "viewer": True, "documentation": True}},
            {"function": "circuit auto-design", "endpoints": ["/projects/{project_id}/revisions/{revision_id}/electrical/circuits"], "payloads": ["panel template"], "outputs": ["starter circuits"], "refs": ["Lumine"], "priority": "high", "status_hint": "partial", "relations": {"catalog": True, "ifc": False, "sinapi": True, "rules": True, "viewer": True, "documentation": False}},
            {"function": "cable sizing and breaker suggestions", "endpoints": ["/projects/{project_id}/revisions/{revision_id}/electrical/dimensioning"], "payloads": ["circuits, loads"], "outputs": ["cable sizes, breaker hints"], "refs": ["Lumine"], "priority": "high", "status_hint": "partial", "relations": {"catalog": False, "ifc": False, "sinapi": True, "rules": True, "viewer": True, "documentation": False}},
            {"function": "NBR 5410 issue messages", "endpoints": ["/projects/{project_id}/revisions/{revision_id}/analysis/electrical"], "payloads": ["electrical revision"], "outputs": ["issues"], "refs": ["Lumine"], "priority": "high", "status_hint": "partial", "relations": {"catalog": False, "ifc": False, "sinapi": False, "rules": True, "viewer": True, "documentation": True}},
        ],
        "interior": [
            {"function": "furniture placement", "endpoints": ["/lares/furniture", "/catalog/items"], "payloads": ["catalog item, room"], "outputs": ["placements"], "refs": ["Promob", "Revit"], "priority": "high", "status_hint": "implemented", "relations": {"catalog": True, "ifc": True, "sinapi": True, "rules": True, "viewer": True, "documentation": True}},
            {"function": "room presets", "endpoints": ["/lares/ergonomics"], "payloads": ["room program"], "outputs": ["layout summary"], "refs": ["Promob"], "priority": "high", "status_hint": "partial", "relations": {"catalog": True, "ifc": False, "sinapi": True, "rules": True, "viewer": True, "documentation": False}},
            {"function": "kitchen bathroom bedroom office templates", "endpoints": ["/lares/ergonomics"], "payloads": ["preset type"], "outputs": ["template arrangement"], "refs": ["Promob"], "priority": "high", "status_hint": "partial", "relations": {"catalog": True, "ifc": False, "sinapi": True, "rules": True, "viewer": True, "documentation": False}},
        ],
        "topos": [
            {"function": "osm context terrain import", "endpoints": ["/topos/terrain"], "payloads": ["lat, lon, bbox"], "outputs": ["terrain mesh"], "refs": ["Edificius"], "priority": "high", "status_hint": "implemented", "relations": {"catalog": False, "ifc": False, "sinapi": False, "rules": True, "viewer": True, "documentation": True}},
            {"function": "environment detect", "endpoints": ["/topos/environment/detect"], "payloads": ["terrain session"], "outputs": ["flora, water hints"], "refs": ["Edificius"], "priority": "high", "status_hint": "implemented", "relations": {"catalog": False, "ifc": False, "sinapi": False, "rules": True, "viewer": True, "documentation": False}},
            {"function": "geo anchoring and geoSession persistence", "endpoints": ["/topos/geosession"], "payloads": ["geo anchor"], "outputs": ["project anchor"], "refs": ["Edificius"], "priority": "high", "status_hint": "partial", "relations": {"catalog": False, "ifc": True, "sinapi": False, "rules": True, "viewer": True, "documentation": True}},
            {"function": "cut fill hooks", "endpoints": ["/topos/excavation"], "payloads": ["terrain, excavation"], "outputs": ["cut fill summary"], "refs": ["Civil workflow"], "priority": "medium", "status_hint": "partial", "relations": {"catalog": False, "ifc": False, "sinapi": True, "rules": True, "viewer": True, "documentation": True}},
        ],
        "flora": [
            {"function": "plant database and groups", "endpoints": ["/flora/plants"], "payloads": ["plant filters"], "outputs": ["plant sets"], "refs": ["Landscape workflow"], "priority": "high", "status_hint": "implemented", "relations": {"catalog": True, "ifc": False, "sinapi": True, "rules": True, "viewer": True, "documentation": True}},
            {"function": "irrigation grouping", "endpoints": ["/flora/irrigation"], "payloads": ["zones"], "outputs": ["irrigation summary"], "refs": ["Landscape workflow"], "priority": "medium", "status_hint": "implemented", "relations": {"catalog": True, "ifc": False, "sinapi": True, "rules": True, "viewer": True, "documentation": True}},
            {"function": "terrain integration", "endpoints": ["/flora/terrain"], "payloads": ["terrain mesh"], "outputs": ["landscape terrain"], "refs": ["Edificius"], "priority": "medium", "status_hint": "implemented", "relations": {"catalog": False, "ifc": False, "sinapi": True, "rules": True, "viewer": True, "documentation": False}},
        ],
        "naiade": [
            {"function": "pools spas lakes", "endpoints": ["/naiade/water-features"], "payloads": ["pool preset"], "outputs": ["water features"], "refs": ["Edificius"], "priority": "high", "status_hint": "implemented", "relations": {"catalog": True, "ifc": True, "sinapi": True, "rules": True, "viewer": True, "documentation": True}},
            {"function": "hydraulic and topos integration", "endpoints": ["/naiade/water-features"], "payloads": ["terrain, hydraulic hints"], "outputs": ["integrated summary"], "refs": ["Edificius"], "priority": "high", "status_hint": "partial", "relations": {"catalog": True, "ifc": False, "sinapi": True, "rules": True, "viewer": True, "documentation": False}},
            {"function": "waterproofing cost hooks", "endpoints": ["/saturno/cost/estimate/from-project"], "payloads": ["family mapping"], "outputs": ["cost hooks"], "refs": ["5D workflow"], "priority": "medium", "status_hint": "partial", "relations": {"catalog": True, "ifc": False, "sinapi": True, "rules": True, "viewer": False, "documentation": True}},
        ],
        "saturno": [
            {"function": "cost estimate from project", "endpoints": ["/saturno/cost/estimate/from-project"], "payloads": ["project_id, revision_id"], "outputs": ["discipline totals, elements"], "refs": ["SINAPI", "5D"], "priority": "high", "status_hint": "implemented", "relations": {"catalog": True, "ifc": True, "sinapi": True, "rules": True, "viewer": False, "documentation": True}},
            {"function": "by-family sinapi mapping", "endpoints": ["/saturno/sinapi/by-family", "/saturno/sinapi/families", "/saturno/sinapi/family/{family_type}"], "payloads": ["family_id, discipline, category"], "outputs": ["binding detail"], "refs": ["SINAPI"], "priority": "high", "status_hint": "implemented", "relations": {"catalog": True, "ifc": False, "sinapi": True, "rules": True, "viewer": False, "documentation": True}},
            {"function": "coverage and missing mapping hints", "endpoints": ["/saturno/sinapi/coverage/report"], "payloads": ["filters"], "outputs": ["coverage report"], "refs": ["SINAPI"], "priority": "high", "status_hint": "implemented", "relations": {"catalog": True, "ifc": False, "sinapi": True, "rules": True, "viewer": False, "documentation": True}},
            {"function": "scene and vesta estimation", "endpoints": ["/saturno/budget/from_scene", "/saturno/budget/from_vesta"], "payloads": ["scene"], "outputs": ["budget snapshot"], "refs": ["5D"], "priority": "high", "status_hint": "implemented", "relations": {"catalog": True, "ifc": True, "sinapi": True, "rules": True, "viewer": False, "documentation": True}},
        ],
        "catalog": [
            {"function": "family search and filters", "endpoints": ["/catalog/items", "/catalog/marketplace"], "payloads": ["discipline, category, lod, sinapi"], "outputs": ["catalog lists"], "refs": ["Revit", "Promob"], "priority": "high", "status_hint": "implemented", "relations": {"catalog": True, "ifc": True, "sinapi": True, "rules": True, "viewer": True, "documentation": True}},
            {"function": "technical sheet rendering", "endpoints": ["/catalog/items/{item_id}"], "payloads": ["item_id"], "outputs": ["technical sheet"], "refs": ["Revit", "Marketplace"], "priority": "high", "status_hint": "implemented", "relations": {"catalog": True, "ifc": True, "sinapi": True, "rules": True, "viewer": True, "documentation": True}},
            {"function": "marketplace presentation", "endpoints": ["/catalog/marketplace"], "payloads": ["filters"], "outputs": ["marketplace-ready items"], "refs": ["Marketplace"], "priority": "medium", "status_hint": "implemented", "relations": {"catalog": True, "ifc": False, "sinapi": True, "rules": False, "viewer": True, "documentation": False}},
        ],
    }


def _market_matrix(report: Mapping[str, Any]) -> Dict[str, Any]:
    expectations = _build_module_expectations()
    modules_payload: Dict[str, List[Dict[str, Any]]] = {}
    summary: Dict[str, Dict[str, int]] = {}

    for module_name in CANONICAL_MODULE_ORDER:
        canonical = report["canonical_modules"].get(module_name, {})
        endpoints = canonical.get("endpoints", [])
        functions = canonical.get("functions", [])
        module_entries: List[Dict[str, Any]] = []
        counts = Counter()
        for item in expectations.get(module_name, []):
            status = item["status_hint"]
            endpoint_hits = [endpoint for endpoint in endpoints if any(token in endpoint for token in item["endpoints"])]
            function_hits = [function for function in functions if any(token.strip("/{}") in function for token in item["endpoints"])]
            if endpoint_hits:
                status = "implemented" if item["status_hint"] != "legacy" else "legacy"
            elif status == "implemented":
                status = "partial"
            elif not endpoints:
                status = "missing"
            entry = {
                "function": item["function"],
                "status": status,
                "endpoints": sorted(set(endpoint_hits or item["endpoints"])),
                "payloads": item["payloads"],
                "outputs": item["outputs"],
                "sinapi_applicability": bool(canonical.get("sinapi_applicability", False)),
                "catalog_types": list(canonical.get("catalog_types", [])),
                "market_reference": item["refs"],
                "refinement_priority": item["priority"],
                "relations": item["relations"],
                "code_functions": function_hits,
            }
            module_entries.append(entry)
            counts[status] += 1

        if not module_entries:
            base_status = "legacy" if canonical.get("status") == "legacy" else ("implemented" if endpoints else "missing")
            module_entries = [
                {
                    "function": "engine surface and integration",
                    "status": base_status,
                    "endpoints": list(endpoints),
                    "payloads": list(canonical.get("inputs", [])),
                    "outputs": list(canonical.get("outputs", [])),
                    "sinapi_applicability": bool(canonical.get("sinapi_applicability", False)),
                    "catalog_types": list(canonical.get("catalog_types", [])),
                    "market_reference": MARKET_REFERENCE_BY_MODULE.get(module_name, []),
                    "refinement_priority": "medium",
                    "relations": {"catalog": bool(canonical.get("catalog_types")), "ifc": module_name in {"ifc", "vesta", "catalog"}, "sinapi": bool(canonical.get("sinapi_applicability", False)), "rules": True, "viewer": module_name not in {"core", "orchestrator"}, "documentation": module_name in {"vesta", "saturno", "catalog"}},
                    "code_functions": list(functions[:6]),
                }
            ]
            counts[base_status] += 1

        modules_payload[module_name] = module_entries
        summary[module_name] = dict(counts)

    return {
        "generated_at": _ts(),
        "modules": modules_payload,
        "summary": summary,
    }


def _write_market_matrix(matrix: Mapping[str, Any], report: Mapping[str, Any]) -> None:
    _write_json(MARKET_MATRIX_JSON_PATH, matrix)
    lines = [
        "# Module Function Matrix - Market Grade",
        "",
        f"Generated at: `{matrix['generated_at']}`",
        "",
        f"Canonical modules mapped: `{len(matrix['modules'])}`",
        f"Endpoint coverage baseline used for generation: `{report['endpoint_metrics']['coverage_ratio']}`",
        "",
    ]
    for module_name in CANONICAL_MODULE_ORDER:
        canonical = report["canonical_modules"].get(module_name, {})
        entries = matrix["modules"].get(module_name, [])
        lines.append(f"## {module_name}")
        lines.append("")
        lines.append(f"- status: `{canonical.get('status', 'unknown')}`")
        lines.append(f"- code paths: `{', '.join(canonical.get('code_paths', []))}`")
        lines.append(f"- code endpoints: `{len(canonical.get('endpoints', []))}`")
        lines.append(f"- dependencies: `{', '.join(canonical.get('dependencies', []))}`")
        lines.append("")
        lines.append("| function | status | endpoints | market reference | priority |")
        lines.append("|---|---|---|---|---|")
        for entry in entries:
            lines.append(f"| {entry['function']} | {entry['status']} | {'<br>'.join(entry['endpoints']) or 'n/a'} | {', '.join(entry['market_reference']) or 'n/a'} | {entry['refinement_priority']} |")
        lines.append("")
    _write_text(MARKET_MATRIX_MD_PATH, "\n".join(lines))


def _write_docs(matrix: Mapping[str, Any], report_before: Mapping[str, Any], report_after: Mapping[str, Any], technical_coverage: Mapping[str, Any], expanded_count: int) -> None:
    lines = [
        "# AURION BIM - MARKET FUNCTIONALITY MATRIX",
        "",
        f"Generated at: `{_ts()}`",
        "",
        f"- endpoint coverage before: `{report_before['endpoint_metrics']['coverage_ratio']}`",
        f"- endpoint coverage after: `{report_after['endpoint_metrics']['coverage_ratio']}`",
        f"- expanded SINAPI families: `{expanded_count}`",
        f"- catalog technical enrichment ratio: `{round(float(technical_coverage['technical_name_count']) / max(1, int(technical_coverage['catalog_count'])), 4)}`",
        "",
        "| module | implemented | partial | missing | legacy | code endpoints |",
        "|---|---|---|---|---|---|",
    ]
    for module_name in CANONICAL_MODULE_ORDER:
        counts = Counter(entry["status"] for entry in matrix["modules"].get(module_name, []))
        canonical = report_after["canonical_modules"].get(module_name, {})
        lines.append(f"| {module_name} | {counts.get('implemented', 0)} | {counts.get('partial', 0)} | {counts.get('missing', 0)} | {counts.get('legacy', 0)} | {len(canonical.get('endpoints', []))} |")
    lines.extend(["", "## Endpoint Registry", ""])
    for module_name in CANONICAL_MODULE_ORDER:
        canonical = report_after["canonical_modules"].get(module_name, {})
        lines.append(f"### {module_name}")
        lines.append("")
        for endpoint in canonical.get("endpoints", []):
            lines.append(f"- `{endpoint}`")
        lines.append("")
    _write_text(DOCS_DIR / "SAAS_FUNCTIONALITY_MATRIX.md", "\n".join(lines))

    audit_lines = ["# Discipline Functionality Audit", "", f"Generated at: `{_ts()}`", "", "## Product modules", ""]
    for module_name in ("vesta", "structural", "hydraulic", "electrical", "interior", "topos", "flora", "naiade", "saturno", "catalog"):
        audit_lines.append(f"### {module_name}")
        audit_lines.append("")
        for entry in matrix["modules"].get(module_name, []):
            audit_lines.append(f"- `{entry['status']}`: {entry['function']} -> {', '.join(entry['endpoints']) or 'n/a'}")
        audit_lines.append("")
    _write_text(DOCS_DIR / "DISCIPLINE_FUNCTIONALITY_AUDIT.md", "\n".join(audit_lines))

    master_lines = [
        "# Aurion Master Dev Document",
        "",
        f"Generated at: `{_ts()}`",
        "",
        "## Canonical state",
        "",
        f"- canonical modules: `{len(report_after['canonical_modules'])}`",
        f"- endpoint coverage ratio: `{report_after['endpoint_metrics']['coverage_ratio']}`",
        f"- catalog items: `{report_after['catalog_metrics']['count']}`",
        f"- expanded SINAPI families: `{report_after['sinapi_metrics']['effective_family_count']}`",
        "",
    ]
    for module_name in CANONICAL_MODULE_ORDER:
        canonical = report_after["canonical_modules"].get(module_name, {})
        master_lines.append(f"### {module_name}")
        master_lines.append("")
        master_lines.append(f"- status: `{canonical.get('status', 'unknown')}`")
        master_lines.append(f"- endpoints: `{len(canonical.get('endpoints', []))}`")
        master_lines.append(f"- dependencies: `{', '.join(canonical.get('dependencies', []))}`")
        master_lines.append(f"- catalog types: `{', '.join(canonical.get('catalog_types', []))}`")
        for endpoint in canonical.get("endpoints", []):
            master_lines.append(f"  - `{endpoint}`")
        master_lines.append("")
    _write_text(DOCS_DIR / "AURION_MASTER_DEV_DOCUMENT.md", "\n".join(master_lines))

    completeness_lines = [
        "# Feature Completeness Report",
        "",
        f"Generated at: `{_ts()}`",
        "",
        f"- coverage before: `{report_before['endpoint_metrics']['coverage_ratio']}`",
        f"- coverage after: `{report_after['endpoint_metrics']['coverage_ratio']}`",
        f"- SINAPI families before: `{report_before['sinapi_metrics']['effective_family_count']}`",
        f"- SINAPI families after: `{report_after['sinapi_metrics']['effective_family_count']}`",
        "",
    ]
    for module_name in CANONICAL_MODULE_ORDER:
        counts = Counter(entry["status"] for entry in matrix["modules"].get(module_name, []))
        completeness_lines.append(f"## {module_name}")
        completeness_lines.append("")
        completeness_lines.append(f"- implemented: `{counts.get('implemented', 0)}`")
        completeness_lines.append(f"- partial: `{counts.get('partial', 0)}`")
        completeness_lines.append(f"- missing: `{counts.get('missing', 0)}`")
        completeness_lines.append(f"- legacy: `{counts.get('legacy', 0)}`")
        completeness_lines.append("")
    _write_text(DOCS_DIR / "FEATURE_COMPLETENESS_REPORT.md", "\n".join(completeness_lines))

    _write_text(DOCS_DIR / "EDIFICIUS_WORKFLOW_MAP.md", "\n".join([
        "# Edificius Workflow Map",
        "",
        "1. Start from terrain and project shell.",
        "2. Model envelope first: walls, slabs, roofs, doors, windows and stairs.",
        "3. Keep authoring continuous in the same viewer context.",
        "4. Derive structure, hydraulic and electrical after the envelope stabilizes.",
        "5. Validate issues after generation, not before first result.",
        "6. Close the loop with quantities, cost and technical sheets.",
        "",
        "- `Vesta`: envelope, hosted openings, rooms, documentation.",
        "- `Topos`: terrain, geo context, anchoring.",
        "- `Structural`: starter structure and warnings.",
        "- `Hydraulic`: room-to-network handoff and slope/pressure hints.",
        "- `Electrical`: room intent to circuits and panels.",
        "- `Saturno`: family-to-cost traceability.",
    ]))

    _write_text(DOCS_DIR / "ALTOQI_WORKFLOW_MAP.md", "\n".join([
        "# AltoQi Workflow Map",
        "",
        "- `Eberick -> Structural`: processing rounds, load path, pre-dimensioning, warnings before detailing.",
        "- `Hydros -> Hydraulic`: floor-based networks, explicit connection checks, summary before docs.",
        "- `Lumine -> Electrical`: points first, circuits second, sizing and warnings before documentation.",
    ]))

    _write_text(DOCS_DIR / "MARKET_FUNCTION_COMPARISON.md", "\n".join([
        "# Market Function Comparison",
        "",
        "| reference software | aurion module | function band | current status | priority |",
        "|---|---|---|---|---|",
        "| Revit | vesta | envelope, hosted elements, documentation | partial/implemented mix | high |",
        "| Edificius | topos + vesta + saturno | terrain to docs continuity | partial/implemented mix | high |",
        "| Eberick | structural | pre-dimensioning and structural warnings | partial | high |",
        "| Hydros | hydraulic | network separation and checks | partial | high |",
        "| Lumine | electrical | circuits, sizing, panels | partial | high |",
        "| Promob | interior + catalog | presets and technical presentation | partial/implemented mix | medium |",
    ]))


def _write_module_refinement_report(report_before: Mapping[str, Any], report_after: Mapping[str, Any], matrix: Mapping[str, Any], technical_coverage: Mapping[str, Any]) -> None:
    lines = [
        "# Module Refinement Report",
        "",
        f"Generated at: `{_ts()}`",
        "",
        "## Coverage delta",
        "",
        f"- endpoint coverage before: `{report_before['endpoint_metrics']['coverage_ratio']}`",
        f"- endpoint coverage after: `{report_after['endpoint_metrics']['coverage_ratio']}`",
        f"- SINAPI families before: `{report_before['sinapi_metrics']['table_count']}`",
        f"- SINAPI families after: `{report_after['sinapi_metrics']['effective_family_count']}`",
        f"- catalog items before: `{report_before['catalog_metrics']['count']}`",
        f"- catalog items after: `{report_after['catalog_metrics']['count']}`",
        f"- catalog technical name count after: `{technical_coverage['technical_name_count']}`",
        "",
        "## Functions refined by module",
        "",
    ]
    for module_name in CANONICAL_MODULE_ORDER:
        entries = matrix["modules"].get(module_name, [])
        if not entries:
            continue
        counts = Counter(entry["status"] for entry in entries)
        lines.append(f"### {module_name}")
        lines.append("")
        lines.append(f"- implemented: `{counts.get('implemented', 0)}`")
        lines.append(f"- partial: `{counts.get('partial', 0)}`")
        lines.append(f"- missing: `{counts.get('missing', 0)}`")
        lines.append(f"- legacy: `{counts.get('legacy', 0)}`")
        lines.append("")
    _write_text(MODULE_REFINEMENT_REPORT_PATH, "\n".join(lines))


def build_parser() -> argparse.ArgumentParser:
    return argparse.ArgumentParser(description="Expand SINAPI, enrich catalog technical data and regenerate market-grade module reports.")


def main(argv: Iterable[str] | None = None) -> int:
    build_parser().parse_args(list(argv) if argv is not None else None)
    before_report = gsr.generate_system_report()
    expanded = _expand_sinapi_families()
    aliases = _build_family_aliases(expanded)

    _write_json(SINAPI_EXPANDED_TABLE_PATH, expanded)
    _write_json(SINAPI_FAMILY_MAPPING_PATH, aliases)
    _write_json(SINAPI_UNIT_RULES_PATH, {"generated_at": _ts(), "category_rules": UNIT_RULES})

    _update_pricebook()
    technical_coverage = _enrich_catalog(expanded)

    matrix = _market_matrix(before_report)
    _write_market_matrix(matrix, before_report)

    after_report = gsr.generate_system_report()
    gsr._write_reports(after_report)

    _write_docs(matrix, before_report, after_report, technical_coverage, len(expanded))
    after_report = gsr.generate_system_report()
    gsr._write_reports(after_report)
    _write_module_refinement_report(before_report, after_report, matrix, technical_coverage)

    summary = {
        "generated_at": _ts(),
        "sinapi_expanded_count": len(expanded),
        "sinapi_alias_count": len(aliases),
        "catalog_items": technical_coverage["catalog_count"],
        "catalog_technical_name_count": technical_coverage["technical_name_count"],
        "endpoint_coverage_before": before_report["endpoint_metrics"]["coverage_ratio"],
        "endpoint_coverage_after": after_report["endpoint_metrics"]["coverage_ratio"],
        "sinapi_families_before": before_report["sinapi_metrics"]["effective_family_count"],
        "sinapi_families_after": after_report["sinapi_metrics"]["effective_family_count"],
    }
    print(json.dumps(summary, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
