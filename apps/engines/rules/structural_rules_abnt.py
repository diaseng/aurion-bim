from __future__ import annotations

from typing import Any, Dict, List

from apps.engines.common import distance3, point3, safe_text

from .common import rule_result


SUPPORT_TOLERANCE_M = 0.75


def _beam_supported(beam: Dict[str, Any], columns: List[Dict[str, Any]]) -> bool:
    start = point3(beam.get("start"))
    end = point3(beam.get("end"))
    return any(distance3(start, item.get("position")) <= SUPPORT_TOLERANCE_M for item in columns) and any(
        distance3(end, item.get("position")) <= SUPPORT_TOLERANCE_M for item in columns
    )


def evaluate_structural_rules_abnt(snapshot: Dict[str, Any]) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    for analysis in [item for item in snapshot.get("analyses", []) if isinstance(item, dict)]:
        analysis_id = safe_text(analysis.get("id"))
        columns = [item for item in analysis.get("columns", []) if isinstance(item, dict)]
        beams = [item for item in analysis.get("beams", []) if isinstance(item, dict)]
        foundations = [item for item in analysis.get("foundations", []) if isinstance(item, dict)]

        if beams and not columns:
            findings.append(
                rule_result(
                    rule_id=f"abnt.nbr6118.frame.{analysis_id}",
                    severity="error",
                    message=f"NBR 6118: analise {analysis_id} possui vigas sem pilares de apoio.",
                    affected_elements=[safe_text(item.get("id")) for item in beams],
                    recommendation="Lancar pilares e reprocessar o quadro estrutural.",
                    standard="NBR 6118",
                )
            )

        for beam in beams:
            beam_id = safe_text(beam.get("id"))
            if not _beam_supported(beam, columns):
                findings.append(
                    rule_result(
                        rule_id=f"abnt.nbr6118.support.{beam_id}",
                        severity="error",
                        message=f"NBR 6118: viga {beam_id} sem apoio completo detectado.",
                        affected_elements=[beam_id],
                        recommendation="Apoiar a viga em pilares ou rever o lancamento estrutural.",
                        standard="NBR 6118",
                    )
                )

        if columns and not foundations:
            findings.append(
                rule_result(
                    rule_id=f"abnt.nbr6120.foundation.{analysis_id}",
                    severity="warn",
                    message=f"NBR 6120: analise {analysis_id} possui pilares sem fundacoes associadas no envelope SAFE MODE.",
                    affected_elements=[safe_text(item.get("id")) for item in columns],
                    recommendation="Associar fundacoes compativeis antes de consolidar a estrutura.",
                    standard="NBR 6120",
                )
            )

    return findings
