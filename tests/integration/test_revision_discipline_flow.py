from __future__ import annotations

import importlib.util
import os
import uuid
from pathlib import Path

from fastapi.testclient import TestClient


def _load_app(tmpdir: Path, rel_file: str, module_prefix: str):
    project_root = Path(__file__).resolve().parents[2]
    os.environ["AURION_DATA_DIR"] = str(tmpdir)

    module_name = f"{module_prefix}_{uuid.uuid4().hex}"
    spec = importlib.util.spec_from_file_location(module_name, str(project_root / rel_file))
    if spec is None or spec.loader is None:
      raise RuntimeError(f"Unable to load module from {rel_file}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.app


def test_revision_discipline_flow_with_review_and_frontend_contract(monkeypatch, tmp_path):
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
    orchestrator_app = _load_app(tmp_path, "apps/orchestrator/orchestrator_app.py", "discipline_orchestrator")
    client = TestClient(orchestrator_app)

    project_id = "DISCIPLINE_REVIEW_FLOW"
    create_project = client.post(
        "/projects",
        json={
            "project_id": project_id,
            "name": "Discipline Review Flow",
            "description": "revision aware discipline integration",
        },
    )
    assert create_project.status_code == 200

    revision = client.post(
        f"/projects/{project_id}/revisions/create",
        json={"description": "discipline bootstrap", "created_by": "integration-test"},
    )
    assert revision.status_code == 200
    revision_id = revision.json()["revision_id"]

    electrical = client.post(
        f"/projects/{project_id}/revisions/{revision_id}/electrical/circuits",
        json={"id": "CIR_FLOW", "panel_id": "PANEL_MAIN", "path_start": [0, 0, 2.6], "path_end": [4, 0, 2.6]},
    )
    assert electrical.status_code == 200

    point = client.post(
        f"/projects/{project_id}/revisions/{revision_id}/electrical/points",
        json={"id": "PNT_FLOW", "point_type": "outlet", "position": [1, 0, 0.3], "power_w": 220, "circuit_id": "CIR_FLOW"},
    )
    assert point.status_code == 200

    conduit = client.post(
        f"/projects/{project_id}/revisions/{revision_id}/electrical/condutos",
        json={"id": "CDT_FLOW", "start": [0, 0, 2.6], "end": [4, 0, 2.6], "diameter_mm": 25, "circuit_id": "CIR_FLOW"},
    )
    assert conduit.status_code == 200

    dimensioning = client.post(
        f"/projects/{project_id}/revisions/{revision_id}/electrical/dimensioning",
        json={},
    )
    assert dimensioning.status_code == 200
    assert dimensioning.json()["dimensioning_runs"][0]["circuit_id"] == "CIR_FLOW"

    hydraulic = client.post(
        f"/projects/{project_id}/revisions/{revision_id}/hydraulic/network",
        json={
            "id": "HYD_FLOW",
            "segments": [{"id": "PIPE_FLOW", "start": [0, 0, 0], "end": [5, 0, 0], "diameter_mm": 32, "flow_lpm": 10}],
            "reservoirs": [{"id": "RES_FLOW", "position": [0, 0, 3], "capacity_l": 1000, "elevation_m": 3}],
            "pumps": [{"id": "PUMP_FLOW", "position": [0, 0, 0], "flow_rate_m3h": 2.5, "head_m": 12, "power_kw": 0.75}],
            "fixtures": [{"id": "FXT_FLOW", "fixture_type": "tap", "position": [5, 0, 0], "flow_lpm": 10}],
        },
    )
    assert hydraulic.status_code == 200

    structural = client.post(
        f"/projects/{project_id}/revisions/{revision_id}/structural/analysis",
        json={
            "id": "STR_FLOW",
            "columns": [{"id": "COL_FLOW", "position": [0, 0, 0], "width_m": 0.3, "depth_m": 0.3, "height_m": 3}],
            "beams": [{"id": "BEAM_FLOW", "start": [0, 0, 3], "end": [5, 0, 3], "width_m": 0.25, "height_m": 0.45}],
            "foundations": [{"id": "FND_FLOW", "position": [0, 0, -0.6], "width_m": 1.2, "depth_m": 1.2, "height_m": 0.6}],
        },
    )
    assert structural.status_code == 200
    assert structural.json()["summary"]["electrical_impact_count"] >= 3

    interior = client.post(
        f"/projects/{project_id}/revisions/{revision_id}/interior/layout",
        json={
            "id": "INT_FLOW",
            "space_id": "LIVING_01",
            "furniture": [{"id": "FURN_FLOW", "type": "sofa", "position": [1.5, 1.0, 0], "dimensions": [1.8, 0.9, 0.85]}],
            "zones": [{"id": "ZONE_FLOW", "name": "LIVING_01", "origin": [0, 0, 0], "width_m": 5, "depth_m": 4}],
            "recommendations": ["Manter faixa de circulacao livre"],
        },
    )
    assert interior.status_code == 200

    review_comment = client.post(
        f"/projects/{project_id}/reviews/comments",
        json={
            "revision_id": revision_id,
            "discipline": "electrical",
            "element_id": "PNT_FLOW",
            "author": "alice",
            "author_name": "Alice",
            "reviewer": "coord",
            "message": "Validar circuito e tomada desta revisao.",
        },
    )
    assert review_comment.status_code == 200
    assert review_comment.json()["comment"]["highlightable"] is True

    approve = client.post(
        f"/projects/{project_id}/reviews/approve",
        json={
            "revision_id": revision_id,
            "discipline": "electrical",
            "reviewer": "coord",
            "reviewer_name": "Coordinator",
            "message": "Revisao eletrica aprovada.",
        },
    )
    assert approve.status_code == 200
    assert approve.json()["review"]["status"] == "approved"

    summary = client.get(f"/projects/{project_id}/reviews")
    assert summary.status_code == 200
    review_summary = summary.json()
    assert review_summary["review_count"] >= 1
    assert review_summary["reviews"][0]["highlighted_element_ids"] == ["PNT_FLOW"]

    project_root = Path(__file__).resolve().parents[2]
    api_text = (project_root / "frontend" / "src" / "api" / "disciplineEngines.ts").read_text(encoding="utf-8")
    router_text = (project_root / "frontend" / "src" / "app" / "ModuleRouter.tsx").read_text(encoding="utf-8")
    sidebar_text = (project_root / "frontend" / "src" / "components" / "layout" / "Sidebar.tsx").read_text(encoding="utf-8")
    hub_config = (project_root / "frontend" / "src" / "modules" / "productHubConfig.ts").read_text(encoding="utf-8")
    viewer_text = (project_root / "frontend" / "src" / "components" / "viewer" / "BIMViewer.tsx").read_text(encoding="utf-8")

    assert "/projects/${projectId}/revisions/${revisionId}/electrical/circuits" in api_text
    assert "/projects/${projectId}/revisions/${revisionId}/hydraulic/network" in api_text
    assert "/projects/${projectId}/revisions/${revisionId}/structural/analysis" in api_text
    assert "/projects/${projectId}/revisions/${revisionId}/interior/layout" in api_text
    assert "case 'electrical':" in router_text
    assert "case 'hydraulic':" in router_text
    assert "case 'structural':" in router_text
    assert "case 'interior':" in router_text
    assert "id: 'electrical'" in sidebar_text
    assert "id: 'hydraulic'" in sidebar_text
    assert "id: 'structural'" in sidebar_text
    assert "id: 'interior'" in sidebar_text
    assert "targetModule: 'electrical'" in hub_config
    assert "targetModule: 'hydraulic'" in hub_config
    assert "targetModule: 'structural'" in hub_config
    assert "targetModule: 'interior'" in hub_config
    assert "normalized === 'electrical-point'" in viewer_text
    assert "normalized === 'circuit'" in viewer_text
    assert "normalized === 'hydraulic-fixture'" in viewer_text
