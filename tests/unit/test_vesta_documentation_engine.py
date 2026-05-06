from __future__ import annotations

import json
from pathlib import Path

from apps.vesta.documentation_engine import generate_documentation


def test_generate_documentation_creates_sheet_like_pdf(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    payload = generate_documentation(
        "PROJECT_DEMO",
        "r0002",
        project_snapshot={
            "levels": [{"id": "L1", "name": "Nivel 01", "elevation_m": 0}],
            "grids": [{"id": "A", "axis": "X", "x1": 0, "y1": 0, "x2": 0, "y2": 8}],
            "rooms": [{"id": "ROOM_1", "level_id": "L1", "name": "Sala", "polygon": [[0, 0], [4, 0], [4, 4], [0, 4]]}],
        },
    )

    assert payload["metadata"]["style"] == "ABNT-tech-demo"
    assert payload["sheets"][0]["title_block"]["visible_scale"] == "1:100"
    assert len(payload["sheets"][0]["legend_items"]) >= 3

    pdf_path = Path(__file__).resolve().parents[2] / "apps" / "vesta" / "artifacts" / "documentation" / Path(payload["exports"]["pdf_path"]).name
    json_path = Path(__file__).resolve().parents[2] / "apps" / "vesta" / "artifacts" / "documentation" / Path(payload["exports"]["json_path"]).name

    assert pdf_path.exists() is True
    assert pdf_path.read_bytes().startswith(b"%PDF-1.4")
    assert json_path.exists() is True
    json_payload = json.loads(json_path.read_text(encoding="utf-8"))
    assert json_payload["sheets"][0]["title_block"]["format"] == "A4 vertical"
