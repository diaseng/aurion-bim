from __future__ import annotations

import json
from typing import Any, Dict, List

from apps.catalog.contracts_unified import apply_unified_element_contract
from apps.core.project_model import utc_now_iso
from apps.core.revision_discipline_storage import load_discipline_store, save_discipline_store
from apps.core.revisions import get_revision_dir
from apps.engines.common import (
    catalog_reference,
    distance3,
    element_index_entry,
    ifc_reference,
    make_id,
    next_nominal_size,
    point3,
    safe_number,
    safe_text,
    upsert_item,
)
from apps.saturno.mapping_engine import bind_unified_cost_fields


PIPE_DIAMETERS = [20, 25, 32, 40, 50, 60, 75, 100]

NETWORK_LABELS = {
    "cold_water": "agua fria",
    "hot_water": "agua quente",
    "sewage": "esgoto sanitario",
    "rainwater": "pluvial",
}


def _default_store(project_id: str, revision_id: str) -> Dict[str, Any]:
    return {
        "project_id": project_id,
        "revision_id": revision_id,
        "discipline": "hydraulic",
        "updated_at": utc_now_iso(),
        "networks": [],
        "summary": {},
        "element_index": [],
    }


def _load(project_id: str, revision_id: str) -> Dict[str, Any]:
    return load_discipline_store(project_id, revision_id, "hydraulic", _default_store(project_id, revision_id))


def _architecture_count(project_id: str, revision_id: str) -> int:
    path = get_revision_dir(project_id, revision_id) / "central_model.json"
    if not path.exists():
        return 0
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return 0
    return len([item for item in payload.get("elements", []) if isinstance(item, dict)])


def _normalize_segment(payload: Dict[str, Any], index: int) -> Dict[str, Any]:
    flow_lpm = max(0.1, safe_number(payload.get("flow_lpm"), safe_number(payload.get("fixture_units"), 1.0) * 8.0))
    system = safe_text(payload.get("system"), "cold_water")
    normalized = {
        "id": safe_text(payload.get("id"), f"PIPE_{index + 1:03d}"),
        "start": point3(payload.get("start"), (0.0, 0.0, 0.0)),
        "end": point3(payload.get("end"), (3.0, 0.0, 0.0)),
        "diameter_mm": max(20.0, safe_number(payload.get("diameter_mm"), 25.0)),
        "flow_lpm": flow_lpm,
        "slope_pct": safe_number(payload.get("slope_pct"), 0.0),
        "system": system,
        "system_label": NETWORK_LABELS.get(system, system.replace("_", " ")),
        "architecture_element_id": safe_text(payload.get("architecture_element_id")),
        "catalog": catalog_reference(payload),
        "ifc": ifc_reference(payload),
    }
    return apply_unified_element_contract(
        bind_unified_cost_fields({**normalized, "category": "pipe", "type": "pipe"}),
        element_id=normalized["id"],
        discipline="hydraulic",
    )


def _normalize_reservoir(payload: Dict[str, Any], index: int) -> Dict[str, Any]:
    position = point3(payload.get("position"), (0.0, 0.0, 0.0))
    normalized = {
        "id": safe_text(payload.get("id"), f"RES_{index + 1:03d}"),
        "position": position,
        "capacity_l": max(100.0, safe_number(payload.get("capacity_l"), 1000.0)),
        "elevation_m": safe_number(payload.get("elevation_m"), position[2]),
        "kind": safe_text(payload.get("kind"), "upper_tank"),
        "catalog": catalog_reference(payload),
        "ifc": ifc_reference(payload),
    }
    return apply_unified_element_contract(
        bind_unified_cost_fields({**normalized, "category": "reservoir", "type": "reservoir"}),
        element_id=normalized["id"],
        discipline="hydraulic",
    )


def _normalize_pump(payload: Dict[str, Any], index: int) -> Dict[str, Any]:
    normalized = {
        "id": safe_text(payload.get("id"), f"PUMP_{index + 1:03d}"),
        "position": point3(payload.get("position"), (0.0, 0.0, 0.0)),
        "flow_rate_m3h": max(0.3, safe_number(payload.get("flow_rate_m3h"), 2.0)),
        "head_m": max(3.0, safe_number(payload.get("head_m"), 12.0)),
        "power_kw": max(0.2, safe_number(payload.get("power_kw"), 0.75)),
        "catalog": catalog_reference(payload),
        "ifc": ifc_reference(payload),
    }
    return apply_unified_element_contract(
        bind_unified_cost_fields({**normalized, "category": "pump", "type": "pump"}),
        element_id=normalized["id"],
        discipline="hydraulic",
    )


def _normalize_fixture(payload: Dict[str, Any], index: int) -> Dict[str, Any]:
    fixture_type = safe_text(payload.get("fixture_type"), "tap")
    normalized = {
        "id": safe_text(payload.get("id"), f"FXT_{index + 1:03d}"),
        "fixture_type": fixture_type,
        "position": point3(payload.get("position"), (0.0, 0.0, 0.0)),
        "flow_lpm": max(0.1, safe_number(payload.get("flow_lpm"), 6.0)),
        "fixture_preset": safe_text(payload.get("fixture_preset"), fixture_type.replace("_", " ")),
        "architecture_element_id": safe_text(payload.get("architecture_element_id")),
        "catalog": catalog_reference(payload),
        "ifc": ifc_reference(payload),
    }
    return apply_unified_element_contract(
        bind_unified_cost_fields({**normalized, "category": "sanitary", "type": "sanitary"}),
        element_id=normalized["id"],
        discipline="hydraulic",
    )


def _analyze_network(network: Dict[str, Any]) -> Dict[str, Any]:
    segments = network.get("segments", [])
    reservoirs = network.get("reservoirs", [])
    pumps = network.get("pumps", [])
    fixtures = network.get("fixtures", [])

    total_length = sum(distance3(item.get("start"), item.get("end")) for item in segments)
    demand_lpm = sum(safe_number(item.get("flow_lpm"), 0.0) for item in fixtures)
    pump_head = sum(safe_number(item.get("head_m"), 0.0) for item in pumps)
    reservoir_head = max((safe_number(item.get("elevation_m"), 0.0) for item in reservoirs), default=0.0)
    losses = total_length * 0.08
    available_pressure_m = pump_head + reservoir_head - losses
    required_pressure_m = max(6.0, demand_lpm * 0.05)
    network_type = safe_text(network.get("network_type"), "cold_water")
    system_label = NETWORK_LABELS.get(network_type, network_type.replace("_", " "))

    segment_sizing = []
    positive_slope_segments = 0
    for segment in segments:
        suggested_diameter = next_nominal_size(safe_number(segment.get("flow_lpm"), 1.0), PIPE_DIAMETERS, factor=1.0)
        slope_pct = safe_number(segment.get("slope_pct"), 0.0)
        if slope_pct > 0:
            positive_slope_segments += 1
        segment_sizing.append(
            {
                "segment_id": safe_text(segment.get("id")),
                "flow_lpm": round(safe_number(segment.get("flow_lpm"), 0.0), 3),
                "existing_diameter_mm": safe_number(segment.get("diameter_mm"), 25.0),
                "suggested_diameter_mm": suggested_diameter,
                "length_m": round(distance3(segment.get("start"), segment.get("end")), 3),
                "slope_pct": round(slope_pct, 3),
            }
        )

    design_messages = []
    if network_type in {"sewage", "rainwater"} and positive_slope_segments < len(segments):
        design_messages.append("Nem todos os trechos possuem declividade positiva para rede por gravidade.")
    if available_pressure_m < required_pressure_m:
        design_messages.append("Pressao disponivel abaixo do recomendado para os fixtures conectados.")
    if not design_messages:
        design_messages.append("Rede coerente para demonstracao SAFE MODE.")
    nbr_messages = {
        "cold_water": ["NBR 5626: validar continuidade e pressao nos pontos de consumo."],
        "hot_water": ["NBR 5626 / NBR 7198: revisar temperatura, dilatacao e continuidade da rede quente."],
        "sewage": ["NBR 8160: revisar declividade minima, ventilacao e mudancas de direcao."],
        "rainwater": ["NBR 10844: conferir captacao, condutores e saida da drenagem pluvial."],
    }.get(network_type, ["Revisar aderencia normativa da rede antes da publicacao."])

    return {
        "network_label": system_label,
        "total_pipe_length_m": round(total_length, 3),
        "demand_lpm": round(demand_lpm, 3),
        "available_pressure_m": round(available_pressure_m, 3),
        "required_pressure_m": round(required_pressure_m, 3),
        "pressure_ok": available_pressure_m >= required_pressure_m,
        "positive_slope_segments": positive_slope_segments,
        "vent_hint": "Prever ventilacao secundaria nos ramais criticos." if network_type == "sewage" else "Ventilacao dedicada nao destacada neste envelope.",
        "design_messages": design_messages,
        "nbr_messages": nbr_messages,
        "segment_sizing": segment_sizing,
    }


def _normalize_network(payload: Dict[str, Any]) -> Dict[str, Any]:
    segments = [
        _normalize_segment(item, index)
        for index, item in enumerate(payload.get("segments") or payload.get("pipes") or [])
        if isinstance(item, dict)
    ]
    reservoirs = [
        _normalize_reservoir(item, index)
        for index, item in enumerate(payload.get("reservoirs") or [])
        if isinstance(item, dict)
    ]
    pumps = [
        _normalize_pump(item, index)
        for index, item in enumerate(payload.get("pumps") or [])
        if isinstance(item, dict)
    ]
    fixtures = [
        _normalize_fixture(item, index)
        for index, item in enumerate(payload.get("fixtures") or payload.get("points") or [])
        if isinstance(item, dict)
    ]

    return {
        "id": safe_text(payload.get("id"), make_id("HYD")),
        "project_id": safe_text(payload.get("project_id")),
        "revision_id": safe_text(payload.get("revision_id")),
        "discipline": "hydraulic",
        "floor": safe_text(payload.get("floor") or payload.get("level_id"), "L1"),
        "network_type": safe_text(payload.get("network_type"), "cold_water"),
        "segments": segments,
        "reservoirs": reservoirs,
        "pumps": pumps,
        "fixtures": fixtures,
        "analysis": _analyze_network(
            {
                "segments": segments,
                "reservoirs": reservoirs,
                "pumps": pumps,
                "fixtures": fixtures,
            }
        ),
        "updated_at": utc_now_iso(),
    }


def _summary(store: Dict[str, Any], project_id: str, revision_id: str) -> Dict[str, Any]:
    networks = store.get("networks", [])
    latest = networks[-1] if networks else {}
    analysis = latest.get("analysis", {}) if isinstance(latest, dict) else {}
    type_counts: Dict[str, int] = {}
    for network in networks:
        if not isinstance(network, dict):
            continue
        network_type = safe_text(network.get("network_type"), "cold_water")
        type_counts[network_type] = type_counts.get(network_type, 0) + 1
    return {
        "count": len(networks),
        "latest_network_id": latest.get("id"),
        "demand_lpm": analysis.get("demand_lpm", 0.0),
        "available_pressure_m": analysis.get("available_pressure_m", 0.0),
        "required_pressure_m": analysis.get("required_pressure_m", 0.0),
        "network_type_counts": type_counts,
        "network_label": analysis.get("network_label"),
        "design_messages": analysis.get("design_messages") or [],
        "nbr_messages": analysis.get("nbr_messages") or [],
        "architecture_available_count": _architecture_count(project_id, revision_id),
    }


def _element_index(store: Dict[str, Any]) -> List[Dict[str, Any]]:
    entries: List[Dict[str, Any]] = []
    for network in store.get("networks", []):
        network_id = safe_text(network.get("id"))
        for segment in network.get("segments", []):
            entries.append(
                element_index_entry(
                    safe_text(segment.get("id")),
                    "pipe",
                    network_id=network_id,
                    discipline="hydraulic",
                    catalog_item_id=segment.get("catalog_item_id"),
                    family_id=segment.get("family_id"),
                    sinapi_code=segment.get("sinapi_code"),
                )
            )
        for reservoir in network.get("reservoirs", []):
            entries.append(
                element_index_entry(
                    safe_text(reservoir.get("id")),
                    "reservoir",
                    network_id=network_id,
                    discipline="hydraulic",
                    catalog_item_id=reservoir.get("catalog_item_id"),
                    family_id=reservoir.get("family_id"),
                    sinapi_code=reservoir.get("sinapi_code"),
                )
            )
        for pump in network.get("pumps", []):
            entries.append(
                element_index_entry(
                    safe_text(pump.get("id")),
                    "pump",
                    network_id=network_id,
                    discipline="hydraulic",
                    catalog_item_id=pump.get("catalog_item_id"),
                    family_id=pump.get("family_id"),
                    sinapi_code=pump.get("sinapi_code"),
                )
            )
        for fixture in network.get("fixtures", []):
            entries.append(
                element_index_entry(
                    safe_text(fixture.get("id")),
                    "hydraulic-fixture",
                    network_id=network_id,
                    discipline="hydraulic",
                    catalog_item_id=fixture.get("catalog_item_id"),
                    family_id=fixture.get("family_id"),
                    sinapi_code=fixture.get("sinapi_code"),
                )
            )
    return entries


def _snapshot(project_id: str, revision_id: str, store: Dict[str, Any]) -> Dict[str, Any]:
    next_store = dict(store)
    next_store["summary"] = _summary(next_store, project_id, revision_id)
    next_store["element_index"] = _element_index(next_store)
    next_store["updated_at"] = utc_now_iso()
    save_discipline_store(project_id, revision_id, "hydraulic", next_store)
    return next_store


def get_hydraulic_snapshot(project_id: str, revision_id: str) -> Dict[str, Any]:
    return _snapshot(project_id, revision_id, _load(project_id, revision_id))


def upsert_hydraulic_network(project_id: str, revision_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    store = _load(project_id, revision_id)
    network = _normalize_network(payload)
    network["project_id"] = project_id
    network["revision_id"] = revision_id
    store["networks"] = upsert_item(store.get("networks", []), network)
    return _snapshot(project_id, revision_id, store)
