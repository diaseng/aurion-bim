from __future__ import annotations

from copy import deepcopy
import math
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field


app = FastAPI(title="Aurion BIM - Apolo (Solar)", version="0.2")
ENGINE_NAME = "apolo"


def _safe_number(value: Any, fallback: float = 0.0) -> float:
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return fallback
    return numeric if numeric == numeric else fallback


def _normalize_position(payload: Dict[str, Any], fallback: Dict[str, float]) -> Dict[str, float]:
    return {
        "x": round(_safe_number(payload.get("x"), fallback["x"]), 6),
        "y": round(_safe_number(payload.get("y"), fallback["y"]), 6),
        "z": round(_safe_number(payload.get("z"), fallback["z"]), 6),
    }


def _angular_delta(left: float, right: float) -> float:
    raw = abs(left - right) % 360.0
    return min(raw, 360.0 - raw)


class SolarPanel(BaseModel):
    id: str
    type: str
    power_watts: float
    efficiency: float
    dimensions: Dict[str, float]
    tilt_angle: float
    azimuth_angle: float
    position: Dict[str, float]
    string_id: Optional[str] = None
    row_index: Optional[int] = None
    column_index: Optional[int] = None
    roof_face_id: Optional[str] = None
    support_profile: Optional[str] = None
    alignment_source: Optional[str] = None


class Inverter(BaseModel):
    id: str
    type: str
    power_rating_kw: float
    efficiency: float
    mppt_channels: int
    group_id: Optional[str] = None
    input_string_ids: List[str] = Field(default_factory=list)
    position: Dict[str, float] = Field(default_factory=dict)


class SolarSystem(BaseModel):
    id: str
    name: str
    panels: List[SolarPanel]
    inverters: List[Inverter]
    total_capacity_kw: float
    roof_area_m2: float
    estimated_generation_kwh_year: float
    created_at: str
    alignment_context: Dict[str, Any] = Field(default_factory=dict)
    cost_link: Dict[str, Any] = Field(default_factory=dict)
    topology_notes: List[str] = Field(default_factory=list)


for _model in (SolarPanel, Inverter, SolarSystem):
    _model.model_rebuild()


solar_systems_db: Dict[str, Dict[str, Any]] = {}


def _normalize_panel(panel: Dict[str, Any], index: int, alignment_context: Dict[str, Any]) -> Dict[str, Any]:
    dimensions = panel.get("dimensions") if isinstance(panel.get("dimensions"), dict) else {}
    position = panel.get("position") if isinstance(panel.get("position"), dict) else {}
    fallback_x = round((index % 6) * 1.4, 6)
    fallback_y = round(math.floor(index / 6) * 2.4, 6)
    return {
        **deepcopy(panel),
        "dimensions": {
            "width": round(_safe_number(dimensions.get("width"), 1.13), 6),
            "height": round(_safe_number(dimensions.get("height"), 2.28), 6),
            "thickness": round(_safe_number(dimensions.get("thickness"), 0.04), 6),
        },
        "position": _normalize_position(position, {"x": fallback_x, "y": fallback_y, "z": 0.12}),
        "tilt_angle": round(_safe_number(panel.get("tilt_angle"), _safe_number(alignment_context.get("roof_tilt_deg"), 18.0)), 6),
        "azimuth_angle": round(_safe_number(panel.get("azimuth_angle"), _safe_number(alignment_context.get("roof_azimuth_deg"), 180.0)), 6),
        "string_id": str(panel.get("string_id") or "").strip() or None,
        "row_index": int(panel.get("row_index")) if panel.get("row_index") is not None else None,
        "column_index": int(panel.get("column_index")) if panel.get("column_index") is not None else None,
        "roof_face_id": str(panel.get("roof_face_id") or alignment_context.get("roof_face_id") or "roof_main"),
        "support_profile": str(panel.get("support_profile") or "aluminum_rail"),
        "alignment_source": str(panel.get("alignment_source") or alignment_context.get("reference_module") or "manual"),
    }


def _normalize_inverter(inverter: Dict[str, Any], index: int) -> Dict[str, Any]:
    position = inverter.get("position") if isinstance(inverter.get("position"), dict) else {}
    return {
        **deepcopy(inverter),
        "group_id": str(inverter.get("group_id") or f"INV_GROUP_{index + 1:02d}"),
        "input_string_ids": [str(item) for item in inverter.get("input_string_ids", []) if str(item).strip()],
        "position": _normalize_position(position, {"x": -1.8, "y": round(index * 1.6, 6), "z": 1.1}),
        "mppt_channels": max(1, int(round(_safe_number(inverter.get("mppt_channels"), 1)))),
        "power_rating_kw": round(_safe_number(inverter.get("power_rating_kw"), 5.0), 6),
        "efficiency": round(_safe_number(inverter.get("efficiency"), 0.97), 6),
    }


def _normalize_alignment_context(system: Dict[str, Any]) -> Dict[str, Any]:
    raw = system.get("alignment_context") if isinstance(system.get("alignment_context"), dict) else {}
    anchor = raw.get("anchor") if isinstance(raw.get("anchor"), dict) else {}
    reference_module = str(raw.get("reference_module") or raw.get("source") or "manual")
    roof_azimuth = _safe_number(raw.get("roof_azimuth_deg"), 180.0)
    return {
        "reference_module": reference_module,
        "roof_face_id": str(raw.get("roof_face_id") or "roof_main"),
        "anchor": _normalize_position(anchor, {"x": 0.0, "y": 0.0, "z": 0.0}),
        "rotation_deg": round(_safe_number(raw.get("rotation_deg"), roof_azimuth - 180.0), 6),
        "roof_tilt_deg": round(_safe_number(raw.get("roof_tilt_deg"), 18.0), 6),
        "roof_azimuth_deg": round(roof_azimuth, 6),
        "true_north_deg": round(_safe_number(raw.get("true_north_deg"), 0.0), 6),
        "source": reference_module,
    }


def _normalize_cost_link(system: Dict[str, Any]) -> Dict[str, Any]:
    raw = system.get("cost_link") if isinstance(system.get("cost_link"), dict) else {}
    source_modules = raw.get("source_modules") if isinstance(raw.get("source_modules"), list) else []
    return {
        "scope": str(raw.get("scope") or "saturno"),
        "budget_group": str(raw.get("budget_group") or "solar_pv"),
        "phase": str(raw.get("phase") or "schematic"),
        "source_modules": [str(item) for item in source_modules if str(item).strip()] or ["topos", "vesta", "apolo", "saturno"],
        "sinapi_hint": str(raw.get("sinapi_hint") or "CUSTOM_SOLAR_PV"),
    }


def _compute_topology(system: Dict[str, Any]) -> Dict[str, Any]:
    alignment = _normalize_alignment_context(system)
    panels = [_normalize_panel(panel, index, alignment) for index, panel in enumerate(system.get("panels", []))]
    inverters = [_normalize_inverter(inverter, index) for index, inverter in enumerate(system.get("inverters", []))]

    channel_count = max(1, sum(max(1, int(inverter["mppt_channels"])) for inverter in inverters) or 1)
    target_strings = min(max(1, channel_count), max(1, len(panels))) if panels else 0
    panels_per_string = max(1, math.ceil(len(panels) / max(target_strings, 1))) if panels else 1

    string_map: Dict[str, Dict[str, Any]] = {}
    for index, panel in enumerate(panels):
        auto_string_id = f"STR_{(index // panels_per_string) + 1:02d}"
        string_id = str(panel.get("string_id") or auto_string_id)
        panel["string_id"] = string_id
        panel["row_index"] = panel.get("row_index") if panel.get("row_index") is not None else (index // panels_per_string) + 1
        panel["column_index"] = panel.get("column_index") if panel.get("column_index") is not None else (index % panels_per_string) + 1
        string_entry = string_map.setdefault(
            string_id,
            {
                "string_id": string_id,
                "panel_ids": [],
                "panel_count": 0,
                "dc_capacity_kw": 0.0,
                "avg_tilt_deg": 0.0,
                "avg_azimuth_deg": 0.0,
                "roof_face_id": panel.get("roof_face_id") or alignment["roof_face_id"],
            },
        )
        string_entry["panel_ids"].append(panel["id"])
        string_entry["panel_count"] += 1
        string_entry["dc_capacity_kw"] += _safe_number(panel.get("power_watts"), 0.0) / 1000.0
        string_entry["avg_tilt_deg"] += _safe_number(panel.get("tilt_angle"), 0.0)
        string_entry["avg_azimuth_deg"] += _safe_number(panel.get("azimuth_angle"), 0.0)

    strings = []
    for entry in string_map.values():
        count = max(1, int(entry["panel_count"]))
        strings.append(
            {
                **entry,
                "dc_capacity_kw": round(entry["dc_capacity_kw"], 6),
                "avg_tilt_deg": round(entry["avg_tilt_deg"] / count, 6),
                "avg_azimuth_deg": round(entry["avg_azimuth_deg"] / count, 6),
            }
        )

    inverter_groups = []
    string_ids = [entry["string_id"] for entry in strings]
    for index, inverter in enumerate(inverters):
        group_id = str(inverter.get("group_id") or f"INV_GROUP_{index + 1:02d}")
        assigned = inverter["input_string_ids"] or string_ids[index::max(1, len(inverters))] or string_ids[:1]
        dc_capacity = sum(
            _safe_number(string_entry.get("dc_capacity_kw"), 0.0)
            for string_entry in strings
            if string_entry["string_id"] in assigned
        )
        ac_capacity = _safe_number(inverter.get("power_rating_kw"), 0.0)
        inverter["input_string_ids"] = assigned
        inverter_groups.append(
            {
                "group_id": group_id,
                "inverter_ids": [inverter["id"]],
                "string_ids": assigned,
                "dc_capacity_kw": round(dc_capacity, 6),
                "ac_capacity_kw": round(ac_capacity, 6),
                "dc_ac_ratio": round(dc_capacity / ac_capacity, 6) if ac_capacity > 0 else None,
                "mppt_channels": inverter["mppt_channels"],
            }
        )

    cost_link = _normalize_cost_link(system)
    cost_link.update(
        {
            "panel_count": len(panels),
            "inverter_count": len(inverters),
            "string_count": len(strings),
            "capacity_kw": round(sum(_safe_number(panel.get("power_watts"), 0.0) for panel in panels) / 1000.0, 6),
            "line_items": [
                {"category": "panel", "quantity": len(panels), "unit": "un"},
                {"category": "inverter", "quantity": len(inverters), "unit": "un"},
                {"category": "string", "quantity": len(strings), "unit": "group"},
                {"category": "roof_area", "quantity": round(_safe_number(system.get("roof_area_m2"), 0.0), 3), "unit": "m2"},
            ],
        }
    )

    return {
        "strings": strings,
        "inverter_groups": inverter_groups,
        "alignment": alignment,
        "cost_link": cost_link,
        "panels": panels,
        "inverters": inverters,
    }


def _normalize_system_record(system: Dict[str, Any]) -> Dict[str, Any]:
    normalized = deepcopy(system)
    topology = _compute_topology(normalized)
    normalized["panels"] = topology["panels"]
    normalized["inverters"] = topology["inverters"]
    normalized["alignment_context"] = topology["alignment"]
    normalized["cost_link"] = topology["cost_link"]
    normalized["topology_summary"] = {
        "string_count": len(topology["strings"]),
        "inverter_group_count": len(topology["inverter_groups"]),
        "panel_count": len(topology["panels"]),
    }
    normalized["total_capacity_kw"] = round(
        sum(_safe_number(panel.get("power_watts"), 0.0) for panel in topology["panels"]) / 1000.0,
        6,
    )
    return normalized


def _system_or_404(system_id: str) -> Dict[str, Any]:
    system = solar_systems_db.get(system_id)
    if system is None:
        raise HTTPException(status_code=404, detail="Solar system not found")
    return system


@app.get(f"/{ENGINE_NAME}/health")
@app.get("/health")
def health():
    return {"status": "ok", "service": "apolo"}


@app.get(f"/{ENGINE_NAME}/capabilities")
@app.get("/capabilities")
def capabilities():
    return {
        "service": "apolo",
        "description": "Solar photovoltaic system design and simulation",
        "endpoints": [
            f"/{ENGINE_NAME}/health",
            f"/{ENGINE_NAME}/capabilities",
            f"/{ENGINE_NAME}/solar-systems",
            f"/{ENGINE_NAME}/solar-systems/{{system_id}}",
            f"/{ENGINE_NAME}/solar-systems/{{system_id}}/panels",
            f"/{ENGINE_NAME}/solar-systems/{{system_id}}/inverters",
            f"/{ENGINE_NAME}/solar-systems/{{system_id}}/topology",
            f"/{ENGINE_NAME}/solar-systems/{{system_id}}/calculate-efficiency",
            f"/{ENGINE_NAME}/solar-systems/{{system_id}}/simulate-generation",
        ],
    }


@app.post(f"/{ENGINE_NAME}/solar-systems")
@app.post("/solar-systems")
def create_solar_system(system: SolarSystem):
    if system.id in solar_systems_db:
        raise HTTPException(status_code=400, detail="Solar system already exists")
    normalized = _normalize_system_record(system.model_dump())
    solar_systems_db[system.id] = normalized
    return {"message": "Solar system created", "system": normalized}


@app.get(f"/{ENGINE_NAME}/solar-systems")
@app.get("/solar-systems")
def list_solar_systems():
    return {"solar_systems": [_normalize_system_record(system) for system in solar_systems_db.values()]}


@app.get(f"/{ENGINE_NAME}/solar-systems/{{system_id}}")
@app.get("/solar-systems/{system_id}")
def get_solar_system(system_id: str):
    return _normalize_system_record(_system_or_404(system_id))


@app.put(f"/{ENGINE_NAME}/solar-systems/{{system_id}}")
@app.put("/solar-systems/{system_id}")
def update_solar_system(system_id: str, updates: Dict[str, Any]):
    system = deepcopy(_system_or_404(system_id))
    system.update(deepcopy(updates))
    normalized = _normalize_system_record(system)
    solar_systems_db[system_id] = normalized
    return {"message": "Solar system updated", "system": normalized}


@app.delete(f"/{ENGINE_NAME}/solar-systems/{{system_id}}")
@app.delete("/solar-systems/{system_id}")
def delete_solar_system(system_id: str):
    _system_or_404(system_id)
    del solar_systems_db[system_id]
    return {"message": "Solar system deleted"}


@app.post(f"/{ENGINE_NAME}/solar-systems/{{system_id}}/panels")
@app.post("/solar-systems/{system_id}/panels")
def add_panel(system_id: str, panel: SolarPanel):
    system = deepcopy(_system_or_404(system_id))
    system.setdefault("panels", []).append(panel.model_dump())
    normalized = _normalize_system_record(system)
    solar_systems_db[system_id] = normalized
    added_panel = next((item for item in normalized["panels"] if item["id"] == panel.id), panel.model_dump())
    return {"message": "Panel added", "panel": added_panel}


@app.get(f"/{ENGINE_NAME}/solar-systems/{{system_id}}/panels")
@app.get("/solar-systems/{system_id}/panels")
def get_panels(system_id: str):
    system = _normalize_system_record(_system_or_404(system_id))
    return {"panels": system["panels"]}


@app.post(f"/{ENGINE_NAME}/solar-systems/{{system_id}}/inverters")
@app.post("/solar-systems/{system_id}/inverters")
def add_inverter(system_id: str, inverter: Inverter):
    system = deepcopy(_system_or_404(system_id))
    system.setdefault("inverters", []).append(inverter.model_dump())
    normalized = _normalize_system_record(system)
    solar_systems_db[system_id] = normalized
    added_inverter = next((item for item in normalized["inverters"] if item["id"] == inverter.id), inverter.model_dump())
    return {"message": "Inverter added", "inverter": added_inverter}


@app.get(f"/{ENGINE_NAME}/solar-systems/{{system_id}}/inverters")
@app.get("/solar-systems/{system_id}/inverters")
def get_inverters(system_id: str):
    system = _normalize_system_record(_system_or_404(system_id))
    return {"inverters": system["inverters"]}


@app.get(f"/{ENGINE_NAME}/solar-systems/{{system_id}}/topology")
@app.get("/solar-systems/{system_id}/topology")
def get_topology(system_id: str):
    system = _normalize_system_record(_system_or_404(system_id))
    topology = _compute_topology(system)
    return {
        "system_id": system_id,
        "strings": topology["strings"],
        "inverter_groups": topology["inverter_groups"],
        "alignment": topology["alignment"],
        "cost_link": topology["cost_link"],
    }


@app.post(f"/{ENGINE_NAME}/solar-systems/{{system_id}}/calculate-efficiency")
@app.post("/solar-systems/{system_id}/calculate-efficiency")
def calculate_efficiency(system_id: str, location_data: Dict[str, Any]):
    system = _normalize_system_record(_system_or_404(system_id))
    panels = system["panels"]
    if not panels:
        raise HTTPException(status_code=400, detail="At least one panel is required")

    topology = _compute_topology(system)
    alignment = topology["alignment"]
    base_efficiency = sum(_safe_number(panel.get("efficiency"), 0.0) for panel in panels) / len(panels)
    location_factor = _safe_number(location_data.get("solar_irradiance_factor"), 1.0)
    avg_tilt = sum(_safe_number(panel.get("tilt_angle"), 0.0) for panel in panels) / len(panels)
    avg_azimuth = sum(_safe_number(panel.get("azimuth_angle"), 0.0) for panel in panels) / len(panels)
    tilt_delta = abs(avg_tilt - _safe_number(alignment.get("roof_tilt_deg"), avg_tilt))
    azimuth_delta = _angular_delta(avg_azimuth, _safe_number(alignment.get("roof_azimuth_deg"), avg_azimuth))
    tilt_factor = max(0.82, 1.0 - (tilt_delta / 90.0) * 0.25)
    azimuth_factor = max(0.8, 1.0 - (azimuth_delta / 180.0) * 0.3)
    overall_efficiency = base_efficiency * location_factor * tilt_factor * azimuth_factor

    return {
        "system_id": system_id,
        "overall_efficiency": overall_efficiency,
        "base_panel_efficiency": base_efficiency,
        "location_factor": location_factor,
        "tilt_factor": tilt_factor,
        "azimuth_factor": azimuth_factor,
        "alignment_source": alignment["reference_module"],
        "string_count": len(topology["strings"]),
        "inverter_group_count": len(topology["inverter_groups"]),
    }


@app.post(f"/{ENGINE_NAME}/solar-systems/{{system_id}}/simulate-generation")
@app.post("/solar-systems/{system_id}/simulate-generation")
def simulate_generation(system_id: str, simulation_params: Dict[str, Any]):
    system = _normalize_system_record(_system_or_404(system_id))
    topology = _compute_topology(system)
    capacity_kw = _safe_number(system.get("total_capacity_kw"), 0.0)
    hours_sunlight = _safe_number(simulation_params.get("annual_sunlight_hours"), 1500.0)
    inverter_efficiency = (
        sum(_safe_number(inverter.get("efficiency"), 0.97) for inverter in system["inverters"]) / len(system["inverters"])
        if system["inverters"]
        else 0.97
    )
    system_efficiency = _safe_number(simulation_params.get("system_efficiency"), inverter_efficiency * 0.9)
    degradation_factor = _safe_number(simulation_params.get("annual_degradation"), 0.005)

    annual_generation_kwh = capacity_kw * hours_sunlight * system_efficiency * (1 - degradation_factor)
    monthly_generation = annual_generation_kwh / 12 if annual_generation_kwh else 0.0

    stored = deepcopy(system)
    stored["estimated_generation_kwh_year"] = round(annual_generation_kwh, 6)
    solar_systems_db[system_id] = _normalize_system_record(stored)

    return {
        "system_id": system_id,
        "annual_generation_kwh": annual_generation_kwh,
        "monthly_generation_kwh": monthly_generation,
        "capacity_factor": annual_generation_kwh / (capacity_kw * 8760) if capacity_kw > 0 else 0.0,
        "simulation_parameters": simulation_params,
        "string_count": len(topology["strings"]),
        "inverter_group_count": len(topology["inverter_groups"]),
        "saturno_scope": topology["cost_link"]["budget_group"],
    }
