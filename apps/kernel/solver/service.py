from __future__ import annotations

from typing import Any, Dict, Iterable, List, Mapping, Sequence, Tuple

from apps.vesta.constraints.graph_solver import (
    Constraint,
    ConstraintError,
    ConstraintNode,
    ConstraintSolver,
    create_constraint,
)


RELATIONSHIP_ALIASES = {
    "parallel": "parallel",
    "perpendicular": "perpendicular",
    "aligned": "align",
    "align": "align",
    "alignment": "align",
    "equal": "equal_length",
    "equal_length": "equal_length",
    "fixed": "fixed_length",
    "fixed_length": "fixed_length",
    "lock": "lock",
    "locked": "lock",
    "offset": "offset",
    "coincident": "coincident",
    "join": "coincident",
    "horizontal": "horizontal",
    "vertical": "vertical",
}

CANONICAL_RELATIONSHIP_NAMES = {
    "parallel": "parallel",
    "perpendicular": "perpendicular",
    "align": "aligned",
    "equal_length": "equal",
    "fixed_length": "fixed",
    "lock": "lock",
    "offset": "offset",
    "coincident": "coincident",
    "horizontal": "fixed",
    "vertical": "fixed",
}

CONSTRAINT_PRIORITIES = {
    "fixed_length": 0,
    "horizontal": 0,
    "vertical": 0,
    "lock": 0,
    "align": 1,
    "coincident": 1,
    "offset": 1,
    "parallel": 2,
    "perpendicular": 2,
    "equal_length": 3,
}


def normalize_relationship_name(value: str) -> str:
    normalized = str(value or "").strip().lower()
    return RELATIONSHIP_ALIASES.get(normalized, normalized or "parallel")


def _normalized_constraint_params(relationship: str, params: Mapping[str, Any]) -> Dict[str, Any]:
    normalized = normalize_relationship_name(relationship)
    payload = dict(params)

    primary_id = str(
        payload.get("wall_id_1")
        or payload.get("element_id")
        or payload.get("source_id")
        or payload.get("from_id")
        or payload.get("anchor_id")
        or ""
    ).strip()
    secondary_id = str(
        payload.get("wall_id_2")
        or payload.get("reference_id")
        or payload.get("target_id")
        or payload.get("to_id")
        or ""
    ).strip()

    if normalized in {"parallel", "perpendicular", "align", "coincident", "equal_length"}:
        if not primary_id or not secondary_id:
            raise ValueError(
                f"Relationship '{normalized}' requires two wall ids via "
                "wall_id_1/wall_id_2 or element_id/reference_id"
            )
        return {"wall_id_1": primary_id, "wall_id_2": secondary_id}

    if normalized == "offset":
        if not primary_id or not secondary_id:
            raise ValueError(
                "Relationship 'offset' requires two wall ids via wall_id_1/wall_id_2"
            )
        distance = payload.get("distance")
        if distance is None:
            distance = payload.get("distance_m")
        if distance is None:
            distance = 0.3
        side = str(payload.get("side") or "left").strip().lower()
        return {
            "wall_id_1": primary_id,
            "wall_id_2": secondary_id,
            "distance": float(distance),
            "side": "right" if side == "right" else "left",
        }

    if normalized == "lock":
        wall_id = str(payload.get("wall_id") or payload.get("target_id") or primary_id).strip()
        if not wall_id:
            raise ValueError("Relationship 'lock' requires wall_id")
        missing = [key for key in ("x1", "y1", "x2", "y2") if key not in payload]
        if missing:
            raise ValueError(f"Relationship 'lock' requires captured coordinates: {', '.join(missing)}")
        return {
            "wall_id": wall_id,
            "x1": float(payload.get("x1")),
            "y1": float(payload.get("y1")),
            "x2": float(payload.get("x2")),
            "y2": float(payload.get("y2")),
        }

    if normalized in {"fixed_length", "horizontal", "vertical"}:
        wall_id = str(payload.get("wall_id") or payload.get("target_id") or primary_id).strip()
        if not wall_id:
            raise ValueError(f"Relationship '{normalized}' requires wall_id")
        normalized_payload: Dict[str, Any] = {"wall_id": wall_id}
        if normalized == "fixed_length":
            length = payload.get("length")
            if length is None:
                length = payload.get("length_m")
            if length is None:
                raise ValueError("Relationship 'fixed_length' requires length")
            normalized_payload["length"] = float(length)
        return normalized_payload

    return payload


def solver_constraint_from_payload(relationship: str, params: Mapping[str, Any]) -> Constraint:
    normalized = normalize_relationship_name(relationship)
    return create_constraint(normalized, **_normalized_constraint_params(normalized, params))


def _constraint_priority(constraint_type: str) -> int:
    return CONSTRAINT_PRIORITIES.get(normalize_relationship_name(constraint_type), 4)


def _constraint_sort_key(constraint: Constraint) -> Tuple[int, str, Tuple[str, ...], str]:
    affected = tuple(sorted(str(value) for value in constraint.get_affected_elements()))
    normalized_type = normalize_relationship_name(constraint.type)
    return (_constraint_priority(normalized_type), normalized_type, affected, str(constraint.id))


def _sorted_constraint_payloads(
    constraints: Iterable[Mapping[str, Any]],
) -> List[Tuple[str, Dict[str, Any]]]:
    entries: List[Tuple[str, Dict[str, Any]]] = []
    for constraint in constraints:
        constraint_type = str(constraint.get("type") or "")
        params = constraint.get("params") if isinstance(constraint.get("params"), Mapping) else {}
        normalized = normalize_relationship_name(constraint_type)
        entries.append((normalized, _normalized_constraint_params(normalized, params)))
    return sorted(
        entries,
        key=lambda item: (
            _constraint_priority(item[0]),
            item[0],
            tuple(sorted(str(value) for value in item[1].values())),
        ),
    )


def _build_solver(
    walls: Sequence[Mapping[str, Any]],
    constraints: Iterable[Mapping[str, Any]],
) -> ConstraintSolver:
    solver = ConstraintSolver()
    for wall in walls:
        wall_id = str(wall.get("id") or "").strip()
        if not wall_id:
            continue
        solver.add_node(
            wall_id,
            "wall",
            {
                "x1": float(wall.get("x1", 0.0)),
                "y1": float(wall.get("y1", 0.0)),
                "x2": float(wall.get("x2", 0.0)),
                "y2": float(wall.get("y2", 0.0)),
            },
        )
    for constraint_type, params in _sorted_constraint_payloads(constraints):
        solver.add_constraint(create_constraint(constraint_type, **params))
    return solver


def _clone_nodes(nodes: Mapping[str, ConstraintNode]) -> Dict[str, ConstraintNode]:
    return {
        node_id: ConstraintNode(node.element_id, node.element_type, dict(node.params))
        for node_id, node in nodes.items()
    }


def _node_signature(nodes: Mapping[str, ConstraintNode]) -> Tuple[Tuple[str, Tuple[Tuple[str, float], ...]], ...]:
    signature: List[Tuple[str, Tuple[Tuple[str, float], ...]]] = []
    for node_id, node in sorted(nodes.items()):
        params = tuple(
            (str(key), round(float(value), 6))
            for key, value in sorted(node.params.items())
            if isinstance(value, (int, float))
        )
        signature.append((node_id, params))
    return tuple(signature)


def _detect_constraint_conflicts(constraints: Sequence[Constraint]) -> List[Dict[str, Any]]:
    conflicts: List[Dict[str, Any]] = []
    wall_modes: Dict[str, Dict[str, List[str]]] = {}
    pair_modes: Dict[Tuple[str, str], Dict[str, List[str]]] = {}
    fixed_lengths: Dict[str, Dict[str, List[str]]] = {}

    for constraint in constraints:
        normalized = normalize_relationship_name(constraint.type)
        affected = [str(value) for value in constraint.get_affected_elements()]

        if normalized in {"horizontal", "vertical"} and affected:
            entry = wall_modes.setdefault(affected[0], {})
            entry.setdefault(normalized, []).append(constraint.id)

        if normalized == "fixed_length":
            wall_id = str(constraint.params.get("wall_id") or "")
            length_key = f"{float(constraint.params.get('length', 0.0)):.3f}"
            entry = fixed_lengths.setdefault(wall_id, {})
            entry.setdefault(length_key, []).append(constraint.id)

        if len(affected) > 1:
            pair_key = tuple(sorted(affected[:2]))
            entry = pair_modes.setdefault(pair_key, {})
            entry.setdefault(normalized, []).append(constraint.id)

    for wall_id, modes in wall_modes.items():
        if "horizontal" in modes and "vertical" in modes:
            conflicts.append(
                {
                    "kind": "orientation_conflict",
                    "elements": [wall_id],
                    "constraint_ids": [*modes["horizontal"], *modes["vertical"]],
                    "message": f"{wall_id} nao pode ser horizontal e vertical ao mesmo tempo.",
                }
            )

    for wall_id, length_groups in fixed_lengths.items():
        if len(length_groups) > 1:
            conflicts.append(
                {
                    "kind": "fixed_length_conflict",
                    "elements": [wall_id],
                    "constraint_ids": [constraint_id for ids in length_groups.values() for constraint_id in ids],
                    "message": f"{wall_id} recebeu comprimentos fixos conflitantes: {', '.join(sorted(length_groups))}.",
                }
            )

    for pair_key, modes in pair_modes.items():
        if "parallel" in modes and "perpendicular" in modes:
            conflicts.append(
                {
                    "kind": "pair_orientation_conflict",
                    "elements": list(pair_key),
                    "constraint_ids": [*modes["parallel"], *modes["perpendicular"]],
                    "message": f"{pair_key[0]} e {pair_key[1]} nao podem ser paralelos e perpendiculares ao mesmo tempo.",
                }
            )
        if "align" in modes and "perpendicular" in modes:
            conflicts.append(
                {
                    "kind": "alignment_conflict",
                    "elements": list(pair_key),
                    "constraint_ids": [*modes["align"], *modes["perpendicular"]],
                    "message": f"{pair_key[0]} e {pair_key[1]} nao podem manter alinhamento e perpendicularidade simultaneamente.",
                }
            )

    return conflicts


def _build_resolution_suggestions(
    conflicts: Sequence[Mapping[str, Any]],
    unsatisfied_constraints: Sequence[Mapping[str, Any]],
    over_constrained: Sequence[str],
    oscillation_detected: bool,
) -> List[Dict[str, Any]]:
    suggestions: List[Dict[str, Any]] = []

    for conflict in conflicts:
        conflict_ids = [str(value) for value in conflict.get("constraint_ids", []) if str(value)]
        suggestions.append(
            {
                "scope": "conflict",
                "message": str(conflict.get("message") or "Revise constraints conflitantes."),
                "preferred_action": "review_or_remove_lower_priority_constraint",
                "constraint_ids": conflict_ids,
            }
        )

    if over_constrained:
        suggestions.append(
            {
                "scope": "over_constrained",
                "message": f"Elementos com excesso de constraints: {', '.join(over_constrained)}.",
                "preferred_action": "reduce_constraint_density",
                "elements": list(over_constrained),
            }
        )

    if unsatisfied_constraints:
        suggestions.append(
            {
                "scope": "unsatisfied",
                "message": "Nem todas as constraints chegaram a um estado valido no loop deterministico.",
                "preferred_action": "apply_fixed_or_alignment_before_secondary_constraints",
                "constraint_ids": [str(item.get("id") or "") for item in unsatisfied_constraints if str(item.get("id") or "")],
            }
        )

    if oscillation_detected:
        suggestions.append(
            {
                "scope": "oscillation",
                "message": "O solver detectou repeticao de estados durante a propagacao.",
                "preferred_action": "keep_high_priority_constraints_and_reapply_secondary_constraints",
                "constraint_ids": [],
            }
        )

    return suggestions


def _wall_points(node: ConstraintNode) -> Dict[str, Dict[str, float]] | None:
    if node.element_type != "wall":
        return None
    x1, y1, x2, y2 = node.get_wall_params()
    return {
        "start": {"x": x1, "y": y1},
        "end": {"x": x2, "y": y2},
        "mid": {"x": (x1 + x2) * 0.5, "y": (y1 + y2) * 0.5},
    }


def _constraint_visualization(
    constraint: Constraint,
    nodes: Mapping[str, ConstraintNode],
) -> Dict[str, Any]:
    affected = [str(value) for value in constraint.get_affected_elements()]
    anchors: List[Dict[str, Any]] = []
    lines: List[Dict[str, Any]] = []
    normalized = normalize_relationship_name(constraint.type)

    wall_points = [_wall_points(nodes[element_id]) for element_id in affected if element_id in nodes]
    wall_points = [item for item in wall_points if item]

    if len(wall_points) == 1:
        start = wall_points[0]["start"]
        end = wall_points[0]["end"]
        anchors.extend(
            [
                {"constraint_id": constraint.id, "element_id": affected[0], "role": "start", **start},
                {"constraint_id": constraint.id, "element_id": affected[0], "role": "end", **end},
            ]
        )
        lines.append(
            {
                "constraint_id": constraint.id,
                "type": normalized,
                "x1": start["x"],
                "y1": start["y"],
                "x2": end["x"],
                "y2": end["y"],
            }
        )
    elif len(wall_points) >= 2:
        primary = wall_points[0]
        secondary = wall_points[1]
        if normalized == "coincident":
            start = primary["end"]
            end = secondary["start"]
        else:
            start = primary["mid"]
            end = secondary["mid"]
        anchors.extend(
            [
                {"constraint_id": constraint.id, "element_id": affected[0], "role": "primary", **start},
                {"constraint_id": constraint.id, "element_id": affected[1], "role": "secondary", **end},
            ]
        )
        lines.append(
            {
                "constraint_id": constraint.id,
                "type": normalized,
                "x1": start["x"],
                "y1": start["y"],
                "x2": end["x"],
                "y2": end["y"],
            }
        )

    return {
        "constraint_id": constraint.id,
        "type": normalized,
        "anchors": anchors,
        "lines": lines,
        "affected_elements": affected,
    }


def _deterministic_solve(
    solver: ConstraintSolver,
) -> Tuple[Dict[str, ConstraintNode], Sequence[Constraint], bool, int]:
    ordered_constraints = sorted(solver.graph.constraints, key=_constraint_sort_key)
    current_nodes = _clone_nodes(solver.graph.nodes)
    seen_signatures = set()
    oscillation_detected = False
    iterations = 0

    if not ordered_constraints:
        return current_nodes, ordered_constraints, oscillation_detected, iterations

    max_iterations = max(4, len(ordered_constraints) * 6)
    tolerance = min(solver.tolerance, 0.001)

    for iteration in range(max_iterations):
        iterations = iteration + 1
        signature_before = _node_signature(current_nodes)
        if signature_before in seen_signatures:
            oscillation_detected = True
            break
        seen_signatures.add(signature_before)

        changed = False
        for constraint in ordered_constraints:
            if constraint.is_satisfied(current_nodes, tolerance):
                continue
            try:
                candidate_nodes = constraint.apply(current_nodes)
            except Exception as exc:  # pragma: no cover - defensive guard
                raise ConstraintError(f"Constraint {constraint.id} failed during solve: {str(exc)}") from exc

            if _node_signature(candidate_nodes) != _node_signature(current_nodes):
                current_nodes = candidate_nodes
                changed = True

        signature_after = _node_signature(current_nodes)
        if not changed or signature_after == signature_before:
            break

    return current_nodes, ordered_constraints, oscillation_detected, iterations


def solve_constraint_network(
    walls: Sequence[Mapping[str, Any]],
    constraints: Iterable[Mapping[str, Any]],
    *,
    active_view: Mapping[str, Any] | None = None,
    strict: bool = False,
) -> Dict[str, Any]:
    solver = _build_solver(walls, constraints)
    validation_error: str | None = None
    try:
        solver.graph.validate_constraints()
    except ConstraintError as exc:
        validation_error = str(exc)

    over_constrained = solver.graph.detect_over_constraints()
    current_nodes, ordered_constraints, oscillation_detected, iterations = _deterministic_solve(solver)
    conflicts = _detect_constraint_conflicts(ordered_constraints)
    if validation_error:
        conflicts.append(
            {
                "kind": "validation_conflict",
                "elements": [],
                "constraint_ids": [],
                "message": validation_error,
            }
        )

    satisfaction = {
        constraint.id: constraint.is_satisfied(current_nodes, solver.tolerance)
        for constraint in ordered_constraints
    }

    dependency_graph: Dict[str, Dict[str, Any]] = {}
    dependency_edges: List[Dict[str, Any]] = []
    for node_id, node in solver.graph.nodes.items():
        constraint_ids = sorted(constraint.id for constraint in node.constraints)
        dependency_graph[node_id] = {
            "element_id": node.element_id,
            "element_type": node.element_type,
            "constraints": constraint_ids,
            "dependencies": sorted(node.dependencies),
            "dependents": sorted(node.dependents),
        }
        for dependent in sorted(node.dependents):
            dependency_edges.append(
                {
                    "source": node.element_id,
                    "target": dependent,
                }
            )

    relationships: List[Dict[str, Any]] = []
    visualization_lines: List[Dict[str, Any]] = []
    visualization_anchors: List[Dict[str, Any]] = []
    constraint_visualization: List[Dict[str, Any]] = []

    for order, constraint in enumerate(ordered_constraints, start=1):
        normalized_type = normalize_relationship_name(constraint.type)
        visual = _constraint_visualization(constraint, current_nodes)
        constraint_visualization.append(visual)
        visualization_lines.extend(visual["lines"])
        visualization_anchors.extend(visual["anchors"])
        relationships.append(
            {
                "id": constraint.id,
                "type": CANONICAL_RELATIONSHIP_NAMES.get(normalized_type, normalized_type),
                "raw_type": normalized_type,
                "params": dict(constraint.params),
                "affected_elements": list(constraint.get_affected_elements()),
                "satisfied": bool(satisfaction.get(constraint.id, False)),
                "priority": _constraint_priority(normalized_type),
                "solve_order": order,
            }
        )

    unsatisfied_constraints = [item for item in relationships if not item["satisfied"]]
    suggested_resolution = _build_resolution_suggestions(
        conflicts,
        unsatisfied_constraints,
        over_constrained,
        oscillation_detected,
    )

    if strict and (conflicts or over_constrained or unsatisfied_constraints or oscillation_detected):
        headline: List[str] = []
        if conflicts:
            headline.append(f"{len(conflicts)} conflito(s)")
        if over_constrained:
            headline.append(f"{len(over_constrained)} elemento(s) over-constrained")
        if unsatisfied_constraints:
            headline.append(f"{len(unsatisfied_constraints)} constraint(s) nao satisfeitas")
        if oscillation_detected:
            headline.append("oscilacao detectada")
        raise ConstraintError("Deterministic solver failed: " + ", ".join(headline))

    return {
        "ok": True,
        "relationship_count": len(relationships),
        "relationships": relationships,
        "all_satisfied": not unsatisfied_constraints,
        "dependency_graph": dependency_graph,
        "over_constrained": list(over_constrained),
        "conflicts": conflicts,
        "unsatisfied_constraints": unsatisfied_constraints,
        "suggested_resolution": suggested_resolution,
        "constraint_visualization": constraint_visualization,
        "visualization": {
            "lines": visualization_lines,
            "anchors": visualization_anchors,
            "dependency_edges": dependency_edges,
        },
        "active_view": dict(active_view or {}),
        "node_count": len(dependency_graph),
        "solve_order": [item["id"] for item in relationships],
        "solve_iterations": iterations,
        "deterministic": True,
        "oscillation_detected": oscillation_detected,
        "resolved_nodes": {
            node_id: dict(node.params)
            for node_id, node in current_nodes.items()
        },
    }


def build_solver_state(
    walls: Sequence[Mapping[str, Any]],
    constraints: Iterable[Mapping[str, Any]],
    *,
    active_view: Mapping[str, Any] | None = None,
) -> Dict[str, Any]:
    return solve_constraint_network(walls, constraints, active_view=active_view, strict=False)
