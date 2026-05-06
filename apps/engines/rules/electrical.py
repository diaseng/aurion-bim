from __future__ import annotations

from typing import Any, Dict, List

from apps.engines.common import safe_number, safe_text

from .common import issue


WARNING_CURRENT_A = 16.0
ERROR_CURRENT_A = 20.0
WARNING_DROP_PCT = 3.5
ERROR_DROP_PCT = 4.0
MAX_POINTS_PER_CIRCUIT = 8
HEAVY_LOAD_POINT_W = 1200.0


def evaluate_electrical_rules(snapshot: Dict[str, Any], dimensioning_runs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    issues: List[Dict[str, Any]] = []
    runs = [item for item in dimensioning_runs if isinstance(item, dict)]

    total_installed_power = sum(safe_number(item.get("installed_power_w"), 0.0) for item in runs)
    heavy_circuits = 0
    for run in runs:
        circuit_id = safe_text(run.get("circuit_id"))
        current_a = safe_number(run.get("current_a"), 0.0)
        voltage_drop_pct = safe_number(run.get("voltage_drop_pct"), 0.0)
        connected_points = [safe_text(item) for item in run.get("connected_points", []) if safe_text(item)]
        installed_power_w = safe_number(run.get("installed_power_w"), 0.0)
        point_count = len(connected_points)

        if current_a >= ERROR_CURRENT_A or voltage_drop_pct > ERROR_DROP_PCT:
            heavy_circuits += 1
            issues.append(
                issue(
                    issue_id=f"electrical-overload-{circuit_id}",
                    discipline="electrical",
                    group="overload",
                    label="Circuitos acima do limite",
                    severity="high",
                    badge="overload",
                    message=(
                        f"Circuito {circuit_id} acima do envelope seguro "
                        f"({current_a:.1f} A / queda {voltage_drop_pct:.1f}%)."
                    ),
                    element_ids=[circuit_id, *connected_points],
                    metrics={
                        "current_a": round(current_a, 3),
                        "voltage_drop_pct": round(voltage_drop_pct, 3),
                        "installed_power_w": round(installed_power_w, 3),
                    },
                    knowledge_refs=["lumine.circuit_dimensioning"],
                    next_actions=["Dividir a carga deste circuito", "Revisar quadro e queda de tensao"],
                )
            )
        elif current_a >= WARNING_CURRENT_A or voltage_drop_pct > WARNING_DROP_PCT:
            heavy_circuits += 1
            issues.append(
                issue(
                    issue_id=f"electrical-load-{circuit_id}",
                    discipline="electrical",
                    group="load",
                    label="Circuitos com carga elevada",
                    severity="medium",
                    badge="load",
                    message=(
                        f"Circuito {circuit_id} proximo do limite "
                        f"({current_a:.1f} A / queda {voltage_drop_pct:.1f}%)."
                    ),
                    element_ids=[circuit_id, *connected_points],
                    metrics={
                        "current_a": round(current_a, 3),
                        "voltage_drop_pct": round(voltage_drop_pct, 3),
                        "installed_power_w": round(installed_power_w, 3),
                    },
                    knowledge_refs=["lumine.circuit_dimensioning"],
                    next_actions=["Redistribuir pontos do circuito", "Checar queda de tensao e demanda"],
                )
            )

        if point_count >= MAX_POINTS_PER_CIRCUIT:
            severity = "high" if point_count >= 12 else "medium"
            issues.append(
                issue(
                    issue_id=f"electrical-distribution-{circuit_id}",
                    discipline="electrical",
                    group="distribution",
                    label="Distribuicao basica",
                    severity=severity,
                    badge="distribution",
                    message=f"Circuito {circuit_id} concentra {point_count} ponto(s) eletrico(s).",
                    element_ids=[circuit_id, *connected_points],
                    metrics={
                        "point_count": point_count,
                        "installed_power_w": round(installed_power_w, 3),
                    },
                    knowledge_refs=["lumine.circuit_dimensioning"],
                    next_actions=["Separar iluminacao e tomadas quando necessario", "Criar novo circuito para aliviar concentracao"],
                )
            )

        if total_installed_power > 0 and installed_power_w / total_installed_power >= 0.7 and len(runs) >= 2:
            issues.append(
                issue(
                    issue_id=f"electrical-balance-{circuit_id}",
                    discipline="electrical",
                    group="distribution_balance",
                    label="Distribuicao entre circuitos",
                    severity="medium",
                    badge="balance",
                    message=(
                        f"Circuito {circuit_id} concentra "
                        f"{(installed_power_w / total_installed_power) * 100:.0f}% da carga instalada."
                    ),
                    element_ids=[circuit_id, *connected_points],
                    metrics={
                        "share_pct": round((installed_power_w / total_installed_power) * 100, 2),
                        "installed_power_w": round(installed_power_w, 3),
                    },
                    knowledge_refs=["lumine.circuit_dimensioning"],
                    next_actions=["Balancear a carga entre circuitos", "Revisar agrupamento por uso ou ambiente"],
                )
            )

        lighting_points = [item for item in snapshot.get("points", []) if isinstance(item, dict) and safe_text(item.get("circuit_id")) == circuit_id and safe_text(item.get("point_type")) == "light"]
        outlet_points = [item for item in snapshot.get("points", []) if isinstance(item, dict) and safe_text(item.get("circuit_id")) == circuit_id and safe_text(item.get("point_type")) == "outlet"]
        if lighting_points and outlet_points and point_count >= 6:
            issues.append(
                issue(
                    issue_id=f"electrical-grouping-{circuit_id}",
                    discipline="electrical",
                    group="grouping",
                    label="Agrupamento de cargas",
                    severity="medium",
                    badge="grouping",
                    message=f"Circuito {circuit_id} mistura iluminacao e tomadas no mesmo agrupamento SAFE MODE.",
                    element_ids=[circuit_id, *connected_points],
                    metrics={"lighting_points": len(lighting_points), "outlet_points": len(outlet_points)},
                    knowledge_refs=["lumine.circuit_dimensioning"],
                    next_actions=["Separar cargas por funcao", "Criar circuito dedicado para iluminacao ou tomadas"],
                )
            )

    points = [item for item in snapshot.get("points", []) if isinstance(item, dict)]
    for point in points:
        point_id = safe_text(point.get("id"))
        if safe_text(point.get("circuit_id")):
            if safe_number(point.get("power_w"), 0.0) >= HEAVY_LOAD_POINT_W:
                issues.append(
                    issue(
                        issue_id=f"electrical-heavy-point-{point_id}",
                        discipline="electrical",
                        group="load",
                        label="Cargas elevadas por ponto",
                        severity="medium",
                        badge="load",
                        message=f"Ponto {point_id} possui carga elevada para o envelope SAFE MODE.",
                        element_ids=[point_id, safe_text(point.get("circuit_id"))],
                        metrics={"power_w": round(safe_number(point.get("power_w"), 0.0), 3)},
                        knowledge_refs=["lumine.circuit_dimensioning"],
                        next_actions=["Avaliar circuito dedicado", "Conferir demanda do equipamento ligado a este ponto"],
                    )
                )
            continue
        issues.append(
            issue(
                issue_id=f"electrical-unassigned-{point_id}",
                discipline="electrical",
                group="unassigned",
                label="Pontos sem circuito",
                severity="medium",
                badge="unassigned",
                message=f"Ponto eletrico {point_id} sem circuito vinculado.",
                element_ids=[point_id],
                metrics={"power_w": round(safe_number(point.get("power_w"), 0.0), 3)},
                knowledge_refs=["lumine.circuit_dimensioning"],
                next_actions=["Associar o ponto a um circuito", "Revisar quadro e distribuicao"],
            )
        )

    if points and not runs:
        point_ids = [safe_text(item.get("id")) for item in points if safe_text(item.get("id"))]
        issues.append(
            issue(
                issue_id="electrical-missing-circuits",
                discipline="electrical",
                group="distribution",
                label="Distribuicao basica",
                severity="high",
                badge="distribution",
                message="Snapshot eletrico possui pontos, mas nao possui circuitos calculados.",
                element_ids=point_ids,
                metrics={"point_count": len(point_ids)},
                knowledge_refs=["lumine.circuit_dimensioning"],
                next_actions=["Criar ao menos um circuito", "Executar o dimensionamento basico"],
            )
        )

    if heavy_circuits >= 2:
        overloaded_ids = [
            safe_text(item.get("circuit_id"))
            for item in runs
            if safe_number(item.get("current_a"), 0.0) >= WARNING_CURRENT_A
        ]
        issues.append(
            issue(
                issue_id="electrical-network-balance",
                discipline="electrical",
                group="distribution_balance",
                label="Distribuicao entre circuitos",
                severity="medium",
                badge="balance",
                message=f"{heavy_circuits} circuito(s) com carga elevada no mesmo snapshot.",
                element_ids=overloaded_ids,
                metrics={"heavy_circuit_count": heavy_circuits},
                knowledge_refs=["lumine.circuit_dimensioning"],
                next_actions=["Rebalancear cargas", "Conferir distribuicao entre quadros e circuitos"],
            )
        )

    return issues
