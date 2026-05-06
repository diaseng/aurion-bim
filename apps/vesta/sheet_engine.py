from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from apps.vesta.documentation_engine import generate_documentation


ROOT = Path(__file__).resolve().parents[2]
REPORT_PATH = ROOT / "docs" / "reports" / "sheet_generation_report.json"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def build_sheet_package(
    project_id: str,
    revision_id: str,
    *,
    project_snapshot: Optional[Dict[str, Any]] = None,
    project_meta: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    documentation = generate_documentation(
        project_id,
        revision_id,
        project_snapshot=project_snapshot,
        project_meta=project_meta,
    )
    sheet = (documentation.get("sheets") or [{}])[0]
    title_block = dict(sheet.get("title_block") or {})
    snapshot = project_snapshot or {}
    rooms = snapshot.get("rooms") if isinstance(snapshot.get("rooms"), list) else []
    named_rooms = [str(room.get("name")).strip() for room in rooms if str(room.get("name") or "").strip()]
    unread_room_count = max(0, len(rooms) - len(named_rooms))
    metadata = dict(documentation.get("metadata") or {})
    metadata["room_names"] = named_rooms[:12]
    metadata["readability_summary"] = {
        "room_name_count": len(named_rooms),
        "unnamed_room_count": unread_room_count,
        "visible_scale": title_block.get("visible_scale"),
        "sheet_reading_order": metadata.get("view_hierarchy") or [],
        "legend_mode": metadata.get("legend_mode"),
        "layer_organization": metadata.get("layer_organization") or {},
        "technical_stamp": title_block.get("technical_stamp") or {},
    }
    return {
        "project_id": project_id,
        "revision_id": revision_id,
        "generated_at": _now_iso(),
        "sheet_count": len(documentation.get("sheets") or []),
        "floor_plan_count": len(documentation.get("floor_plans") or []),
        "section_count": len(documentation.get("sections") or []),
        "elevation_count": len(documentation.get("elevations") or []),
        "sheet_name": sheet.get("name"),
        "title_block": title_block,
        "project_meta": dict(project_meta or {}),
        "exports": documentation.get("exports") or {},
        "metadata": metadata,
        "abnt_features": {
            "margin_mm": title_block.get("abnt_margin_mm"),
            "visible_scale": title_block.get("visible_scale"),
            "legend": bool(sheet.get("legend_items")),
            "title": title_block.get("title"),
            "technical_stamp": title_block.get("technical_stamp") or {},
        },
        "documentation": documentation,
    }


def write_sheet_generation_report(payload: Dict[str, Any]) -> Dict[str, Any]:
    report = {
        "generated_at": _now_iso(),
        "project_id": payload.get("project_id"),
        "revision_id": payload.get("revision_id"),
        "sheet_count": payload.get("sheet_count"),
        "floor_plan_count": payload.get("floor_plan_count"),
        "section_count": payload.get("section_count"),
        "elevation_count": payload.get("elevation_count"),
        "pdf_path": ((payload.get("exports") or {}).get("pdf_path")),
        "abnt_features": payload.get("abnt_features") or {},
        "style": ((payload.get("metadata") or {}).get("style")),
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    return report
