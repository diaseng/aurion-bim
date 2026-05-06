from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional


ARTIFACTS_DIR = Path(__file__).resolve().parent / "artifacts" / "documentation"
PAGE_WIDTH = 595
PAGE_HEIGHT = 842


def _make_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _escape_pdf_text(value: str) -> str:
    return value.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _text_block(x: float, y: float, text: str, size: int = 10, bold: bool = False) -> str:
    font = "/F2" if bold else "/F1"
    return f"BT {font} {size} Tf {x:.2f} {y:.2f} Td ({_escape_pdf_text(text)}) Tj ET"


def _polyline(points: Iterable[tuple[float, float]], stroke: bool = True) -> str:
    point_list = list(points)
    if not point_list:
        return ""
    head_x, head_y = point_list[0]
    commands = [f"{head_x:.2f} {head_y:.2f} m"]
    for x, y in point_list[1:]:
        commands.append(f"{x:.2f} {y:.2f} l")
    commands.append("S" if stroke else "f")
    return "\n".join(commands)


def _rect(x: float, y: float, width: float, height: float, fill_gray: Optional[float] = None) -> str:
    commands: List[str] = []
    if fill_gray is not None:
        commands.append(f"{fill_gray:.3f} g")
        commands.append(f"{x:.2f} {y:.2f} {width:.2f} {height:.2f} re f")
        commands.append("0 g")
    commands.append(f"{x:.2f} {y:.2f} {width:.2f} {height:.2f} re S")
    return "\n".join(commands)


def _pdf_bytes(operations: Iterable[str]) -> bytes:
    stream = "\n".join(op for op in operations if op).encode("latin-1", "replace")
    objects = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        (
            b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            b"/Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >> endobj\n"
        ),
        b"4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
        b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >> endobj\n",
        f"6 0 obj << /Length {len(stream)} >> stream\n".encode("ascii") + stream + b"\nendstream endobj\n",
    ]

    header = b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"
    offsets = [0]
    content = bytearray(header)
    for obj in objects:
        offsets.append(len(content))
        content.extend(obj)
    xref_offset = len(content)
    content.extend(f"xref\n0 {len(offsets)}\n".encode("ascii"))
    content.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        content.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    content.extend(
        f"trailer << /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF\n".encode("ascii")
    )
    return bytes(content)


def _build_sheet_operations(payload: Dict[str, Any]) -> List[str]:
    margin_left = 42.0
    margin_right = 28.0
    margin_top = 28.0
    margin_bottom = 28.0
    title_block_height = 112.0
    usable_width = PAGE_WIDTH - margin_left - margin_right
    usable_height = PAGE_HEIGHT - margin_top - margin_bottom - title_block_height - 14.0
    half_width = (usable_width - 10.0) / 2.0
    upper_height = usable_height * 0.62
    lower_height = usable_height - upper_height - 10.0
    y_top = PAGE_HEIGHT - margin_top
    content_bottom = margin_bottom + title_block_height + 14.0

    plan_box = (margin_left, content_bottom + lower_height + 10.0, half_width, upper_height)
    section_box = (margin_left + half_width + 10.0, content_bottom + lower_height + 10.0, half_width, upper_height)
    elevation_box = (margin_left, content_bottom, usable_width, lower_height)
    title_box = (margin_left, margin_bottom, usable_width, title_block_height)
    legend_box = (margin_left + usable_width - 150.0, margin_bottom + 18.0, 130.0, 62.0)

    floor_plan = payload["floor_plans"][0]
    section = payload["sections"][0]
    elevation = payload["elevations"][0]
    site_plan = (payload.get("site_plan") or [{}])[0]
    sheet = payload["sheets"][0]
    title_block = sheet["title_block"]
    legend_items = sheet["legend_items"]
    project_meta = payload.get("project_meta") if isinstance(payload.get("project_meta"), dict) else {}
    technical_stamp = title_block.get("technical_stamp") if isinstance(title_block.get("technical_stamp"), dict) else {}
    true_north_deg = float(project_meta.get("true_north_deg") or 0.0)
    facade_axis_deg = float(project_meta.get("facade_axis_deg") or 0.0)

    operations: List[str] = [
        "0.6 w",
        _rect(margin_left, margin_bottom, usable_width, PAGE_HEIGHT - margin_top - margin_bottom),
        _rect(plan_box[0], plan_box[1], plan_box[2], plan_box[3]),
        _rect(section_box[0], section_box[1], section_box[2], section_box[3]),
        _rect(elevation_box[0], elevation_box[1], elevation_box[2], elevation_box[3]),
        _rect(title_box[0], title_box[1], title_box[2], title_box[3]),
        _rect(legend_box[0], legend_box[1], legend_box[2], legend_box[3], fill_gray=0.96),
        _text_block(margin_left + 8, y_top - 16, "AURION BIM | PRANCHA TECNICA MVP", size=14, bold=True),
        _text_block(margin_left + 8, y_top - 34, "ABNT basico | SAFE MODE | demonstracao controlada", size=9),
        _text_block(plan_box[0] + 8, plan_box[1] + plan_box[3] - 18, floor_plan["title"], size=11, bold=True),
        _text_block(plan_box[0] + 8, plan_box[1] + plan_box[3] - 32, f"Escala {floor_plan['scale']}", size=9),
        _text_block(section_box[0] + 8, section_box[1] + section_box[3] - 18, section["title"], size=11, bold=True),
        _text_block(section_box[0] + 8, section_box[1] + section_box[3] - 32, f"Escala {section['scale']}", size=9),
        _text_block(elevation_box[0] + 8, elevation_box[1] + elevation_box[3] - 18, elevation["title"], size=11, bold=True),
        _text_block(elevation_box[0] + 8, elevation_box[1] + elevation_box[3] - 32, f"Escala {elevation['scale']}", size=9),
        _text_block(elevation_box[0] + 132, elevation_box[1] + elevation_box[3] - 18, site_plan.get("title", "Implantacao orientada"), size=11, bold=True),
        _text_block(elevation_box[0] + 132, elevation_box[1] + elevation_box[3] - 32, f"Norte verdadeiro {true_north_deg:.1f}° | eixo fachada {facade_axis_deg:.1f}°", size=8),
        _text_block(title_box[0] + 10, title_box[1] + title_box[3] - 18, sheet["name"], size=11, bold=True),
        _text_block(title_box[0] + 10, title_box[1] + title_box[3] - 34, title_block["title"], size=10, bold=True),
        _text_block(title_box[0] + 10, title_box[1] + title_box[3] - 50, f"Projeto: {payload['project_id']}", size=9),
        _text_block(title_box[0] + 10, title_box[1] + title_box[3] - 64, f"Revisao: {payload['revision_id']}", size=9),
        _text_block(title_box[0] + 10, title_box[1] + 18, f"Escala base: {title_block['visible_scale']}", size=9),
        _text_block(title_box[0] + 160, title_box[1] + 18, f"Formato: {title_block['format']}", size=9),
        _text_block(title_box[0] + 260, title_box[1] + 18, f"Margem ABNT: {title_block['abnt_margin_mm']} mm", size=9),
        _text_block(title_box[0] + 10, title_box[1] + 32, f"Carimbo: {title_block['revision_label']} | orientacao {true_north_deg:.1f}°", size=8),
        _text_block(title_box[0] + 10, title_box[1] + 46, f"Emissao: {technical_stamp.get('issue_date', 'n/a')} | status {technical_stamp.get('sheet_status', 'demo_controlada')}", size=8),
        _text_block(title_box[0] + 10, title_box[1] + 60, f"Layers: {technical_stamp.get('layer_organization_label', 'arquitetura/documentacao')}", size=8),
        _text_block(legend_box[0] + 8, legend_box[1] + legend_box[3] - 16, "LEGENDA", size=10, bold=True),
    ]

    plan_outline = [
        (plan_box[0] + 30, plan_box[1] + 36),
        (plan_box[0] + plan_box[2] - 26, plan_box[1] + 36),
        (plan_box[0] + plan_box[2] - 26, plan_box[1] + plan_box[3] - 46),
        (plan_box[0] + 30, plan_box[1] + plan_box[3] - 46),
        (plan_box[0] + 30, plan_box[1] + 36),
    ]
    section_outline = [
        (section_box[0] + 26, section_box[1] + 40),
        (section_box[0] + section_box[2] - 30, section_box[1] + 40),
        (section_box[0] + section_box[2] - 30, section_box[1] + 94),
        (section_box[0] + section_box[2] - 70, section_box[1] + section_box[3] - 42),
        (section_box[0] + 52, section_box[1] + section_box[3] - 42),
        (section_box[0] + 26, section_box[1] + 40),
    ]
    elevation_outline = [
        (elevation_box[0] + 26, elevation_box[1] + 34),
        (elevation_box[0] + 70, elevation_box[1] + 34),
        (elevation_box[0] + 70, elevation_box[1] + elevation_box[3] - 54),
        (elevation_box[0] + 120, elevation_box[1] + elevation_box[3] - 20),
        (elevation_box[0] + elevation_box[2] - 90, elevation_box[1] + elevation_box[3] - 20),
        (elevation_box[0] + elevation_box[2] - 40, elevation_box[1] + elevation_box[3] - 54),
        (elevation_box[0] + elevation_box[2] - 40, elevation_box[1] + 34),
        (elevation_box[0] + elevation_box[2] - 10, elevation_box[1] + 34),
    ]
    operations.extend(
        [
            _polyline(plan_outline),
            _polyline(section_outline),
            _polyline(elevation_outline),
            _polyline(
                [
                    (plan_box[0] + 42, plan_box[1] + 46),
                    (plan_box[0] + 42, plan_box[1] + plan_box[3] - 56),
                ]
            ),
            _polyline(
                [
                    (plan_box[0] + plan_box[2] - 42, plan_box[1] + 46),
                    (plan_box[0] + plan_box[2] - 42, plan_box[1] + plan_box[3] - 56),
                ]
            ),
            _polyline(
                [
                    (elevation_box[0] + 26, elevation_box[1] + 34),
                    (elevation_box[0] + elevation_box[2] - 10, elevation_box[1] + 34),
                ]
            ),
            _polyline(
                [
                    (elevation_box[0] + 106, elevation_box[1] + elevation_box[3] - 82),
                    (elevation_box[0] + 106, elevation_box[1] + elevation_box[3] - 42),
                ]
            ),
            _polyline(
                [
                    (elevation_box[0] + 106, elevation_box[1] + elevation_box[3] - 42),
                    (elevation_box[0] + 100, elevation_box[1] + elevation_box[3] - 50),
                    (elevation_box[0] + 106, elevation_box[1] + elevation_box[3] - 42),
                    (elevation_box[0] + 112, elevation_box[1] + elevation_box[3] - 50),
                ]
            ),
        ]
    )

    for index, note in enumerate(floor_plan["notes"][:3]):
        operations.append(_text_block(plan_box[0] + 12, plan_box[1] + 18 + index * 12, note, size=8))

    for index, legend in enumerate(legend_items[:4]):
        y = legend_box[1] + legend_box[3] - 30 - index * 12
        operations.append(_rect(legend_box[0] + 8, y - 4, 10, 6))
        operations.append(_text_block(legend_box[0] + 24, y - 2, str(legend), size=8))

    operations.append(_text_block(title_box[0] + usable_width - 138, title_box[1] + title_box[3] - 20, "PESSOAALVO", size=8, bold=True))
    operations.append(_text_block(title_box[0] + usable_width - 138, title_box[1] + title_box[3] - 34, title_block["target_audience"], size=8))
    operations.append(_text_block(title_box[0] + usable_width - 138, title_box[1] + title_box[3] - 48, f"Legenda auto: {technical_stamp.get('legend_mode', 'snapshot_driven')}", size=8))
    operations.append(_text_block(elevation_box[0] + 92, elevation_box[1] + elevation_box[3] - 56, "N", size=9, bold=True))
    return operations


def _automatic_legend_items(snapshot: Dict[str, Any], meta: Dict[str, Any]) -> List[str]:
    items: List[str] = []
    if snapshot.get("levels"):
        items.append("Niveis / cotas")
    if snapshot.get("grids"):
        items.append("Eixos / grids")
    if snapshot.get("walls"):
        items.append("Paredes / vedacoes")
    if snapshot.get("slabs"):
        items.append("Lajes / pisos")
    if snapshot.get("doors") or snapshot.get("windows"):
        items.append("Aberturas")
    if snapshot.get("rooms"):
        items.append("Ambientes nomeados")
    if meta.get("true_north_deg") is not None or meta.get("facade_axis_deg") is not None:
        items.append("Implantacao / norte")
    fallback = ["Paredes", "Lajes", "Aberturas", "Implantacao"]
    for item in fallback:
        if len(items) >= 4:
            break
        if item not in items:
            items.append(item)
    return items[:4]


def _layer_organization(snapshot: Dict[str, Any]) -> Dict[str, List[str]]:
    plan_layers: List[str] = []
    if snapshot.get("walls"):
        plan_layers.append("walls")
    if snapshot.get("doors") or snapshot.get("windows"):
        plan_layers.append("openings")
    if snapshot.get("rooms"):
        plan_layers.append("rooms")
    if snapshot.get("grids"):
        plan_layers.append("grids")
    if snapshot.get("guides"):
        plan_layers.append("guides")
    return {
        "floor_plan": plan_layers or ["walls", "openings"],
        "section": ["cut_line", "structure", "openings"],
        "elevation": ["facade", "openings", "roof"],
        "site_plan": ["orientation", "site_context", "north_arrow"],
    }


def generate_documentation(
    project_id: str,
    revision_id: str,
    project_snapshot: Optional[Dict[str, Any]] = None,
    project_meta: Optional[Dict[str, Any]] = None,
    requested_outputs: Optional[List[str]] = None,
) -> Dict[str, Any]:
    snapshot = project_snapshot or {}
    meta = project_meta or {}
    levels = snapshot.get("levels") if isinstance(snapshot.get("levels"), list) else []
    grids = snapshot.get("grids") if isinstance(snapshot.get("grids"), list) else []
    rooms = snapshot.get("rooms") if isinstance(snapshot.get("rooms"), list) else []
    walls = snapshot.get("walls") if isinstance(snapshot.get("walls"), list) else []
    slabs = snapshot.get("slabs") if isinstance(snapshot.get("slabs"), list) else []
    doors = snapshot.get("doors") if isinstance(snapshot.get("doors"), list) else []
    windows = snapshot.get("windows") if isinstance(snapshot.get("windows"), list) else []
    guides = snapshot.get("guides") if isinstance(snapshot.get("guides"), list) else []
    floor_label = str(levels[0].get("name") if levels else "Nivel 01")
    requested = requested_outputs or ["floor_plan", "section", "elevation", "sheet"]
    generated_at = _now_iso()
    artifact_id = f"{project_id}_{revision_id}_{uuid.uuid4().hex[:6]}"
    legend_items = _automatic_legend_items(
        {
            "levels": levels,
            "walls": walls,
            "slabs": slabs,
            "doors": doors,
            "windows": windows,
            "rooms": rooms,
            "grids": grids,
            "guides": guides,
        },
        meta,
    )
    layer_organization = _layer_organization(
        {
            "walls": walls,
            "doors": doors,
            "windows": windows,
            "rooms": rooms,
            "grids": grids,
            "guides": guides,
        }
    )

    floor_plans = [
        {
            "id": _make_id("plan"),
            "floor": floor_label,
            "title": f"Planta baixa {floor_label}",
            "scale": "1:100",
            "notes": [
                "Margem ABNT basica aplicada",
                f"Grids visiveis: {len(grids)}",
                f"Ambientes visiveis: {len(rooms)}",
            ],
        }
    ]
    sections = [
        {
            "id": _make_id("section"),
            "axis": "A",
            "title": "Corte A-A",
            "scale": "1:100",
        }
    ]
    elevations = [
        {
            "id": _make_id("elevation"),
            "orientation": "Norte",
            "title": "Fachada Norte",
            "scale": "1:100",
        }
    ]
    site_plan = [
        {
            "id": _make_id("site"),
            "title": "Implantacao orientada",
            "true_north_deg": round(float(meta.get("true_north_deg") or 0.0), 3),
            "facade_axis_deg": round(float(meta.get("facade_axis_deg") or 0.0), 3),
        }
    ]
    sheets = [
        {
            "id": _make_id("sheet"),
            "name": "Prancha A01",
            "title": "Conjunto documental MVP",
            "contents": [floor_plans[0]["id"], sections[0]["id"], elevations[0]["id"], site_plan[0]["id"]],
            "legend_items": legend_items,
            "title_block": {
                "title": "Projeto arquitetonico demonstravel",
                "visible_scale": "1:100",
                "abnt_margin_mm": 10,
                "format": "A4 vertical",
                "target_audience": "engenheiro/arquiteto pequeno escritorio",
                "revision_label": f"REV {revision_id}",
                "technical_stamp": {
                    "issue_date": generated_at[:10],
                    "sheet_status": "emitida_para_revisao",
                    "legend_mode": "snapshot_driven",
                    "layer_organization_label": " > ".join(layer_organization.get("floor_plan", [])) or "arquitetura/documentacao",
                },
            },
        }
    ]

    payload = {
        "project_id": project_id,
        "revision_id": revision_id,
        "requested_outputs": requested,
        "floor_plans": floor_plans,
        "sections": sections,
        "elevations": elevations,
        "site_plan": site_plan,
        "sheets": sheets,
        "project_meta": {
            "true_north_deg": round(float(meta.get("true_north_deg") or 0.0), 3),
            "facade_axis_deg": round(float(meta.get("facade_axis_deg") or 0.0), 3),
            "site_anchor": meta.get("site_anchor") or "project_origin",
        },
        "metadata": {
            "generated_at": generated_at,
            "style": "ABNT-tech-demo",
            "notes": "Documento gerado automaticamente em modo seguro; nao representa conformidade completa.",
            "sheet_layout": "single_sheet_a4_vertical",
            "view_hierarchy": ["floor_plan", "section", "elevation", "site_plan"],
            "layer_organization": layer_organization,
            "legend_mode": "snapshot_driven",
        },
    }

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    json_name = f"{artifact_id}.json"
    pdf_name = f"{artifact_id}.pdf"
    json_path = ARTIFACTS_DIR / json_name
    pdf_path = ARTIFACTS_DIR / pdf_name

    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    pdf_path.write_bytes(_pdf_bytes(_build_sheet_operations(payload)))

    payload["exports"] = {
        "json_path": f"documentation/{json_name}",
        "json_url": f"/vesta/artifacts/documentation/{json_name}",
        "pdf_path": f"documentation/{pdf_name}",
        "pdf_url": f"/vesta/artifacts/documentation/{pdf_name}",
    }
    return payload
