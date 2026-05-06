from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from apps.catalog.contracts_unified import apply_unified_element_contract
from apps.core.project_model import utc_now_iso
from apps.core.revision_discipline_storage import load_discipline_store, save_discipline_store
from apps.core.revisions import get_revision_dir
from apps.engines.common import (
    average_position,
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


BREAKER_SIZES = [10, 16, 20, 25, 32, 40, 50, 63]
CONDUCTOR_SECTIONS = [1.5, 2.5, 4, 6, 10, 16]
POINT_LOAD_DEFAULTS = {
    "outlet": 100.0,
    "light": 120.0,
    "switch": 20.0,
}


def _default_store(project_id: str, revision_id: str) -> Dict[str, Any]:
    return {
        "project_id": project_id,
        "revision_id": revision_id,
        "discipline": "electrical",
        "updated_at": utc_now_iso(),
        "circuits": [],
        "points": [],
        "conduits": [],
        "dimensioning_runs": [],
        "last_dimensioning": None,
        "materials": {},
        "summary": {},
        "element_index": [],
    }


def _load(project_id: str, revision_id: str) -> Dict[str, Any]:
    return load_discipline_store(project_id, revision_id, "electrical", _default_store(project_id, revision_id))


def _architecture_ids(project_id: str, revision_id: str) -> set[str]:
    path = get_revision_dir(project_id, revision_id) / "central_model.json"
    if not path.exists():
        return set()
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return set()

    ids = set()
    for item in payload.get("elements", []):
        if not isinstance(item, dict):
            continue
        element_id = safe_text(item.get("id"))
        if element_id:
            ids.add(element_id)
    return ids


def _structural_index(project_id: str, revision_id: str) -> List[Dict[str, Any]]:
    structural_path = get_revision_dir(project_id, revision_id) / "discipline_engines" / "structural.json"
    if not structural_path.exists():
        return []
    try:
        payload = json.loads(structural_path.read_text(encoding="utf-8"))
    except Exception:
        return []
    element_index = payload.get("element_index")
    return [item for item in element_index if isinstance(item, dict)] if isinstance(element_index, list) else []


def _normalize_circuit(payload: Dict[str, Any]) -> Dict[str, Any]:
    path_start = point3(payload.get("path_start"), (0.0, 0.0, 2.6))
    path_end = point3(payload.get("path_end"))
    if path_end == [0.0, 0.0, 0.0]:
        path_end = average_position([path_start, payload.get("position"), payload.get("centroid"), (3.0, 0.0, 2.6)])
    normalized = {
        "id": safe_text(payload.get("id"), make_id("CIR")),
        "project_id": safe_text(payload.get("project_id")),
        "revision_id": safe_text(payload.get("revision_id")),
        "discipline": "electrical",
        "floor": safe_text(payload.get("floor") or payload.get("level_id"), "L1"),
        "panel_id": safe_text(payload.get("panel_id"), "PANEL_MAIN"),
        "voltage_v": safe_number(payload.get("voltage_v"), 127.0),
        "power_factor": max(0.6, safe_number(payload.get("power_factor"), 0.92)),
        "demand_factor": max(0.5, safe_number(payload.get("demand_factor"), 0.85)),
        "point_ids": [safe_text(item) for item in payload.get("point_ids", []) if safe_text(item)],
        "path_start": path_start,
        "path_end": path_end,
        "architecture_element_id": safe_text(payload.get("architecture_element_id")),
        "catalog": catalog_reference(payload),
        "ifc": ifc_reference(payload),
        "notes": safe_text(payload.get("notes")),
        "updated_at": utc_now_iso(),
    }
    return apply_unified_element_contract(
        bind_unified_cost_fields({**normalized, "category": "circuit", "type": "circuit"}),
        element_id=normalized["id"],
        discipline="electrical",
    )


def _normalize_point(payload: Dict[str, Any]) -> Dict[str, Any]:
    point_type = safe_text(payload.get("point_type"), "outlet").lower()
    fallback_z = 0.3 if point_type == "outlet" else 2.7 if point_type == "light" else 1.2
    default_power = POINT_LOAD_DEFAULTS.get(point_type, 100.0)
    normalized = {
        "id": safe_text(payload.get("id"), make_id("PNT")),
        "project_id": safe_text(payload.get("project_id")),
        "revision_id": safe_text(payload.get("revision_id")),
        "discipline": "electrical",
        "floor": safe_text(payload.get("floor") or payload.get("level_id"), "L1"),
        "point_type": point_type,
        "position": point3(payload.get("position"), (0.0, 0.0, fallback_z)),
        "power_w": max(1.0, safe_number(payload.get("power_w"), default_power)),
        "voltage_v": safe_number(payload.get("voltage_v"), 127.0),
        "circuit_id": safe_text(payload.get("circuit_id"), "CIR_MAIN"),
        "panel_id": safe_text(payload.get("panel_id"), "PANEL_MAIN"),
        "load_name": safe_text(payload.get("load_name"), point_type),
        "architecture_element_id": safe_text(payload.get("architecture_element_id")),
        "catalog": catalog_reference(payload),
        "ifc": ifc_reference(payload),
        "updated_at": utc_now_iso(),
    }
    return apply_unified_element_contract(
        bind_unified_cost_fields({**normalized, "category": point_type, "type": point_type}),
        element_id=normalized["id"],
        discipline="electrical",
    )


def _normalize_conduit(payload: Dict[str, Any]) -> Dict[str, Any]:
    normalized = {
        "id": safe_text(payload.get("id"), make_id("CDT")),
        "project_id": safe_text(payload.get("project_id")),
        "revision_id": safe_text(payload.get("revision_id")),
        "discipline": "electrical",
        "floor": safe_text(payload.get("floor") or payload.get("level_id"), "L1"),
        "start": point3(payload.get("start"), (0.0, 0.0, 2.6)),
        "end": point3(payload.get("end"), (3.0, 0.0, 2.6)),
        "diameter_mm": max(16.0, safe_number(payload.get("diameter_mm"), 25.0)),
        "circuit_id": safe_text(payload.get("circuit_id"), "CIR_MAIN"),
        "route_type": safe_text(payload.get("route_type"), "embedded"),
        "architecture_element_id": safe_text(payload.get("architecture_element_id")),
        "catalog": catalog_reference(payload),
        "ifc": ifc_reference(payload),
        "updated_at": utc_now_iso(),
    }
    return apply_unified_element_contract(
        bind_unified_cost_fields({**normalized, "category": "conduit", "type": "conduit"}),
        element_id=normalized["id"],
        discipline="electrical",
    )


def _materialize(store: Dict[str, Any]) -> Dict[str, Any]:
    points = store.get("points", [])
    conduits = store.get("conduits", [])
    circuits = store.get("circuits", [])

    conduit_length = round(sum(distance3(item.get("start"), item.get("end")) for item in conduits), 3)
    installed_power = round(sum(safe_number(item.get("power_w"), 0.0) for item in points), 3)
    point_count_by_type: Dict[str, int] = {}
    panel_totals: Dict[str, Dict[str, float]] = {}
    for item in points:
        point_type = safe_text(item.get("point_type"), "outlet")
        point_count_by_type[point_type] = point_count_by_type.get(point_type, 0) + 1
        panel_id = safe_text(item.get("panel_id"), "PANEL_MAIN")
        panel_entry = panel_totals.setdefault(panel_id, {"installed_power_w": 0.0, "point_count": 0.0})
        panel_entry["installed_power_w"] += safe_number(item.get("power_w"), 0.0)
        panel_entry["point_count"] += 1.0

    nominal_conductor_length = round(conduit_length * 3.0, 3)
    panel_material_list = []
    dimensioning_runs = [item for item in store.get("dimensioning_runs", []) if isinstance(item, dict)]
    for panel_id, entry in sorted(panel_totals.items()):
        panel_circuits = [item for item in dimensioning_runs if safe_text(item.get("panel_id"), "PANEL_MAIN") == panel_id]
        panel_material_list.append(
            {
                "panel_id": panel_id,
                "installed_power_w": round(entry["installed_power_w"], 3),
                "point_count": int(entry["point_count"]),
                "circuit_count": len(panel_circuits),
                "breaker_list_a": [safe_number(item.get("breaker_a"), 0.0) for item in panel_circuits],
                "conductor_sections_mm2": [safe_number(item.get("conductor_section_mm2"), 0.0) for item in panel_circuits],
            }
        )
    return {
        "installed_power_w": installed_power,
        "conduit_length_m": conduit_length,
        "estimated_conductor_length_m": nominal_conductor_length,
        "circuit_count": len(circuits),
        "point_count_by_type": point_count_by_type,
        "panel_material_list": panel_material_list,
    }


def _auto_design_circuits(store: Dict[str, Any]) -> List[Dict[str, Any]]:
    groups: Dict[tuple[str, str], List[Dict[str, Any]]] = {}
    for point in [item for item in store.get("points", []) if isinstance(item, dict)]:
        panel_id = safe_text(point.get("panel_id"), "PANEL_MAIN")
        point_type = safe_text(point.get("point_type"), "outlet")
        groups.setdefault((panel_id, point_type), []).append(point)

    circuits: List[Dict[str, Any]] = []
    for index, ((panel_id, point_type), points) in enumerate(sorted(groups.items()), start=1):
        start_point = average_position([item.get("position") for item in points])
        furthest_point = max(points, key=lambda item: distance3(start_point, item.get("position")))
        installed_power = sum(safe_number(item.get("power_w"), 0.0) for item in points)
        circuits.append(
            _normalize_circuit(
                {
                    "id": f"AUTO_CIR_{index:02d}",
                    "floor": safe_text(points[0].get("floor"), "L1"),
                    "panel_id": panel_id,
                    "voltage_v": 220.0 if point_type == "light" else 127.0,
                    "power_factor": 0.92,
                    "demand_factor": 0.8 if point_type == "outlet" else 0.95,
                    "point_ids": [safe_text(item.get("id")) for item in points],
                    "path_start": start_point,
                    "path_end": point3(furthest_point.get("position"), start_point),
                    "notes": f"Auto design {point_type} | {len(points)} ponto(s) | {round(installed_power, 1)} W",
                }
            )
        )
    return circuits


def _rebuild_element_index(store: Dict[str, Any]) -> List[Dict[str, Any]]:
    index: List[Dict[str, Any]] = []
    for circuit in store.get("circuits", []):
        index.append(
            element_index_entry(
                safe_text(circuit.get("id")),
                "circuit",
                discipline="electrical",
                floor=circuit.get("floor"),
                catalog_item_id=circuit.get("catalog_item_id"),
                family_id=circuit.get("family_id"),
                sinapi_code=circuit.get("sinapi_code"),
            )
        )
    for point in store.get("points", []):
        point_type = safe_text(point.get("point_type"), "outlet").lower()
        mapped_type = "light" if point_type == "light" else "outlet" if point_type == "outlet" else "electrical-point"
        index.append(
            element_index_entry(
                safe_text(point.get("id")),
                mapped_type,
                discipline="electrical",
                floor=point.get("floor"),
                catalog_item_id=point.get("catalog_item_id"),
                family_id=point.get("family_id"),
                sinapi_code=point.get("sinapi_code"),
            )
        )
    for conduit in store.get("conduits", []):
        index.append(
            element_index_entry(
                safe_text(conduit.get("id")),
                "conduit",
                discipline="electrical",
                floor=conduit.get("floor"),
                catalog_item_id=conduit.get("catalog_item_id"),
                family_id=conduit.get("family_id"),
                sinapi_code=conduit.get("sinapi_code"),
            )
        )
    return index


def _compute_dimensioning(store: Dict[str, Any], project_id: str, revision_id: str) -> List[Dict[str, Any]]:
    points = store.get("points", [])
    conduits = store.get("conduits", [])
    point_map = {safe_text(item.get("id")): item for item in points}

    results: List[Dict[str, Any]] = []
    for circuit in store.get("circuits", []):
        circuit_id = safe_text(circuit.get("id"))
        declared_point_ids = {safe_text(item) for item in circuit.get("point_ids", []) if safe_text(item)}
        circuit_points = [
            point
            for point in points
            if safe_text(point.get("circuit_id")) == circuit_id or safe_text(point.get("id")) in declared_point_ids
        ]
        if not circuit_points and declared_point_ids:
            circuit_points = [point_map[item_id] for item_id in declared_point_ids if item_id in point_map]
        circuit_conduits = [item for item in conduits if safe_text(item.get("circuit_id")) == circuit_id]

        total_power = sum(safe_number(item.get("power_w"), 0.0) for item in circuit_points)
        demand_power = total_power * max(0.5, safe_number(circuit.get("demand_factor"), 0.85))
        voltage_v = max(12.0, safe_number(circuit.get("voltage_v"), 127.0))
        power_factor = max(0.6, safe_number(circuit.get("power_factor"), 0.92))
        current_a = demand_power / max(voltage_v * power_factor, 1.0)
        route_length_m = sum(distance3(item.get("start"), item.get("end")) for item in circuit_conduits)
        conductor_section_mm2 = next_nominal_size(current_a, CONDUCTOR_SECTIONS, factor=1.2)
        breaker_a = next_nominal_size(current_a, BREAKER_SIZES, factor=1.25)
        voltage_drop_pct = (
            2.0 * route_length_m * 0.0175 * max(current_a, 0.01) / max(conductor_section_mm2 * voltage_v, 1.0)
        ) * 100.0
        engineering_note = (
            "Circuito em faixa confortavel para quadro geral."
            if voltage_drop_pct <= 3.0 and current_a <= 16.0
            else "Circuito proximo do limite: revisar redistribuicao de cargas."
            if voltage_drop_pct <= 4.0 and current_a <= 20.0
            else "Circuito acima do envelope SAFE MODE: revisar disjuntor, bitola e distribuicao."
        )
        exposed_points = [item for item in circuit_points if safe_number(point3(item.get("position"))[2], 0.0) >= 2.6]
        nbr_messages = [
            "NBR 5410: revisar queda de tensao, bitola e disjuntor antes de publicar o quadro."
        ]
        if exposed_points:
            nbr_messages.append("NBR 5419: pontos expostos pedem revisao de SPDA e aterramento em MVP.")

        results.append(
            {
                "circuit_id": circuit_id,
                "project_id": project_id,
                "revision_id": revision_id,
                "discipline": "electrical",
                "panel_id": safe_text(circuit.get("panel_id"), "PANEL_MAIN"),
                "point_count": len(circuit_points),
                "connected_points": [safe_text(item.get("id")) for item in circuit_points],
                "route_length_m": round(route_length_m, 3),
                "installed_power_w": round(total_power, 3),
                "demand_power_w": round(demand_power, 3),
                "current_a": round(current_a, 3),
                "conductor_section_mm2": conductor_section_mm2,
                "cable_section_hint_mm2": conductor_section_mm2,
                "voltage_drop_pct": round(voltage_drop_pct, 3),
                "breaker_a": breaker_a,
                "breaker_hint_a": breaker_a,
                "protection_ok": voltage_drop_pct <= 4.0,
                "engineering_note": engineering_note,
                "nbr_messages": nbr_messages,
                "spda_scope": "review_exposed_points" if exposed_points else "standard_internal_scope",
                "updated_at": utc_now_iso(),
            }
        )

    return results


def _summary(store: Dict[str, Any], project_id: str, revision_id: str) -> Dict[str, Any]:
    materials = _materialize(store)
    architecture_ids = _architecture_ids(project_id, revision_id)
    structural_index = _structural_index(project_id, revision_id)
    last_dimensioning = store.get("last_dimensioning") if isinstance(store.get("last_dimensioning"), dict) else {}
    point_refs = [
        safe_text(item.get("architecture_element_id"))
        for item in [*store.get("points", []), *store.get("conduits", []), *store.get("circuits", [])]
        if safe_text(item.get("architecture_element_id"))
    ]
    return {
        "counts": {
            "circuits": len(store.get("circuits", [])),
            "points": len(store.get("points", [])),
            "conduits": len(store.get("conduits", [])),
        },
        "materials": materials,
        "auto_design_used": bool(last_dimensioning.get("auto_designed")),
        "linked_architecture_elements": sorted({item for item in point_refs if item in architecture_ids}),
        "architecture_reference_count": len({item for item in point_refs if item in architecture_ids}),
        "architecture_available_count": len(architecture_ids),
        "structural_dependency_count": len(structural_index),
        "dimensioning_runs": len(store.get("dimensioning_runs", [])),
        "project_language_summary": [
            str(item.get("engineering_note"))
            for item in store.get("dimensioning_runs", [])
            if isinstance(item, dict) and str(item.get("engineering_note") or "").strip()
        ][:6],
        "nbr_messages": [
            str(message)
            for item in store.get("dimensioning_runs", [])
            if isinstance(item, dict)
            for message in (item.get("nbr_messages") or [])
            if str(message).strip()
        ][:8],
        "spda_summary": {
            "status": "mvp_guidance",
            "requires_review": any(
                str(item.get("spda_scope")) == "review_exposed_points"
                for item in store.get("dimensioning_runs", [])
                if isinstance(item, dict)
            ),
        },
    }


def _snapshot(project_id: str, revision_id: str, store: Dict[str, Any]) -> Dict[str, Any]:
    next_store = dict(store)
    next_store["materials"] = _materialize(next_store)
    next_store["summary"] = _summary(next_store, project_id, revision_id)
    next_store["element_index"] = _rebuild_element_index(next_store)
    next_store["updated_at"] = utc_now_iso()
    save_discipline_store(project_id, revision_id, "electrical", next_store)
    return next_store


def get_electrical_snapshot(project_id: str, revision_id: str) -> Dict[str, Any]:
    return _snapshot(project_id, revision_id, _load(project_id, revision_id))


def upsert_electrical_circuit(project_id: str, revision_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    store = _load(project_id, revision_id)
    normalized = _normalize_circuit(payload)
    normalized["project_id"] = project_id
    normalized["revision_id"] = revision_id
    store["circuits"] = upsert_item(store.get("circuits", []), normalized)
    return _snapshot(project_id, revision_id, store)


def upsert_electrical_point(project_id: str, revision_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    store = _load(project_id, revision_id)
    normalized = _normalize_point(payload)
    normalized["project_id"] = project_id
    normalized["revision_id"] = revision_id
    store["points"] = upsert_item(store.get("points", []), normalized)
    return _snapshot(project_id, revision_id, store)


def upsert_electrical_conduit(project_id: str, revision_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    store = _load(project_id, revision_id)
    normalized = _normalize_conduit(payload)
    normalized["project_id"] = project_id
    normalized["revision_id"] = revision_id
    store["conduits"] = upsert_item(store.get("conduits", []), normalized)
    return _snapshot(project_id, revision_id, store)


def run_electrical_dimensioning(project_id: str, revision_id: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    store = _load(project_id, revision_id)
    if payload and isinstance(payload, dict) and payload.get("circuits"):
        for circuit in payload.get("circuits", []):
            if isinstance(circuit, dict):
                normalized = _normalize_circuit(circuit)
                normalized["project_id"] = project_id
                normalized["revision_id"] = revision_id
                store["circuits"] = upsert_item(store.get("circuits", []), normalized)

    auto_designed = False
    if not store.get("circuits") and store.get("points"):
        auto_circuits = _auto_design_circuits(store)
        if auto_circuits:
            auto_designed = True
            store["circuits"] = auto_circuits

    store["dimensioning_runs"] = _compute_dimensioning(store, project_id, revision_id)
    store["last_dimensioning"] = {
        "run_count": len(store["dimensioning_runs"]),
        "computed_at": utc_now_iso(),
        "auto_designed": auto_designed,
    }
    return _snapshot(project_id, revision_id, store)


def get_electrical_materials(project_id: str, revision_id: str) -> Dict[str, Any]:
    store = get_electrical_snapshot(project_id, revision_id)
    return {
        "project_id": project_id,
        "revision_id": revision_id,
        "discipline": "electrical",
        "materials": store.get("materials", {}),
        "summary": store.get("summary", {}),
    }
