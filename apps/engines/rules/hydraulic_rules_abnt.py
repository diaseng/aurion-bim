from __future__ import annotations

from typing import Any, Dict, List

from apps.engines.common import safe_number, safe_text

from .common import rule_result


def evaluate_hydraulic_rules_abnt(snapshot: Dict[str, Any]) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    for network in [item for item in snapshot.get("networks", []) if isinstance(item, dict)]:
        network_id = safe_text(network.get("id"))
        fixtures = [item for item in network.get("fixtures", []) if isinstance(item, dict)]
        segments = [item for item in network.get("segments", []) if isinstance(item, dict)]
        analysis = network.get("analysis", {}) if isinstance(network.get("analysis"), dict) else {}

        if fixtures and not segments:
            findings.append(
                rule_result(
                    rule_id=f"abnt.nbr5626.continuity.{network_id}",
                    severity="error",
                    message=f"NBR 5626: rede {network_id} possui fixtures sem continuidade de alimentacao.",
                    affected_elements=[safe_text(item.get("id")) for item in fixtures],
                    recommendation="Criar trechos principais e ramais antes de conectar fixtures.",
                    standard="NBR 5626",
                )
            )

        if not bool(analysis.get("pressure_ok", True)):
            findings.append(
                rule_result(
                    rule_id=f"abnt.nbr5626.pressure.{network_id}",
                    severity="warn",
                    message=f"NBR 5626: rede {network_id} apresenta pressao disponivel abaixo do recomendado.",
                    affected_elements=[network_id],
                    recommendation="Revisar fonte, reservatorio e diametros da rede.",
                    standard="NBR 5626",
                )
            )

        for segment in segments:
            segment_id = safe_text(segment.get("id"))
            slope_pct = safe_number(segment.get("slope_pct"), 0.0)
            system = safe_text(segment.get("system"), safe_text(network.get("network_type"), "cold_water")).lower()
            if system in {"sewage", "esgoto", "rainwater", "pluvial"} and slope_pct <= 0:
                findings.append(
                    rule_result(
                        rule_id=f"abnt.nbr8160.slope.{segment_id}",
                        severity="error",
                        message=f"NBR 8160/10844: trecho {segment_id} exige declividade positiva para esgoto ou pluvial.",
                        affected_elements=[segment_id],
                        recommendation="Aplicar declividade minima coerente com o sistema do trecho.",
                        standard="NBR 8160 / NBR 10844",
                    )
                )

    return findings
