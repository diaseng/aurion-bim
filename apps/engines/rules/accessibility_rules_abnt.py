from __future__ import annotations

from typing import Any, Dict, List

from apps.engines.common import safe_number, safe_text

from .common import rule_result


def evaluate_accessibility_rules_abnt(snapshot: Dict[str, Any]) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    for layout in [item for item in snapshot.get("layouts", []) if isinstance(item, dict)]:
        layout_id = safe_text(layout.get("id"))
        analysis = layout.get("analysis", {}) if isinstance(layout.get("analysis"), dict) else {}
        clearance = safe_number(analysis.get("circulation_clearance_m"), 0.0)
        if clearance and clearance < 0.9:
            findings.append(
                rule_result(
                    rule_id=f"abnt.nbr9050.circulation.{layout_id}",
                    severity="warn",
                    message=f"NBR 9050: layout {layout_id} apresenta faixa de circulacao reduzida ({clearance:.2f} m).",
                    affected_elements=[layout_id],
                    recommendation="Aumentar circulacao livre ou reposicionar mobiliario.",
                    standard="NBR 9050",
                )
            )

        for furniture in [item for item in layout.get("furniture", []) if isinstance(item, dict)]:
            furniture_id = safe_text(furniture.get("id"))
            category = safe_text(furniture.get("category") or furniture.get("type")).lower()
            dimensions = furniture.get("dimensions") if isinstance(furniture.get("dimensions"), list) else []
            width = safe_number(dimensions[0] if len(dimensions) > 0 else 0.0, 0.0)
            if category == "door" and width < 0.8:
                findings.append(
                    rule_result(
                        rule_id=f"abnt.nbr9050.door_width.{furniture_id}",
                        severity="error",
                        message=f"NBR 9050: porta {furniture_id} abaixo do envelope minimo de acessibilidade SAFE MODE.",
                        affected_elements=[furniture_id],
                        recommendation="Adotar vao de passagem compativel com circulacao acessivel.",
                        standard="NBR 9050",
                    )
                )

    return findings
