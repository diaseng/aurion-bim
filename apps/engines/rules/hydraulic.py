from __future__ import annotations

from typing import Any, Dict, List

from apps.engines.common import distance3, point3, safe_number, safe_text

from .common import issue


CONNECTION_TOLERANCE_M = 1.0


def _connected_to_point(segment: Dict[str, Any], points: List[List[float]]) -> bool:
    start = point3(segment.get("start"))
    end = point3(segment.get("end"))
    return any(
        distance3(start, point) <= CONNECTION_TOLERANCE_M or distance3(end, point) <= CONNECTION_TOLERANCE_M
        for point in points
    )


def evaluate_hydraulic_rules(snapshot: Dict[str, Any]) -> List[Dict[str, Any]]:
    issues: List[Dict[str, Any]] = []
    networks = [item for item in snapshot.get("networks", []) if isinstance(item, dict)]

    for network in networks:
        network_id = safe_text(network.get("id"))
        network_type = safe_text(network.get("network_type"), "cold_water")
        segments = [item for item in network.get("segments", []) if isinstance(item, dict)]
        reservoirs = [item for item in network.get("reservoirs", []) if isinstance(item, dict)]
        pumps = [item for item in network.get("pumps", []) if isinstance(item, dict)]
        fixtures = [item for item in network.get("fixtures", []) if isinstance(item, dict)]
        analysis = network.get("analysis", {}) if isinstance(network.get("analysis"), dict) else {}

        if fixtures and not segments:
            issues.append(
                issue(
                    issue_id=f"hydraulic-missing-segments-{network_id}",
                    discipline="hydraulic",
                    group="connections",
                    label="Conexoes invalidas",
                    severity="high",
                    badge="connections",
                    message=f"Rede {network_id} possui fixtures, mas nao possui trechos conectores.",
                    element_ids=[safe_text(item.get("id")) for item in fixtures],
                    metrics={"fixture_count": len(fixtures), "network_type": network_type},
                    knowledge_refs=["hydros.network_hierarchy"],
                    next_actions=["Criar trechos basicos de interligacao", "Definir uma rede principal antes dos fixtures"],
                )
            )

        if not reservoirs and not pumps and fixtures:
            issues.append(
                issue(
                    issue_id=f"hydraulic-missing-source-{network_id}",
                    discipline="hydraulic",
                    group="flow",
                    label="Fluxo simplificado",
                    severity="medium",
                    badge="flow",
                    message=f"Rede {network_id} nao possui reservatorio ou bomba para alimentar {len(fixtures)} fixture(s).",
                    element_ids=[network_id, *[safe_text(item.get("id")) for item in fixtures]],
                    metrics={"fixture_count": len(fixtures)},
                    knowledge_refs=["hydros.network_hierarchy"],
                    next_actions=["Adicionar reservatorio ou bomba", "Definir origem da alimentacao"],
                )
            )

        if not bool(analysis.get("pressure_ok", True)):
            available_pressure_m = safe_number(analysis.get("available_pressure_m"), 0.0)
            required_pressure_m = safe_number(analysis.get("required_pressure_m"), 0.0)
            issues.append(
                issue(
                    issue_id=f"hydraulic-pressure-{network_id}",
                    discipline="hydraulic",
                    group="flow",
                    label="Fluxo simplificado",
                    severity="high",
                    badge="pressure",
                    message=(
                        f"Rede {network_id} com pressao insuficiente "
                        f"({available_pressure_m:.1f} m < {required_pressure_m:.1f} m)."
                    ),
                    element_ids=[network_id, *[safe_text(item.get("id")) for item in fixtures]],
                    metrics={
                        "available_pressure_m": round(available_pressure_m, 3),
                        "required_pressure_m": round(required_pressure_m, 3),
                    },
                    knowledge_refs=["hydros.network_hierarchy"],
                    next_actions=["Rever pressao disponivel", "Aumentar diametro ou reconfigurar fonte da rede"],
                )
            )

        if len(segments) >= 2 and not reservoirs and len(pumps) == 0:
            issues.append(
                issue(
                    issue_id=f"hydraulic-hierarchy-{network_id}",
                    discipline="hydraulic",
                    group="hierarchy",
                    label="Hierarquia da rede",
                    severity="medium",
                    badge="hierarchy",
                    message=f"Rede {network_id} possui ramais, mas sem hierarquia explicita de fonte/tronco/coluna.",
                    element_ids=[network_id, *[safe_text(item.get("id")) for item in segments]],
                    metrics={"segment_count": len(segments), "fixture_count": len(fixtures)},
                    knowledge_refs=["hydros.network_hierarchy"],
                    next_actions=["Marcar trecho principal", "Definir origem da rede e ramais"],
                )
            )

        connection_points = [
            point3(item.get("position"))
            for item in [*reservoirs, *pumps, *fixtures]
            if isinstance(item, dict)
        ]
        segment_endpoints = [
            endpoint
            for segment in segments
            for endpoint in (point3(segment.get("start")), point3(segment.get("end")))
        ]

        for segment in segments:
            segment_id = safe_text(segment.get("id"))
            length_m = distance3(segment.get("start"), segment.get("end"))
            if length_m <= 0.05:
                issues.append(
                    issue(
                        issue_id=f"hydraulic-zero-length-{segment_id}",
                        discipline="hydraulic",
                        group="connections",
                        label="Conexoes invalidas",
                        severity="high",
                        badge="connections",
                        message=f"Trecho {segment_id} possui comprimento praticamente nulo.",
                        element_ids=[segment_id],
                        metrics={"length_m": round(length_m, 3)},
                        knowledge_refs=["hydros.network_hierarchy"],
                        next_actions=["Ajustar o trecho para um comprimento valido", "Revisar ponto inicial e final"],
                    )
                )
                continue

            if connection_points and not _connected_to_point(segment, connection_points):
                issues.append(
                    issue(
                        issue_id=f"hydraulic-floating-{segment_id}",
                        discipline="hydraulic",
                        group="connections",
                        label="Conexoes invalidas",
                        severity="medium",
                        badge="connections",
                        message=f"Trecho {segment_id} nao toca fixtures, bombas ou reservatorios proximos.",
                        element_ids=[segment_id, network_id],
                        metrics={"length_m": round(length_m, 3)},
                        knowledge_refs=["hydros.network_hierarchy"],
                        next_actions=["Aproximar trecho de fixture ou fonte", "Criar conexao de continuidade"],
                    )
                )

            diameter_mm = safe_number(segment.get("diameter_mm"), 25.0)
            flow_lpm = safe_number(segment.get("flow_lpm"), 0.0)
            if flow_lpm >= 35.0 and diameter_mm < 32.0:
                issues.append(
                    issue(
                        issue_id=f"hydraulic-sizing-{segment_id}",
                        discipline="hydraulic",
                        group="flow",
                        label="Fluxo simplificado",
                        severity="medium",
                        badge="sizing",
                        message=(
                            f"Trecho {segment_id} com diametro {diameter_mm:.0f} mm "
                            f"abaixo do envelope sugerido para {flow_lpm:.1f} lpm."
                        ),
                        element_ids=[segment_id],
                        metrics={
                            "diameter_mm": round(diameter_mm, 3),
                            "flow_lpm": round(flow_lpm, 3),
                        },
                        knowledge_refs=["hydros.network_hierarchy"],
                        next_actions=["Aumentar diametro nominal", "Rever distribuicao de vazao neste trecho"],
                    )
                )

        for fixture in fixtures:
            fixture_id = safe_text(fixture.get("id"))
            fixture_position = point3(fixture.get("position"))
            connected = any(distance3(fixture_position, endpoint) <= CONNECTION_TOLERANCE_M for endpoint in segment_endpoints)
            if connected:
                continue
            issues.append(
                issue(
                    issue_id=f"hydraulic-fixture-connection-{fixture_id}",
                    discipline="hydraulic",
                    group="connections",
                    label="Conexoes invalidas",
                    severity="medium",
                    badge="fixture",
                    message=f"Fixture {fixture_id} nao possui conexao proximamente detectada na rede {network_id}.",
                    element_ids=[fixture_id, network_id],
                    metrics={"network_type": network_type},
                    knowledge_refs=["hydros.network_hierarchy"],
                    next_actions=["Conectar fixture a um trecho", "Verificar alinhamento do fixture com a rede"],
                )
            )

    return issues
