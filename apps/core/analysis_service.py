from __future__ import annotations

from typing import Any, Dict, List

from apps.engines.common import distance3, point3, safe_number, safe_text
from apps.engines.electrical.service import _compute_dimensioning as compute_electrical_dimensioning
from apps.engines.electrical.service import get_electrical_snapshot
from apps.engines.hydraulic.service import get_hydraulic_snapshot
from apps.engines.interior.service import get_interior_snapshot
from apps.engines.structural.service import get_structural_snapshot
from apps.engines.rules import (
    evaluate_accessibility_rules_abnt,
    evaluate_electrical_rules,
    evaluate_electrical_rules_abnt,
    evaluate_hydraulic_rules,
    evaluate_hydraulic_rules_abnt,
    evaluate_structural_rules,
    evaluate_structural_rules_abnt,
)
from apps.engines.rules.common import (
    build_highlights,
    build_issue_groups,
    rule_result_to_issue,
    severity_counts,
    summarize_warnings,
)


OVERLOAD_CURRENT_WARNING_A = 16.0
OVERLOAD_CURRENT_ERROR_A = 20.0
STRUCTURAL_SUPPORT_TOLERANCE_M = 0.75


def _analysis_envelope(
    *,
    project_id: str,
    revision_id: str,
    discipline: str,
    metrics: Dict[str, Any],
    issues: List[Dict[str, Any]],
    updated_at: Any,
    **extra: Any,
) -> Dict[str, Any]:
    return {
        "project_id": project_id,
        "revision_id": revision_id,
        "discipline": discipline,
        "metrics": {
            **metrics,
            "issue_count": len(issues),
            "issue_group_count": len(build_issue_groups(issues)),
        },
        "warnings": summarize_warnings(issues),
        "highlighted_elements": build_highlights(issues),
        "issues": issues,
        "issue_groups": build_issue_groups(issues),
        "severity_counts": severity_counts(issues),
        "updated_at": updated_at,
        **extra,
    }


def get_electrical_analysis(project_id: str, revision_id: str) -> Dict[str, Any]:
    snapshot = get_electrical_snapshot(project_id, revision_id)
    dimensioning_runs = snapshot.get("dimensioning_runs", [])
    if not isinstance(dimensioning_runs, list) or not dimensioning_runs:
        dimensioning_runs = compute_electrical_dimensioning(snapshot, project_id, revision_id)

    circuit_loads: List[Dict[str, Any]] = []
    for run in dimensioning_runs:
        if not isinstance(run, dict):
            continue
        current_a = safe_number(run.get("current_a"), 0.0)
        voltage_drop_pct = safe_number(run.get("voltage_drop_pct"), 0.0)
        status = "normal"
        if current_a >= OVERLOAD_CURRENT_ERROR_A or voltage_drop_pct > 4.0:
            status = "error"
        elif current_a >= OVERLOAD_CURRENT_WARNING_A or voltage_drop_pct > 3.5:
            status = "warning"
        circuit_loads.append(
            {
                "circuit_id": safe_text(run.get("circuit_id")),
                "installed_power_w": safe_number(run.get("installed_power_w"), 0.0),
                "demand_power_w": safe_number(run.get("demand_power_w"), 0.0),
                "current_a": current_a,
                "voltage_drop_pct": voltage_drop_pct,
                "point_count": len([item for item in run.get("connected_points", []) if safe_text(item)]),
                "status": status,
            }
        )

    issues = evaluate_electrical_rules(snapshot, [item for item in dimensioning_runs if isinstance(item, dict)])
    issues.extend(
        rule_result_to_issue(
            rule,
            discipline="electrical",
            group="abnt_5410",
            label="ABNT eletrica",
            badge="abnt",
        )
        for rule in evaluate_electrical_rules_abnt(snapshot, [item for item in dimensioning_runs if isinstance(item, dict)])
    )
    return _analysis_envelope(
        project_id=project_id,
        revision_id=revision_id,
        discipline="electrical",
        metrics={
            "circuit_count": len(snapshot.get("circuits", [])),
            "point_count": len(snapshot.get("points", [])),
            "conduit_count": len(snapshot.get("conduits", [])),
            "installed_power_w": safe_number(snapshot.get("materials", {}).get("installed_power_w"), 0.0),
            "estimated_conductor_length_m": safe_number(
                snapshot.get("materials", {}).get("estimated_conductor_length_m"), 0.0
            ),
        },
        issues=issues,
        updated_at=snapshot.get("updated_at"),
        circuit_loads=circuit_loads,
        panel_material_list=snapshot.get("materials", {}).get("panel_material_list", []),
        spda_summary=snapshot.get("summary", {}).get("spda_summary", {}),
        auto_design_used=snapshot.get("summary", {}).get("auto_design_used", False),
    )


def get_hydraulic_analysis(project_id: str, revision_id: str) -> Dict[str, Any]:
    snapshot = get_hydraulic_snapshot(project_id, revision_id)
    networks = [item for item in snapshot.get("networks", []) if isinstance(item, dict)]

    network_summaries: List[Dict[str, Any]] = []
    fixture_count = 0
    total_flow = 0.0
    for network in networks:
        analysis = network.get("analysis", {}) if isinstance(network.get("analysis"), dict) else {}
        fixture_total = len(network.get("fixtures", []))
        fixture_count += fixture_total
        demand_lpm = safe_number(analysis.get("demand_lpm"), 0.0)
        total_flow += demand_lpm
        network_summaries.append(
            {
                "network_id": safe_text(network.get("id")),
                "fixture_count": fixture_total,
                "segment_count": len(network.get("segments", [])),
                "demand_lpm": demand_lpm,
                "available_pressure_m": safe_number(analysis.get("available_pressure_m"), 0.0),
                "required_pressure_m": safe_number(analysis.get("required_pressure_m"), 0.0),
                "status": "ok" if bool(analysis.get("pressure_ok", True)) else "error",
            }
        )

    issues = evaluate_hydraulic_rules(snapshot)
    issues.extend(
        rule_result_to_issue(
            rule,
            discipline="hydraulic",
            group="abnt_hydraulic",
            label="ABNT hidraulica",
            badge="abnt",
        )
        for rule in evaluate_hydraulic_rules_abnt(snapshot)
    )
    return _analysis_envelope(
        project_id=project_id,
        revision_id=revision_id,
        discipline="hydraulic",
        metrics={
            "network_count": len(networks),
            "fixture_count": fixture_count,
            "estimated_flow_lpm": round(total_flow, 3),
        },
        issues=issues,
        updated_at=snapshot.get("updated_at"),
        networks=network_summaries,
        network_type_counts=snapshot.get("summary", {}).get("network_type_counts", {}),
        design_messages=snapshot.get("summary", {}).get("design_messages", []),
    )


def _beam_supported(beam: Dict[str, Any], columns: List[Dict[str, Any]]) -> bool:
    start = point3(beam.get("start"))
    end = point3(beam.get("end"))
    start_supported = any(distance3(start, item.get("position")) <= STRUCTURAL_SUPPORT_TOLERANCE_M for item in columns)
    end_supported = any(distance3(end, item.get("position")) <= STRUCTURAL_SUPPORT_TOLERANCE_M for item in columns)
    return start_supported and end_supported


def _column_supported(column: Dict[str, Any], foundations: List[Dict[str, Any]]) -> bool:
    position = point3(column.get("position"))
    for foundation in foundations:
        foundation_position = point3(foundation.get("position"))
        dx = abs(position[0] - foundation_position[0])
        dy = abs(position[1] - foundation_position[1])
        width = safe_number(foundation.get("width_m"), 1.0) * 0.5
        depth = safe_number(foundation.get("depth_m"), 1.0) * 0.5
        if dx <= max(width, STRUCTURAL_SUPPORT_TOLERANCE_M) and dy <= max(depth, STRUCTURAL_SUPPORT_TOLERANCE_M):
            return True
    return False


def get_structural_analysis(project_id: str, revision_id: str) -> Dict[str, Any]:
    snapshot = get_structural_snapshot(project_id, revision_id)
    analyses = [item for item in snapshot.get("analyses", []) if isinstance(item, dict)]

    disconnected_beams = 0
    unsupported_columns = 0
    for analysis in analyses:
        columns = [item for item in analysis.get("columns", []) if isinstance(item, dict)]
        beams = [item for item in analysis.get("beams", []) if isinstance(item, dict)]
        foundations = [item for item in analysis.get("foundations", []) if isinstance(item, dict)]
        disconnected_beams += sum(0 if _beam_supported(beam, columns) else 1 for beam in beams)
        unsupported_columns += sum(0 if _column_supported(column, foundations) else 1 for column in columns)

    latest_analysis = analyses[-1] if analyses else {}
    latest_metrics = latest_analysis.get("analysis", {}) if isinstance(latest_analysis, dict) else {}
    issues = evaluate_structural_rules(snapshot)
    issues.extend(
        rule_result_to_issue(
            rule,
            discipline="structural",
            group="abnt_structural",
            label="ABNT estrutural",
            badge="abnt",
        )
        for rule in evaluate_structural_rules_abnt(snapshot)
    )
    return _analysis_envelope(
        project_id=project_id,
        revision_id=revision_id,
        discipline="structural",
        metrics={
            "analysis_count": len(analyses),
            "total_structural_volume_m3": safe_number(latest_metrics.get("total_structural_volume_m3"), 0.0),
            "total_load_kn": safe_number(latest_metrics.get("total_load_kn"), 0.0),
            "disconnected_beam_count": disconnected_beams,
            "unsupported_column_count": unsupported_columns,
        },
        issues=issues,
        updated_at=snapshot.get("updated_at"),
        load_path_summary=snapshot.get("summary", {}).get("load_path_summary"),
        pre_dimensioning=snapshot.get("summary", {}).get("pre_dimensioning", {}),
        design_notes=snapshot.get("summary", {}).get("design_notes", []),
    )


def get_interior_analysis(project_id: str, revision_id: str) -> Dict[str, Any]:
    snapshot = get_interior_snapshot(project_id, revision_id)
    layouts = [item for item in snapshot.get("layouts", []) if isinstance(item, dict)]
    latest_layout = layouts[-1] if layouts else {}
    latest_metrics = latest_layout.get("analysis", {}) if isinstance(latest_layout.get("analysis"), dict) else {}
    issues = [
        rule_result_to_issue(
            rule,
            discipline="interior",
            group="abnt_accessibility",
            label="ABNT acessibilidade",
            badge="accessibility",
        )
        for rule in evaluate_accessibility_rules_abnt(snapshot)
    ]
    return _analysis_envelope(
        project_id=project_id,
        revision_id=revision_id,
        discipline="interior",
        metrics={
            "layout_count": len(layouts),
            "occupied_area_m2": safe_number(latest_metrics.get("occupied_area_m2"), 0.0),
            "available_area_m2": safe_number(latest_metrics.get("available_area_m2"), 0.0),
            "circulation_clearance_m": safe_number(latest_metrics.get("circulation_clearance_m"), 0.0),
        },
        issues=issues,
        updated_at=snapshot.get("updated_at"),
        preset_story=snapshot.get("summary", {}).get("preset_story"),
        ergonomic_notes=snapshot.get("summary", {}).get("ergonomic_notes", []),
    )
