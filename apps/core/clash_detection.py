from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

from aurion_core.paths import ensure_dirs

from apps.engines.common import point3, safe_number, safe_text

from .clash_contracts import ClashRecord, CoordinationBounds, CoordinationState
from .project_model import get_project, utc_now_iso
from .review_state import assign_review, create_or_update_review_comment, get_review_summary
from .revisions import get_revision, get_revision_dir


SUPPORTED_CLASH_PAIRS: List[Tuple[str, str]] = [
    ("electrical", "structural"),
    ("hydraulic", "structural"),
    ("hydraulic", "electrical"),
    ("interior", "structural"),
]
STATUS_VALUES = {"open", "reviewed", "resolved", "ignored"}
SEVERITY_VALUES = {"low", "medium", "high"}
STRUCTURAL_TYPES = {"beam", "column", "foundation", "slab"}
LINEAR_TYPES = {"beam", "circuit", "conduit", "pipe"}


def _resolve_context(project_id: str, revision_id: str) -> Path:
    project = get_project(project_id)
    if not project:
        raise ValueError(f"Project {project_id} not found")

    revision = get_revision(project_id, revision_id)
    if not revision:
        raise ValueError(f"Revision {revision_id} not found for project {project_id}")

    return get_revision_dir(project_id, revision_id)


def coordination_dir(project_id: str, revision_id: str) -> Path:
    revision_dir = _resolve_context(project_id, revision_id)
    root = revision_dir / "coordination"
    ensure_dirs(root)
    return root


def coordination_state_path(project_id: str, revision_id: str) -> Path:
    return coordination_dir(project_id, revision_id) / "clashes.json"


def _empty_state(project_id: str, revision_id: str) -> CoordinationState:
    now = utc_now_iso()
    return CoordinationState(
        project_id=project_id,
        revision_id=revision_id,
        updated_at=now,
        last_run_at=None,
        clash_count=0,
        status_counts={status: 0 for status in sorted(STATUS_VALUES)},
        severity_counts={severity: 0 for severity in sorted(SEVERITY_VALUES)},
        discipline_counts={},
        snapshot_counts={},
        compared_pairs=[],
        warnings=[],
        clashes=[],
    )


def _recount_state(state: CoordinationState) -> CoordinationState:
    state.clash_count = len(state.clashes)
    state.status_counts = {status: 0 for status in sorted(STATUS_VALUES)}
    state.severity_counts = {severity: 0 for severity in sorted(SEVERITY_VALUES)}
    state.discipline_counts = {}
    for clash in state.clashes:
        state.status_counts[clash.status] = state.status_counts.get(clash.status, 0) + 1
        state.severity_counts[clash.severity] = state.severity_counts.get(clash.severity, 0) + 1
        state.discipline_counts[clash.source_discipline] = state.discipline_counts.get(clash.source_discipline, 0) + 1
        state.discipline_counts[clash.target_discipline] = state.discipline_counts.get(clash.target_discipline, 0) + 1
    return state


def load_coordination_state(project_id: str, revision_id: str) -> CoordinationState:
    path = coordination_state_path(project_id, revision_id)
    if not path.exists():
        return _empty_state(project_id, revision_id)

    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        state = CoordinationState(**payload)
    except Exception:
        state = _empty_state(project_id, revision_id)
    return _recount_state(state)


def save_coordination_state(state: CoordinationState) -> CoordinationState:
    state.updated_at = utc_now_iso()
    _recount_state(state)
    path = coordination_state_path(state.project_id, state.revision_id)
    path.write_text(state.model_dump_json(indent=2), encoding="utf-8")
    return state


def _discipline_snapshot_path(project_id: str, revision_id: str, discipline: str) -> Path:
    return get_revision_dir(project_id, revision_id) / "discipline_engines" / f"{safe_text(discipline).lower()}.json"


def _load_snapshot(project_id: str, revision_id: str, discipline: str) -> Dict[str, Any]:
    path = _discipline_snapshot_path(project_id, revision_id, discipline)
    if not path.exists():
        return {}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    return payload if isinstance(payload, dict) else {}


def _bounds_from_min_max(min_corner: Iterable[float], max_corner: Iterable[float]) -> CoordinationBounds:
    mins = [safe_number(value) for value in list(min_corner)[:3]]
    maxs = [safe_number(value) for value in list(max_corner)[:3]]
    size = [max(0.0, maxs[index] - mins[index]) for index in range(3)]
    center = [mins[index] + (size[index] * 0.5) for index in range(3)]
    volume = size[0] * size[1] * size[2]
    return CoordinationBounds(min=mins, max=maxs, center=center, size=size, volume=round(volume, 6))


def _box_bounds(center: Iterable[float], size: Iterable[float]) -> CoordinationBounds:
    origin = [safe_number(value) for value in list(center)[:3]]
    dims = [max(0.01, safe_number(value, 0.01)) for value in list(size)[:3]]
    mins = [origin[index] - (dims[index] * 0.5) for index in range(3)]
    maxs = [origin[index] + (dims[index] * 0.5) for index in range(3)]
    return _bounds_from_min_max(mins, maxs)


def _segment_bounds(start: Iterable[float], end: Iterable[float], width: float, height: Optional[float] = None) -> CoordinationBounds:
    a = point3(start)
    b = point3(end)
    thick = max(0.05, safe_number(width, 0.05))
    tall = max(0.05, safe_number(height, thick))
    mins = [
        min(a[0], b[0]) - (thick * 0.5),
        min(a[1], b[1]) - (thick * 0.5),
        min(a[2], b[2]) - (tall * 0.5),
    ]
    maxs = [
        max(a[0], b[0]) + (thick * 0.5),
        max(a[1], b[1]) + (thick * 0.5),
        max(a[2], b[2]) + (tall * 0.5),
    ]
    return _bounds_from_min_max(mins, maxs)


def _merge_bounds(bounds: Iterable[Optional[CoordinationBounds]]) -> Optional[CoordinationBounds]:
    normalized = [bound for bound in bounds if bound is not None]
    if not normalized:
        return None
    mins = [min(bound.min[index] for bound in normalized) for index in range(3)]
    maxs = [max(bound.max[index] for bound in normalized) for index in range(3)]
    return _bounds_from_min_max(mins, maxs)


def _overlap_bounds(source: CoordinationBounds, target: CoordinationBounds) -> Optional[CoordinationBounds]:
    mins = [max(source.min[index], target.min[index]) for index in range(3)]
    maxs = [min(source.max[index], target.max[index]) for index in range(3)]
    if any((maxs[index] - mins[index]) <= 0.01 for index in range(3)):
        return None
    overlap = _bounds_from_min_max(mins, maxs)
    if overlap.volume <= 0.0005:
        return None
    return overlap


def _clash_key(*parts: str) -> str:
    digest = hashlib.sha1("::".join(parts).encode("utf-8")).hexdigest()[:16]
    return f"clash_{digest}"


def _pair_key(source_discipline: str, target_discipline: str) -> str:
    return f"{safe_text(source_discipline).lower()}:{safe_text(target_discipline).lower()}"


def _severity_rank(severity: str) -> int:
    if severity == "high":
        return 0
    if severity == "medium":
        return 1
    return 2


def _sort_clashes(clashes: List[ClashRecord]) -> List[ClashRecord]:
    return sorted(
        clashes,
        key=lambda clash: (
            _severity_rank(clash.severity),
            clash.status != "open",
            clash.source_discipline,
            clash.target_discipline,
            clash.source_element_id,
            clash.target_element_id,
        ),
    )


def classify_clash_severity(
    *,
    source_type: str,
    target_type: str,
    overlap_volume: float,
    overlap_ratio: float,
) -> str:
    normalized_source = safe_text(source_type).lower()
    normalized_target = safe_text(target_type).lower()
    structural_involved = normalized_source in STRUCTURAL_TYPES or normalized_target in STRUCTURAL_TYPES
    mep_or_layout_involved = normalized_source not in STRUCTURAL_TYPES or normalized_target not in STRUCTURAL_TYPES

    if overlap_ratio >= 0.45 or overlap_volume >= 0.2:
        return "high"
    if (
        structural_involved
        and mep_or_layout_involved
        and (normalized_source in LINEAR_TYPES or normalized_target in LINEAR_TYPES)
        and (overlap_ratio >= 0.28 or overlap_volume >= 0.08)
    ):
        return "high"
    if overlap_ratio >= 0.2 or overlap_volume >= 0.05:
        return "medium"
    if structural_involved and mep_or_layout_involved and (overlap_ratio >= 0.12 or overlap_volume >= 0.02):
        return "medium"
    return "low"


def _default_message(clash: ClashRecord) -> str:
    return (
        f"{clash.source_discipline} {clash.source_element_type or 'element'} {clash.source_element_id} "
        f"intersects {clash.target_discipline} {clash.target_element_type or 'element'} {clash.target_element_id}"
    )


def _build_extracted_element(
    discipline: str,
    element_id: str,
    element_type: str,
    bounds: CoordinationBounds,
    *,
    floor: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    return {
        "discipline": safe_text(discipline).lower(),
        "id": safe_text(element_id),
        "type": safe_text(element_type, "generic").lower(),
        "floor": safe_text(floor) or None,
        "bounds": bounds,
        "metadata": dict(metadata or {}),
    }


def _extract_electrical(snapshot: Dict[str, Any]) -> List[Dict[str, Any]]:
    extracted: List[Dict[str, Any]] = []
    for circuit in snapshot.get("circuits", []):
        if not isinstance(circuit, dict):
            continue
        extracted.append(
            _build_extracted_element(
                "electrical",
                safe_text(circuit.get("id")),
                "circuit",
                _segment_bounds(circuit.get("path_start"), circuit.get("path_end"), 0.08, 0.08),
                floor=safe_text(circuit.get("floor")) or None,
                metadata={"panel_id": circuit.get("panel_id")},
            )
        )
    for point in snapshot.get("points", []):
        if not isinstance(point, dict):
            continue
        point_type = safe_text(point.get("point_type"), "electrical-point").lower()
        if point_type not in {"light", "outlet"}:
            point_type = "electrical-point"
        position = point3(point.get("position"))
        size = [0.35, 0.35, 0.08] if point_type == "light" else [0.16, 0.12, 0.16]
        extracted.append(
            _build_extracted_element(
                "electrical",
                safe_text(point.get("id")),
                point_type,
                _box_bounds(position, size),
                floor=safe_text(point.get("floor")) or None,
                metadata={"circuit_id": point.get("circuit_id")},
            )
        )
    for conduit in snapshot.get("conduits", []):
        if not isinstance(conduit, dict):
            continue
        diameter_m = max(0.05, safe_number(conduit.get("diameter_mm"), 25.0) / 1000.0)
        extracted.append(
            _build_extracted_element(
                "electrical",
                safe_text(conduit.get("id")),
                "conduit",
                _segment_bounds(conduit.get("start"), conduit.get("end"), diameter_m, diameter_m),
                floor=safe_text(conduit.get("floor")) or None,
                metadata={"circuit_id": conduit.get("circuit_id")},
            )
        )
    return [item for item in extracted if item["id"]]


def _extract_hydraulic(snapshot: Dict[str, Any]) -> List[Dict[str, Any]]:
    extracted: List[Dict[str, Any]] = []
    for network in snapshot.get("networks", []):
        if not isinstance(network, dict):
            continue
        network_id = safe_text(network.get("id"))
        floor = safe_text(network.get("floor")) or None
        for segment in network.get("segments", []):
            if not isinstance(segment, dict):
                continue
            diameter_m = max(0.05, safe_number(segment.get("diameter_mm"), 32.0) / 1000.0)
            extracted.append(
                _build_extracted_element(
                    "hydraulic",
                    safe_text(segment.get("id")),
                    "pipe",
                    _segment_bounds(segment.get("start"), segment.get("end"), diameter_m, diameter_m),
                    floor=floor,
                    metadata={"network_id": network_id},
                )
            )
        for reservoir in network.get("reservoirs", []):
            if not isinstance(reservoir, dict):
                continue
            position = point3(reservoir.get("position"))
            extracted.append(
                _build_extracted_element(
                    "hydraulic",
                    safe_text(reservoir.get("id")),
                    "reservoir",
                    _box_bounds([position[0], position[1], position[2] + 0.75], [1.2, 1.2, 1.5]),
                    floor=floor,
                    metadata={"network_id": network_id},
                )
            )
        for pump in network.get("pumps", []):
            if not isinstance(pump, dict):
                continue
            position = point3(pump.get("position"))
            extracted.append(
                _build_extracted_element(
                    "hydraulic",
                    safe_text(pump.get("id")),
                    "pump",
                    _box_bounds([position[0], position[1], position[2] + 0.2], [0.6, 0.6, 0.4]),
                    floor=floor,
                    metadata={"network_id": network_id},
                )
            )
        for fixture in network.get("fixtures", []):
            if not isinstance(fixture, dict):
                continue
            position = point3(fixture.get("position"))
            extracted.append(
                _build_extracted_element(
                    "hydraulic",
                    safe_text(fixture.get("id")),
                    "hydraulic-fixture",
                    _box_bounds([position[0], position[1], position[2] + 0.1], [0.16, 0.16, 0.2]),
                    floor=floor,
                    metadata={"network_id": network_id},
                )
            )
    return [item for item in extracted if item["id"]]


def _extract_structural(snapshot: Dict[str, Any]) -> List[Dict[str, Any]]:
    extracted: List[Dict[str, Any]] = []
    for analysis in snapshot.get("analyses", []):
        if not isinstance(analysis, dict):
            continue
        floor = safe_text(analysis.get("floor")) or None
        analysis_id = safe_text(analysis.get("id"))
        for column in analysis.get("columns", []):
            if not isinstance(column, dict):
                continue
            position = point3(column.get("position"))
            height = max(0.5, safe_number(column.get("height_m"), 3.0))
            extracted.append(
                _build_extracted_element(
                    "structural",
                    safe_text(column.get("id")),
                    "column",
                    _box_bounds(
                        [position[0], position[1], position[2] + (height * 0.5)],
                        [
                            max(0.12, safe_number(column.get("width_m"), 0.3)),
                            max(0.12, safe_number(column.get("depth_m"), 0.3)),
                            height,
                        ],
                    ),
                    floor=floor or safe_text(column.get("floor")) or None,
                    metadata={"analysis_id": analysis_id},
                )
            )
        for beam in analysis.get("beams", []):
            if not isinstance(beam, dict):
                continue
            extracted.append(
                _build_extracted_element(
                    "structural",
                    safe_text(beam.get("id")),
                    "beam",
                    _segment_bounds(
                        beam.get("start"),
                        beam.get("end"),
                        max(0.12, safe_number(beam.get("width_m"), 0.25)),
                        max(0.2, safe_number(beam.get("height_m"), 0.45)),
                    ),
                    floor=floor or safe_text(beam.get("floor")) or None,
                    metadata={"analysis_id": analysis_id},
                )
            )
        for foundation in analysis.get("foundations", []):
            if not isinstance(foundation, dict):
                continue
            position = point3(foundation.get("position"))
            height = max(0.2, safe_number(foundation.get("height_m"), 0.6))
            extracted.append(
                _build_extracted_element(
                    "structural",
                    safe_text(foundation.get("id")),
                    "foundation",
                    _box_bounds(
                        [position[0], position[1], position[2] + (height * 0.5)],
                        [
                            max(0.3, safe_number(foundation.get("width_m"), 1.2)),
                            max(0.3, safe_number(foundation.get("depth_m"), 1.2)),
                            height,
                        ],
                    ),
                    floor=floor or safe_text(foundation.get("floor")) or None,
                    metadata={"analysis_id": analysis_id},
                )
            )
    return [item for item in extracted if item["id"]]


def _extract_interior(snapshot: Dict[str, Any]) -> List[Dict[str, Any]]:
    extracted: List[Dict[str, Any]] = []
    for layout in snapshot.get("layouts", []):
        if not isinstance(layout, dict):
            continue
        layout_id = safe_text(layout.get("id"))
        for furniture in layout.get("furniture", []):
            if not isinstance(furniture, dict):
                continue
            dimensions = furniture.get("dimensions") if isinstance(furniture.get("dimensions"), list) else []
            size = [
                max(0.3, safe_number(dimensions[0] if len(dimensions) > 0 else 1.2, 1.2)),
                max(0.3, safe_number(dimensions[1] if len(dimensions) > 1 else 0.8, 0.8)),
                max(0.3, safe_number(dimensions[2] if len(dimensions) > 2 else 0.9, 0.9)),
            ]
            position = point3(furniture.get("position"))
            extracted.append(
                _build_extracted_element(
                    "interior",
                    safe_text(furniture.get("id")),
                    "furniture",
                    _box_bounds([position[0], position[1], position[2] + (size[2] * 0.5)], size),
                    metadata={"layout_id": layout_id, "space_id": layout.get("space_id")},
                )
            )
    return [item for item in extracted if item["id"]]


def _extract_elements(discipline: str, snapshot: Dict[str, Any]) -> List[Dict[str, Any]]:
    normalized = safe_text(discipline).lower()
    if normalized == "electrical":
        return _extract_electrical(snapshot)
    if normalized == "hydraulic":
        return _extract_hydraulic(snapshot)
    if normalized == "structural":
        return _extract_structural(snapshot)
    if normalized == "interior":
        return _extract_interior(snapshot)
    return []


def _normalized_bounds(value: Any) -> Optional[CoordinationBounds]:
    if value is None:
        return None
    if isinstance(value, CoordinationBounds):
        return value
    if isinstance(value, dict):
        try:
            return CoordinationBounds(**value)
        except Exception:
            return None
    return None


def _floor_matches(source_floor: Optional[str], target_floor: Optional[str]) -> bool:
    normalized_source = safe_text(source_floor)
    normalized_target = safe_text(target_floor)
    if normalized_source and normalized_target:
        return normalized_source == normalized_target
    return True


def _review_message(clash: ClashRecord) -> str:
    return (
        f"Coordination clash {clash.clash_id}: {clash.message}. "
        f"Severity {clash.severity}. Target {clash.target_element_id} ({clash.target_discipline})."
    )


def _find_review_payload(
    summary: Dict[str, Any],
    review_id: Optional[str],
    comment_id: Optional[str],
) -> Tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]]]:
    normalized_review_id = safe_text(review_id)
    normalized_comment_id = safe_text(comment_id)
    if not normalized_review_id:
        return None, None

    review = next(
        (item for item in summary.get("reviews", []) if safe_text(item.get("review_id")) == normalized_review_id),
        None,
    )
    if not review:
        return None, None
    if not normalized_comment_id:
        return review, None
    comment = next(
        (item for item in review.get("comments", []) if safe_text(item.get("comment_id")) == normalized_comment_id),
        None,
    )
    return review, comment


def _detect_pair_clashes(
    project_id: str,
    revision_id: str,
    *,
    source_discipline: str,
    target_discipline: str,
    source_elements: List[Dict[str, Any]],
    target_elements: List[Dict[str, Any]],
    previous_by_id: Dict[str, ClashRecord],
) -> List[ClashRecord]:
    clashes: List[ClashRecord] = []
    now = utc_now_iso()

    for source in source_elements:
        source_id = safe_text(source.get("id"))
        source_type = safe_text(source.get("type"), "generic")
        source_floor = safe_text(source.get("floor")) or None
        source_bounds = _normalized_bounds(source.get("bounds"))
        if not source_id or source_bounds is None:
            continue

        for target in target_elements:
            target_id = safe_text(target.get("id"))
            target_type = safe_text(target.get("type"), "generic")
            target_floor = safe_text(target.get("floor")) or None
            target_bounds = _normalized_bounds(target.get("bounds"))
            if not target_id or target_bounds is None:
                continue
            if not _floor_matches(source_floor, target_floor):
                continue

            overlap_bounds = _overlap_bounds(source_bounds, target_bounds)
            if overlap_bounds is None:
                continue

            overlap_volume = round(overlap_bounds.volume, 6)
            smallest_volume = max(min(source_bounds.volume, target_bounds.volume), 0.0001)
            overlap_ratio = round(min(1.0, overlap_volume / smallest_volume), 6)
            clash_id = _clash_key(
                project_id,
                revision_id,
                source_discipline,
                target_discipline,
                source_id,
                target_id,
            )
            previous = previous_by_id.get(clash_id)
            severity = classify_clash_severity(
                source_type=source_type,
                target_type=target_type,
                overlap_volume=overlap_volume,
                overlap_ratio=overlap_ratio,
            )

            clash = ClashRecord(
                clash_id=clash_id,
                project_id=project_id,
                revision_id=revision_id,
                source_discipline=source_discipline,
                target_discipline=target_discipline,
                source_element_id=source_id,
                target_element_id=target_id,
                source_element_type=source_type,
                target_element_type=target_type,
                source_floor=source_floor,
                target_floor=target_floor,
                severity=severity,
                status=previous.status if previous and previous.status in STATUS_VALUES else "open",
                message=_default_message(previous) if previous else "",
                detected_at=previous.detected_at if previous else now,
                updated_at=now,
                overlap_volume=overlap_volume,
                overlap_ratio=overlap_ratio,
                source_bounds=source_bounds,
                target_bounds=target_bounds,
                overlap_bounds=overlap_bounds,
                focus_bounds=_merge_bounds((source_bounds, target_bounds, overlap_bounds)),
                review_id=previous.review_id if previous else None,
                review_comment_id=previous.review_comment_id if previous else None,
                status_note=previous.status_note if previous else None,
                metadata={
                    **(dict(previous.metadata) if previous else {}),
                    "pair_key": _pair_key(source_discipline, target_discipline),
                    "source_metadata": dict(source.get("metadata") or {}),
                    "target_metadata": dict(target.get("metadata") or {}),
                },
            )
            clash.message = _default_message(clash)
            clashes.append(clash)

    return clashes


def run_coordination(project_id: str, revision_id: str, *, requested_by: Optional[str] = None) -> CoordinationState:
    previous = load_coordination_state(project_id, revision_id)
    previous_by_id = {clash.clash_id: clash for clash in previous.clashes}
    state = _empty_state(project_id, revision_id)
    state.last_run_at = utc_now_iso()

    extracted_by_discipline: Dict[str, List[Dict[str, Any]]] = {}
    unique_disciplines = sorted({discipline for pair in SUPPORTED_CLASH_PAIRS for discipline in pair})
    for discipline in unique_disciplines:
        snapshot_path = _discipline_snapshot_path(project_id, revision_id, discipline)
        snapshot = _load_snapshot(project_id, revision_id, discipline)
        extracted = _extract_elements(discipline, snapshot)
        extracted_by_discipline[discipline] = extracted
        state.snapshot_counts[discipline] = len(extracted)

        if not snapshot_path.exists():
            state.warnings.append(f"Snapshot ausente para {discipline} em {revision_id}.")
        elif not extracted:
            state.warnings.append(f"Snapshot sem proxies coordenaveis para {discipline} em {revision_id}.")

    if requested_by:
        state.warnings.append(f"Ultima execucao solicitada por {requested_by}.")

    detected: List[ClashRecord] = []
    for source_discipline, target_discipline in SUPPORTED_CLASH_PAIRS:
        state.compared_pairs.append(_pair_key(source_discipline, target_discipline))
        detected.extend(
            _detect_pair_clashes(
                project_id,
                revision_id,
                source_discipline=source_discipline,
                target_discipline=target_discipline,
                source_elements=extracted_by_discipline.get(source_discipline, []),
                target_elements=extracted_by_discipline.get(target_discipline, []),
                previous_by_id=previous_by_id,
            )
        )

    state.clashes = _sort_clashes(detected)
    return save_coordination_state(state)


def _find_clash(state: CoordinationState, clash_id: str) -> ClashRecord:
    normalized = safe_text(clash_id)
    clash = next((item for item in state.clashes if item.clash_id == normalized), None)
    if clash is None:
        raise ValueError(f"Clash {normalized} not found")
    return clash


def create_review_from_clash(
    project_id: str,
    revision_id: str,
    clash_id: str,
    *,
    author: str,
    author_name: Optional[str] = None,
    reviewer: Optional[str] = None,
    assigned_to: Optional[str] = None,
    message: Optional[str] = None,
) -> Dict[str, Any]:
    state = load_coordination_state(project_id, revision_id)
    clash = _find_clash(state, clash_id)
    now = utc_now_iso()

    existing_summary = get_review_summary(project_id)
    existing_review, existing_comment = _find_review_payload(
        existing_summary,
        clash.review_id,
        clash.review_comment_id,
    )
    if existing_review and existing_comment:
        clash.status = "reviewed"
        clash.updated_at = now
        save_coordination_state(state)
        return {
            "ok": True,
            "clash": clash.model_dump(),
            "coordination": state.model_dump(),
            "review": existing_review,
            "comment": existing_comment,
            "summary": existing_summary,
        }

    review_payload = create_or_update_review_comment(
        project_id,
        revision_id=revision_id,
        discipline="coordination",
        author=author,
        author_name=author_name,
        element_id=clash.source_element_id,
        assigned_to=assigned_to,
        reviewer=reviewer,
        message=message or _review_message(clash),
    )

    final_summary = review_payload["summary"]
    if assigned_to or reviewer:
        assignment_payload = assign_review(
            project_id,
            revision_id=revision_id,
            discipline="coordination",
            assigned_to=assigned_to,
            reviewer=reviewer,
            status="pending",
        )
        final_summary = assignment_payload["summary"]

    review_entry, comment_entry = _find_review_payload(
        final_summary,
        review_payload.get("review", {}).get("review_id"),
        review_payload.get("comment", {}).get("comment_id"),
    )

    clash.status = "reviewed"
    clash.updated_at = now
    clash.review_id = safe_text(review_entry.get("review_id") if review_entry else review_payload.get("review", {}).get("review_id")) or None
    clash.review_comment_id = safe_text(comment_entry.get("comment_id") if comment_entry else review_payload.get("comment", {}).get("comment_id")) or None
    save_coordination_state(state)
    return {
        "ok": True,
        "clash": clash.model_dump(),
        "coordination": state.model_dump(),
        "review": review_entry or review_payload.get("review"),
        "comment": comment_entry or review_payload.get("comment"),
        "summary": final_summary,
    }


def update_clash_status(
    project_id: str,
    revision_id: str,
    clash_id: str,
    *,
    status: str,
    actor: Optional[str] = None,
    actor_name: Optional[str] = None,
    message: Optional[str] = None,
) -> Dict[str, Any]:
    normalized_status = safe_text(status).lower()
    if normalized_status not in STATUS_VALUES:
        raise ValueError(f"Invalid clash status {normalized_status}")

    state = load_coordination_state(project_id, revision_id)
    clash = _find_clash(state, clash_id)
    now = utc_now_iso()
    clash.status = normalized_status
    clash.updated_at = now
    if message:
        clash.status_note = safe_text(message) or clash.status_note

    if actor or actor_name:
        metadata = dict(clash.metadata or {})
        metadata["last_status_actor"] = safe_text(actor) or metadata.get("last_status_actor")
        metadata["last_status_actor_name"] = safe_text(actor_name) or metadata.get("last_status_actor_name")
        metadata["last_status_at"] = now
        clash.metadata = metadata

    review_payload: Optional[Dict[str, Any]] = None
    if normalized_status == "resolved" and clash.review_comment_id:
        review_payload = create_or_update_review_comment(
            project_id,
            revision_id=revision_id,
            discipline="coordination",
            author=safe_text(actor, "coordination"),
            author_name=actor_name,
            action="resolve",
            comment_id=clash.review_comment_id,
            message=message or "Clash resolvido na coordenacao.",
        )

    save_coordination_state(state)
    return {
        "ok": True,
        "clash": clash.model_dump(),
        "coordination": state.model_dump(),
        "review": review_payload.get("review") if review_payload else None,
        "comment": review_payload.get("comment") if review_payload else None,
        "summary": review_payload.get("summary") if review_payload else None,
    }
