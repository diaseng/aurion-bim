from __future__ import annotations

from typing import Any, Dict, List

from apps.engines.common import distance3, point3, safe_number, safe_text

from .common import issue


SUPPORT_TOLERANCE_M = 0.75


def _beam_supported(beam: Dict[str, Any], columns: List[Dict[str, Any]]) -> bool:
    start = point3(beam.get("start"))
    end = point3(beam.get("end"))
    start_supported = any(distance3(start, item.get("position")) <= SUPPORT_TOLERANCE_M for item in columns)
    end_supported = any(distance3(end, item.get("position")) <= SUPPORT_TOLERANCE_M for item in columns)
    return start_supported and end_supported


def _column_supported(column: Dict[str, Any], foundations: List[Dict[str, Any]]) -> bool:
    position = point3(column.get("position"))
    for foundation in foundations:
        foundation_position = point3(foundation.get("position"))
        dx = abs(position[0] - foundation_position[0])
        dy = abs(position[1] - foundation_position[1])
        width = safe_number(foundation.get("width_m"), 1.0) * 0.5
        depth = safe_number(foundation.get("depth_m"), 1.0) * 0.5
        if dx <= max(width, SUPPORT_TOLERANCE_M) and dy <= max(depth, SUPPORT_TOLERANCE_M):
            return True
    return False


def _foundation_supported(foundation: Dict[str, Any], columns: List[Dict[str, Any]]) -> bool:
    position = point3(foundation.get("position"))
    width = max(safe_number(foundation.get("width_m"), 1.0) * 0.5, SUPPORT_TOLERANCE_M)
    depth = max(safe_number(foundation.get("depth_m"), 1.0) * 0.5, SUPPORT_TOLERANCE_M)
    for column in columns:
        column_position = point3(column.get("position"))
        dx = abs(position[0] - column_position[0])
        dy = abs(position[1] - column_position[1])
        if dx <= width and dy <= depth:
            return True
    return False


def evaluate_structural_rules(snapshot: Dict[str, Any]) -> List[Dict[str, Any]]:
    issues: List[Dict[str, Any]] = []
    analyses = [item for item in snapshot.get("analyses", []) if isinstance(item, dict)]

    for analysis in analyses:
        analysis_id = safe_text(analysis.get("id"))
        columns = [item for item in analysis.get("columns", []) if isinstance(item, dict)]
        beams = [item for item in analysis.get("beams", []) if isinstance(item, dict)]
        foundations = [item for item in analysis.get("foundations", []) if isinstance(item, dict)]
        metrics = analysis.get("analysis", {}) if isinstance(analysis.get("analysis"), dict) else {}

        for beam in beams:
            beam_id = safe_text(beam.get("id"))
            if _beam_supported(beam, columns):
                continue
            issues.append(
                issue(
                    issue_id=f"structural-support-{beam_id}",
                    discipline="structural",
                    group="support",
                    label="Ausencia de suporte",
                    severity="high",
                    badge="support",
                    message=f"Viga {beam_id} sem apoio completo detectado na analise {analysis_id}.",
                    element_ids=[beam_id, *[safe_text(item.get("id")) for item in columns]],
                    metrics={"analysis_id": analysis_id},
                    knowledge_refs=["eberick.structural_continuity"],
                    next_actions=["Apoiar a viga em pilares", "Rever lancamento da viga no pórtico"],
                )
            )

        for column in columns:
            column_id = safe_text(column.get("id"))
            if _column_supported(column, foundations):
                continue
            issues.append(
                issue(
                    issue_id=f"structural-foundation-{column_id}",
                    discipline="structural",
                    group="continuity",
                    label="Continuidade estrutural",
                    severity="high",
                    badge="foundation",
                    message=f"Pilar {column_id} sem fundacao associada na analise {analysis_id}.",
                    element_ids=[column_id, *[safe_text(item.get("id")) for item in foundations]],
                    metrics={"analysis_id": analysis_id},
                    knowledge_refs=["eberick.structural_continuity"],
                    next_actions=["Associar uma fundacao ao pilar", "Revisar o lancamento das sapatas ou blocos"],
                )
            )

        for foundation in foundations:
            foundation_id = safe_text(foundation.get("id"))
            if _foundation_supported(foundation, columns):
                continue
            issues.append(
                issue(
                    issue_id=f"structural-isolated-foundation-{foundation_id}",
                    discipline="structural",
                    group="isolated",
                    label="Elementos isolados",
                    severity="medium",
                    badge="isolated",
                    message=f"Fundacao {foundation_id} sem pilar proximo detectado na analise {analysis_id}.",
                    element_ids=[foundation_id],
                    metrics={"analysis_id": analysis_id},
                    knowledge_refs=["eberick.structural_continuity"],
                    next_actions=["Aproximar pilar da fundacao", "Remover ou reposicionar a fundacao isolada"],
                )
            )

        if not columns and beams:
            issues.append(
                issue(
                    issue_id=f"structural-missing-columns-{analysis_id}",
                    discipline="structural",
                    group="continuity",
                    label="Continuidade estrutural",
                    severity="medium",
                    badge="continuity",
                    message=f"Analise {analysis_id} possui vigas sem pilares no snapshot SAFE MODE.",
                    element_ids=[safe_text(item.get("id")) for item in beams],
                    metrics={"analysis_id": analysis_id, "beam_count": len(beams)},
                    knowledge_refs=["eberick.structural_continuity"],
                    next_actions=["Inserir pilares de apoio", "Reprocessar a estrutura apos o lancamento"],
                )
            )

        if not beams and columns and safe_number(metrics.get("total_load_kn"), 0.0) > 0:
            issues.append(
                issue(
                    issue_id=f"structural-missing-beams-{analysis_id}",
                    discipline="structural",
                    group="isolated",
                    label="Elementos isolados",
                    severity="low",
                    badge="isolated",
                    message=f"Analise {analysis_id} possui pilares carregados sem vigas conectadas.",
                    element_ids=[safe_text(item.get("id")) for item in columns],
                    metrics={"analysis_id": analysis_id, "column_count": len(columns)},
                    knowledge_refs=["eberick.structural_continuity"],
                    next_actions=["Lancar vigas para distribuir cargas", "Conferir a continuidade do quadro estrutural"],
                )
            )

        if len(columns) >= 2 and not beams:
            issues.append(
                issue(
                    issue_id=f"structural-frame-missing-{analysis_id}",
                    discipline="structural",
                    group="continuity",
                    label="Continuidade estrutural",
                    severity="medium",
                    badge="continuity",
                    message=f"Analise {analysis_id} possui pilares suficientes para um quadro, mas sem vigas de amarracao.",
                    element_ids=[safe_text(item.get("id")) for item in columns],
                    metrics={"analysis_id": analysis_id, "column_count": len(columns)},
                    knowledge_refs=["eberick.structural_continuity"],
                    next_actions=["Criar vigas de travamento", "Processar novamente a estrutura"],
                )
            )

    return issues
