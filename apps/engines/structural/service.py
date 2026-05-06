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
    point3,
    safe_number,
    safe_text,
    upsert_item,
)
from apps.saturno.mapping_engine import bind_unified_cost_fields


CONCRETE_DENSITY_KN_M3 = 25.0


def _section_cm(width_m: float, height_m: float) -> str:
    return f"{int(round(width_m * 100.0))}x{int(round(height_m * 100.0))} cm"


def _foundation_label(kind: str, width_m: float, depth_m: float, height_m: float) -> str:
    family = "sapata isolada" if "isolated" in kind else "sapata corrida" if "strip" in kind else kind.replace("_", " ")
    return f"{family} {_section_cm(width_m, depth_m)} x {int(round(height_m * 100.0))} cm"


def _default_store(project_id: str, revision_id: str) -> Dict[str, Any]:
    return {
        "project_id": project_id,
        "revision_id": revision_id,
        "discipline": "structural",
        "updated_at": utc_now_iso(),
        "analyses": [],
        "summary": {},
        "element_index": [],
    }


def _load(project_id: str, revision_id: str) -> Dict[str, Any]:
    return load_discipline_store(project_id, revision_id, "structural", _default_store(project_id, revision_id))


def _electrical_reference_count(project_id: str, revision_id: str) -> int:
    path = get_revision_dir(project_id, revision_id) / "discipline_engines" / "electrical.json"
    if not path.exists():
        return 0
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return 0
    return len(payload.get("element_index", [])) if isinstance(payload.get("element_index"), list) else 0


def _normalize_column(payload: Dict[str, Any], index: int) -> Dict[str, Any]:
    position = point3(
        payload.get("position"),
        (safe_number(payload.get("x_m"), 0.0), safe_number(payload.get("y_m"), 0.0), safe_number(payload.get("z_m"), 0.0)),
    )
    normalized = {
        "id": safe_text(payload.get("id"), f"COL_{index + 1:03d}"),
        "position": position,
        "width_m": max(0.12, safe_number(payload.get("width_m"), 0.3)),
        "depth_m": max(0.12, safe_number(payload.get("depth_m"), 0.3)),
        "height_m": max(0.5, safe_number(payload.get("height_m"), 3.0)),
        "floor": safe_text(payload.get("floor") or payload.get("level_id"), "L1"),
        "section_preset": safe_text(payload.get("section_preset"), f"Pilar {_section_cm(max(0.12, safe_number(payload.get('width_m'), 0.3)), max(0.12, safe_number(payload.get('depth_m'), 0.3)))}"),
        "catalog": catalog_reference(payload),
        "ifc": ifc_reference(payload),
    }
    return apply_unified_element_contract(
        bind_unified_cost_fields({**normalized, "category": "column", "type": "column"}),
        element_id=normalized["id"],
        discipline="structural",
    )


def _normalize_beam(payload: Dict[str, Any], index: int) -> Dict[str, Any]:
    normalized = {
        "id": safe_text(payload.get("id"), f"BEAM_{index + 1:03d}"),
        "start": point3(payload.get("start"), (0.0, 0.0, 3.0)),
        "end": point3(payload.get("end"), (4.0, 0.0, 3.0)),
        "width_m": max(0.12, safe_number(payload.get("width_m"), 0.25)),
        "height_m": max(0.2, safe_number(payload.get("height_m"), 0.45)),
        "floor": safe_text(payload.get("floor") or payload.get("level_id"), "L1"),
        "section_preset": safe_text(payload.get("section_preset"), f"Viga {_section_cm(max(0.12, safe_number(payload.get('width_m'), 0.25)), max(0.2, safe_number(payload.get('height_m'), 0.45)))}"),
        "catalog": catalog_reference(payload),
        "ifc": ifc_reference(payload),
    }
    return apply_unified_element_contract(
        bind_unified_cost_fields({**normalized, "category": "beam", "type": "beam"}),
        element_id=normalized["id"],
        discipline="structural",
    )


def _normalize_foundation(payload: Dict[str, Any], index: int) -> Dict[str, Any]:
    width_m = max(0.3, safe_number(payload.get("width_m"), 1.0))
    depth_m = max(0.3, safe_number(payload.get("depth_m"), 1.0))
    height_m = max(0.2, safe_number(payload.get("height_m"), 0.6))
    kind = safe_text(payload.get("kind"), "isolated_footing")
    position = point3(
        payload.get("position"),
        (safe_number(payload.get("x_m"), 0.0), safe_number(payload.get("y_m"), 0.0), safe_number(payload.get("z_m"), -0.6)),
    )
    normalized = {
        "id": safe_text(payload.get("id"), f"FND_{index + 1:03d}"),
        "position": position,
        "width_m": width_m,
        "depth_m": depth_m,
        "height_m": height_m,
        "kind": kind,
        "foundation_preset": safe_text(payload.get("foundation_preset"), _foundation_label(kind, width_m, depth_m, height_m)),
        "catalog": catalog_reference(payload),
        "ifc": ifc_reference(payload),
    }
    return apply_unified_element_contract(
        bind_unified_cost_fields({**normalized, "category": "foundation", "type": "foundation"}),
        element_id=normalized["id"],
        discipline="structural",
    )


def _volume_column(item: Dict[str, Any]) -> float:
    return safe_number(item.get("width_m"), 0.0) * safe_number(item.get("depth_m"), 0.0) * safe_number(item.get("height_m"), 0.0)


def _volume_beam(item: Dict[str, Any]) -> float:
    return safe_number(item.get("width_m"), 0.0) * safe_number(item.get("height_m"), 0.0) * distance3(item.get("start"), item.get("end"))


def _volume_foundation(item: Dict[str, Any]) -> float:
    return safe_number(item.get("width_m"), 0.0) * safe_number(item.get("depth_m"), 0.0) * safe_number(item.get("height_m"), 0.0)


def _analyze(payload: Dict[str, Any]) -> Dict[str, Any]:
    columns = payload.get("columns", [])
    beams = payload.get("beams", [])
    foundations = payload.get("foundations", [])
    live_load_kn_m2 = max(1.5, safe_number(payload.get("live_load_kn_m2"), 2.0))
    tributary_area_m2 = max(10.0, safe_number(payload.get("tributary_area_m2"), 48.0))

    column_volume = sum(_volume_column(item) for item in columns)
    beam_volume = sum(_volume_beam(item) for item in beams)
    foundation_volume = sum(_volume_foundation(item) for item in foundations)
    total_volume = column_volume + beam_volume + foundation_volume
    dead_load_kn = total_volume * CONCRETE_DENSITY_KN_M3
    live_load_kn = live_load_kn_m2 * tributary_area_m2
    total_load_kn = dead_load_kn + live_load_kn
    column_demand_kn = total_load_kn / max(len(columns), 1)
    beam_line_load_kn_m = total_load_kn / max(sum(max(distance3(item.get("start"), item.get("end")), 0.1) for item in beams), 1.0)
    beam_sections = sorted({safe_text(item.get("section_preset")) for item in beams if safe_text(item.get("section_preset"))})
    column_sections = sorted({safe_text(item.get("section_preset")) for item in columns if safe_text(item.get("section_preset"))})
    foundation_presets = sorted({safe_text(item.get("foundation_preset")) for item in foundations if safe_text(item.get("foundation_preset"))})
    load_path_summary = (
        "lajes/cargas -> vigas -> pilares -> fundacoes"
        if columns and beams and foundations
        else "quadro incompleto para explicar o caminho completo das cargas"
    )
    design_notes: List[str] = []
    if not foundations:
        design_notes.append("Estrutura sem fundacoes associadas: validar estrategia de apoio antes de publicar.")
    if beam_line_load_kn_m > 35.0:
        design_notes.append("Carga linear elevada nas vigas: considerar subir altura util ou revisar vao.")
    if column_demand_kn > 400.0:
        design_notes.append("Esforco axial medio alto nos pilares: avaliar secao e redistribuicao estrutural.")
    if not design_notes:
        design_notes.append("Envelope estrutural coerente para demonstracao SAFE MODE.")
    nbr_6118_messages = [
        "Verificar continuidade entre vigas, pilares e fundacoes antes da publicacao."
        if columns and beams and foundations
        else "Faltam elementos para uma leitura completa do caminho de cargas segundo a linguagem de pre-dimensionamento."
    ]
    if beam_line_load_kn_m > 35.0:
        nbr_6118_messages.append("Aumentar altura util da viga ou revisar vao para reduzir solicitacao linear.")
    if column_demand_kn > 400.0:
        nbr_6118_messages.append("Reavaliar secao do pilar e fundacao de apoio para manter narrativa estrutural coerente.")

    return {
        "total_structural_volume_m3": round(total_volume, 3),
        "dead_load_kn": round(dead_load_kn, 3),
        "live_load_kn": round(live_load_kn, 3),
        "total_load_kn": round(total_load_kn, 3),
        "column_axial_demand_kn": round(column_demand_kn, 3),
        "beam_distributed_load_kn_m": round(beam_line_load_kn_m, 3),
        "distribution_ok": len(columns) > 0 and len(beams) > 0,
        "load_path_summary": load_path_summary,
        "beam_section_presets": beam_sections,
        "column_section_presets": column_sections,
        "foundation_presets": foundation_presets,
        "pre_dimensioning": {
            "beam_hint": beam_sections[0] if beam_sections else "Viga 20x45 cm",
            "column_hint": column_sections[0] if column_sections else "Pilar 25x25 cm",
            "foundation_hint": foundation_presets[0] if foundation_presets else "Sapata isolada 120x120 x 55 cm",
        },
        "design_notes": design_notes,
        "nbr_6118_messages": nbr_6118_messages,
    }


def _normalize_analysis(payload: Dict[str, Any]) -> Dict[str, Any]:
    columns = [_normalize_column(item, index) for index, item in enumerate(payload.get("columns") or []) if isinstance(item, dict)]
    beams = [_normalize_beam(item, index) for index, item in enumerate(payload.get("beams") or []) if isinstance(item, dict)]
    foundations = [_normalize_foundation(item, index) for index, item in enumerate(payload.get("foundations") or []) if isinstance(item, dict)]
    return {
        "id": safe_text(payload.get("id"), make_id("STR")),
        "project_id": safe_text(payload.get("project_id")),
        "revision_id": safe_text(payload.get("revision_id")),
        "discipline": "structural",
        "floor": safe_text(payload.get("floor") or payload.get("level_id"), "L1"),
        "columns": columns,
        "beams": beams,
        "foundations": foundations,
        "affected_element_ids": [safe_text(item) for item in payload.get("affected_element_ids", []) if safe_text(item)],
        "analysis": _analyze(
            {
                "columns": columns,
                "beams": beams,
                "foundations": foundations,
                "live_load_kn_m2": payload.get("live_load_kn_m2"),
                "tributary_area_m2": payload.get("tributary_area_m2"),
            }
        ),
        "updated_at": utc_now_iso(),
    }


def _summary(store: Dict[str, Any], project_id: str, revision_id: str) -> Dict[str, Any]:
    analyses = store.get("analyses", [])
    latest = analyses[-1] if analyses else {}
    analysis = latest.get("analysis", {}) if isinstance(latest, dict) else {}
    return {
        "count": len(analyses),
        "latest_analysis_id": latest.get("id"),
        "total_structural_volume_m3": analysis.get("total_structural_volume_m3", 0.0),
        "total_load_kn": analysis.get("total_load_kn", 0.0),
        "column_axial_demand_kn": analysis.get("column_axial_demand_kn", 0.0),
        "beam_distributed_load_kn_m": analysis.get("beam_distributed_load_kn_m", 0.0),
        "load_path_summary": analysis.get("load_path_summary"),
        "pre_dimensioning": analysis.get("pre_dimensioning") or {},
        "design_notes": analysis.get("design_notes") or [],
        "nbr_6118_messages": analysis.get("nbr_6118_messages") or [],
        "electrical_impact_count": _electrical_reference_count(project_id, revision_id),
    }


def _element_index(store: Dict[str, Any]) -> List[Dict[str, Any]]:
    entries: List[Dict[str, Any]] = []
    for analysis in store.get("analyses", []):
        analysis_id = safe_text(analysis.get("id"))
        for column in analysis.get("columns", []):
            entries.append(
                element_index_entry(
                    safe_text(column.get("id")),
                    "column",
                    analysis_id=analysis_id,
                    discipline="structural",
                    catalog_item_id=column.get("catalog_item_id"),
                    family_id=column.get("family_id"),
                    sinapi_code=column.get("sinapi_code"),
                )
            )
        for beam in analysis.get("beams", []):
            entries.append(
                element_index_entry(
                    safe_text(beam.get("id")),
                    "beam",
                    analysis_id=analysis_id,
                    discipline="structural",
                    catalog_item_id=beam.get("catalog_item_id"),
                    family_id=beam.get("family_id"),
                    sinapi_code=beam.get("sinapi_code"),
                )
            )
        for foundation in analysis.get("foundations", []):
            entries.append(
                element_index_entry(
                    safe_text(foundation.get("id")),
                    "slab",
                    analysis_id=analysis_id,
                    discipline="structural",
                    catalog_item_id=foundation.get("catalog_item_id"),
                    family_id=foundation.get("family_id"),
                    sinapi_code=foundation.get("sinapi_code"),
                )
            )
    return entries


def _snapshot(project_id: str, revision_id: str, store: Dict[str, Any]) -> Dict[str, Any]:
    next_store = dict(store)
    next_store["summary"] = _summary(next_store, project_id, revision_id)
    next_store["element_index"] = _element_index(next_store)
    next_store["updated_at"] = utc_now_iso()
    save_discipline_store(project_id, revision_id, "structural", next_store)
    return next_store


def get_structural_snapshot(project_id: str, revision_id: str) -> Dict[str, Any]:
    return _snapshot(project_id, revision_id, _load(project_id, revision_id))


def upsert_structural_analysis(project_id: str, revision_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    store = _load(project_id, revision_id)
    analysis = _normalize_analysis(payload)
    analysis["project_id"] = project_id
    analysis["revision_id"] = revision_id
    store["analyses"] = upsert_item(store.get("analyses", []), analysis)
    return _snapshot(project_id, revision_id, store)
