from __future__ import annotations

from typing import Any, Dict, List

from apps.engines.common import safe_number, safe_text

from .common import rule_result


def evaluate_electrical_rules_abnt(snapshot: Dict[str, Any], dimensioning_runs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    runs = [item for item in dimensioning_runs if isinstance(item, dict)]

    if snapshot.get("points") and not runs:
        findings.append(
            rule_result(
                rule_id="abnt.nbr5410.circuit_distribution",
                severity="error",
                message="NBR 5410: pontos eletricos exigem circuito e distribuicao minima no quadro.",
                affected_elements=[safe_text(item.get("id")) for item in snapshot.get("points", []) if isinstance(item, dict)],
                recommendation="Criar circuitos e executar o dimensionamento basico antes da revisao final.",
                standard="NBR 5410",
            )
        )

    for run in runs:
        current_a = safe_number(run.get("current_a"), 0.0)
        drop_pct = safe_number(run.get("voltage_drop_pct"), 0.0)
        circuit_id = safe_text(run.get("circuit_id"))
        affected = [circuit_id, *[safe_text(item) for item in run.get("connected_points", []) if safe_text(item)]]
        if current_a > 20.0 or drop_pct > 4.0:
            findings.append(
                rule_result(
                    rule_id=f"abnt.nbr5410.overload.{circuit_id}",
                    severity="error",
                    message=f"NBR 5410: circuito {circuit_id} excede o envelope SAFE MODE de corrente ou queda de tensao.",
                    affected_elements=affected,
                    recommendation="Redistribuir cargas, rever condutor e protecao do circuito.",
                    standard="NBR 5410",
                )
            )
        elif current_a > 16.0 or drop_pct > 3.5:
            findings.append(
                rule_result(
                    rule_id=f"abnt.nbr5410.warning.{circuit_id}",
                    severity="warn",
                    message=f"NBR 5410: circuito {circuit_id} opera proximo do limite recomendado.",
                    affected_elements=affected,
                    recommendation="Avaliar redistribuicao de pontos e queda de tensao do circuito.",
                    standard="NBR 5410",
                )
            )

    if snapshot.get("points") and not snapshot.get("conduits"):
        findings.append(
            rule_result(
                rule_id="abnt.nbr5419.spda_path",
                severity="info",
                message="NBR 5419: verificar caminhos de protecao e infraestrutura dedicada quando houver pontos em fachada ou cobertura.",
                affected_elements=[safe_text(item.get("id")) for item in snapshot.get("points", []) if isinstance(item, dict)],
                recommendation="Revisar necessidade de SPDA e eletrodutos dedicados nos pontos expostos.",
                standard="NBR 5419",
            )
        )

    return findings
