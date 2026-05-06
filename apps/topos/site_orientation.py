from __future__ import annotations

import json
import math
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


AURION_DATA_DIR = Path(os.getenv("AURION_DATA_DIR", str(Path.cwd() / "aurion_data")))
TOPOS_DIR = AURION_DATA_DIR / "topos"
STATE_FILE = TOPOS_DIR / "site_orientation.json"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _read_state() -> Dict[str, Any]:
    if not STATE_FILE.exists():
        return {"projects": {}}
    try:
        payload = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {"projects": {}}
    return payload if isinstance(payload, dict) else {"projects": {}}


def _write_state(payload: Dict[str, Any]) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _rotation_matrix(angle_deg: float) -> List[List[float]]:
    radians = math.radians(angle_deg)
    cosine = round(math.cos(radians), 6)
    sine = round(math.sin(radians), 6)
    return [
        [cosine, -sine, 0.0],
        [sine, cosine, 0.0],
        [0.0, 0.0, 1.0],
    ]


def _cardinal(angle_deg: float) -> str:
    bands = ("north", "east", "south", "west")
    normalized = angle_deg % 360.0
    index = int(((normalized + 45.0) % 360.0) // 90.0)
    return bands[index]


def _opposite_cardinal(cardinal: Optional[str]) -> Optional[str]:
    opposites = {
        "north": "south",
        "south": "north",
        "east": "west",
        "west": "east",
    }
    return opposites.get(str(cardinal or "").lower())


class SiteTrueNorthIn(BaseModel):
    project_id: str = Field(default="default")
    true_north_deg: float = Field(default=0.0)
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    source: str = Field(default="user")


class SiteFacadeAxisIn(BaseModel):
    project_id: str = Field(default="default")
    start: List[float] = Field(default_factory=lambda: [0.0, 0.0])
    end: List[float] = Field(default_factory=lambda: [10.0, 0.0])
    true_north_deg: float = Field(default=0.0)
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    source: str = Field(default="user")


def _summary(project_id: str, facade_axis_deg: Optional[float], true_north_deg: float, latitude: Optional[float]) -> Dict[str, Any]:
    hemisphere = "southern" if latitude is not None and latitude < 0 else "northern"
    preferred_sun_face = "north" if hemisphere == "southern" else "south"
    facade_cardinal = _cardinal(facade_axis_deg or 0.0) if facade_axis_deg is not None else None
    service_face = _opposite_cardinal(preferred_sun_face)
    facade_matches_preferred = facade_cardinal == preferred_sun_face if facade_cardinal else False
    alignment_note = (
        f"Main facade already faces {preferred_sun_face}; keep primary living spaces on this side."
        if facade_matches_preferred
        else (
            f"Main facade faces {facade_cardinal}; review glazing, brise and room zoning to privilege {preferred_sun_face} exposure."
            if facade_cardinal
            else f"Draw the main facade axis to align rooms and openings toward {preferred_sun_face} exposure."
        )
    )
    solar_strategy = (
        "Prioritize balanced winter sun capture on the north facade and stronger summer shading on west/east edges."
        if hemisphere == "southern"
        else "Prioritize balanced winter sun capture on the south facade and stronger summer shading on west/east edges."
    )
    shadow_note = (
        f"Main facade faces {facade_cardinal}; prefer {preferred_sun_face}-oriented openings for balanced sun."
        if facade_cardinal
        else f"Prefer {preferred_sun_face}-oriented primary facade for balanced sun."
    )
    implantation_note = (
        f"Use {service_face} for technical yard/service access and keep the principal address on the {facade_cardinal or preferred_sun_face} side."
    )
    return {
        "project_id": project_id,
        "hemisphere": hemisphere,
        "preferred_sun_face": preferred_sun_face,
        "recommended_primary_facade": preferred_sun_face,
        "recommended_service_face": service_face,
        "facade_cardinal": facade_cardinal,
        "back_cardinal": _opposite_cardinal(facade_cardinal),
        "true_north_cardinal": _cardinal(true_north_deg),
        "solar_strategy": solar_strategy,
        "alignment_note": alignment_note,
        "implantation_note": implantation_note,
        "shadow_note": shadow_note,
    }


def set_true_north(payload: SiteTrueNorthIn) -> Dict[str, Any]:
    state = _read_state()
    project_id = str(payload.project_id or "default").strip() or "default"
    projects = state.setdefault("projects", {})
    current = dict(projects.get(project_id) or {})
    current.update(
        {
            "project_id": project_id,
            "true_north": payload.true_north_deg % 360.0,
            "project_north": 0.0,
            "latitude": payload.latitude,
            "longitude": payload.longitude,
            "source": payload.source,
            "facade_axis": current.get("facade_axis"),
            "orientation_matrix": _rotation_matrix(payload.true_north_deg),
            "updated_at": _now_iso(),
        }
    )
    current["shadow_context_summary"] = _summary(project_id, current.get("facade_axis"), current["true_north"], payload.latitude)
    current["facade_axis_relative_to_true_north_deg"] = (
        round((float(current.get("facade_axis")) - current["true_north"]) % 360.0, 3)
        if current.get("facade_axis") is not None
        else None
    )
    current["orientation_story"] = current["shadow_context_summary"].get("alignment_note")
    projects[project_id] = current
    _write_state(state)
    return current


def set_facade_axis(payload: SiteFacadeAxisIn) -> Dict[str, Any]:
    state = _read_state()
    project_id = str(payload.project_id or "default").strip() or "default"
    dx = float(payload.end[0] - payload.start[0])
    dy = float(payload.end[1] - payload.start[1])
    facade_axis = math.degrees(math.atan2(dy, dx)) % 360.0
    project_north = (payload.true_north_deg - facade_axis) % 360.0

    projects = state.setdefault("projects", {})
    current = dict(projects.get(project_id) or {})
    current.update(
        {
            "project_id": project_id,
            "true_north": payload.true_north_deg % 360.0,
            "project_north": project_north,
            "facade_axis": facade_axis,
            "facade_start": list(payload.start),
            "facade_end": list(payload.end),
            "latitude": payload.latitude,
            "longitude": payload.longitude,
            "source": payload.source,
            "orientation_matrix": _rotation_matrix(project_north),
            "updated_at": _now_iso(),
        }
    )
    current["shadow_context_summary"] = _summary(project_id, facade_axis, current["true_north"], payload.latitude)
    current["facade_axis_relative_to_true_north_deg"] = round((facade_axis - current["true_north"]) % 360.0, 3)
    current["orientation_story"] = current["shadow_context_summary"].get("alignment_note")
    projects[project_id] = current
    _write_state(state)
    return current


def get_shadow_context_preview(project_id: str, latitude: Optional[float] = None) -> Dict[str, Any]:
    state = _read_state()
    project_key = str(project_id or "default").strip() or "default"
    current = dict((state.get("projects") or {}).get(project_key) or {})
    if latitude is not None:
        current["latitude"] = latitude
    true_north = float(current.get("true_north") or 0.0)
    facade_axis = current.get("facade_axis")
    summary = _summary(project_key, facade_axis, true_north, current.get("latitude"))
    return {
        "project_id": project_key,
        "project_north": current.get("project_north", 0.0),
        "true_north": true_north,
        "facade_axis": facade_axis,
        "facade_axis_relative_to_true_north_deg": (
            round((float(facade_axis) - true_north) % 360.0, 3) if facade_axis is not None else None
        ),
        "orientation_matrix": current.get("orientation_matrix") or _rotation_matrix(current.get("project_north", 0.0)),
        "shadow_context_summary": summary,
        "orientation_story": current.get("orientation_story") or summary.get("alignment_note"),
        "generated_at": _now_iso(),
    }


def build_solar_report(project_id: str, latitude: Optional[float] = None) -> Dict[str, Any]:
    preview = get_shadow_context_preview(project_id, latitude=latitude)
    summary = preview.get("shadow_context_summary") if isinstance(preview.get("shadow_context_summary"), dict) else {}
    hemisphere = str(summary.get("hemisphere") or "southern").lower()
    preferred_face = str(summary.get("preferred_sun_face") or "north").lower()
    facade_cardinal = str(summary.get("facade_cardinal") or preferred_face).lower()
    peak_elevation = 72.0 if hemisphere == "southern" else 62.0
    hours = list(range(8, 18))
    sun_path: List[Dict[str, Any]] = []
    for hour in hours:
        progress = max(0.0, min(1.0, (hour - 6) / 12.0))
        azimuth = round(90.0 + (progress * 180.0), 3)
        elevation = round(max(4.0, math.sin(progress * math.pi) * peak_elevation), 3)
        shadow_direction = _cardinal((azimuth + 180.0) % 360.0)
        facade_bias = "balanced"
        if hour <= 10 and facade_cardinal == "east":
            facade_bias = "high"
        elif hour >= 15 and facade_cardinal == "west":
            facade_bias = "high"
        elif 11 <= hour <= 14 and facade_cardinal == preferred_face:
            facade_bias = "high"
        sun_path.append(
            {
                "hour": hour,
                "azimuth_deg": azimuth,
                "elevation_deg": elevation,
                "shadow_direction": shadow_direction,
                "facade_bias": facade_bias,
            }
        )

    morning_gain = "high" if facade_cardinal == "east" else "balanced"
    afternoon_gain = "high" if facade_cardinal == "west" else "balanced"
    preferred_gain = "high" if facade_cardinal == preferred_face else "medium"
    facade_impact = {
        "morning": morning_gain,
        "midday": preferred_gain,
        "afternoon": afternoon_gain,
        "recommended_primary_face": preferred_face,
        "current_primary_face": facade_cardinal,
    }
    return {
        "project_id": project_id,
        "generated_at": _now_iso(),
        "sun_path": sun_path,
        "facade_impact": facade_impact,
        "shadow_visualization": {
            "status": "hourly_preview_ready",
            "shadow_map_mode": "simple_hourly",
            "hours": [8, 10, 12, 14, 16],
            "story": summary.get("shadow_note"),
        },
        "orientation_story": preview.get("orientation_story"),
        "solar_strategy": summary.get("solar_strategy"),
    }
