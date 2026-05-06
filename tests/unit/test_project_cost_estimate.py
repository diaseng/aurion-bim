from __future__ import annotations

import importlib.util
import os
import sys
import uuid
from pathlib import Path

from fastapi.testclient import TestClient

from apps.core.project_model import project_manager
from apps.core.revisions import RevisionManager
from apps.engines.structural import upsert_structural_analysis


def _load_saturno_app(tmpdir: Path):
    project_root = Path(__file__).resolve().parents[2]
    saturno_dir = project_root / "apps" / "saturno"
    libs_dir = project_root / "libs"
    if str(saturno_dir) not in sys.path:
        sys.path.insert(0, str(saturno_dir))
    if str(libs_dir) not in sys.path:
        sys.path.insert(0, str(libs_dir))

    os.environ["AURION_DATA_DIR"] = str(tmpdir)

    module_name = f"engine_saturno_app_{uuid.uuid4().hex}"
    spec = importlib.util.spec_from_file_location(module_name, str(saturno_dir / "engine_saturno_app.py"))
    if spec is None or spec.loader is None:
        raise RuntimeError("Unable to load Saturno app")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module._reset_singletons()
    return module.app


def test_cost_estimate_from_project_uses_revision_aware_elements(monkeypatch, tmp_path):
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))

    project_id = "PROJECT_COST_ESTIMATE"
    if project_manager.get_project(project_id) is None:
        project_manager.create_project(project_id, "Project Cost Estimate")
    revision_id = RevisionManager(project_id).create_revision(
        description="project cost",
        created_by="unit-test",
    ).revision_id

    upsert_structural_analysis(
        project_id,
        revision_id,
        {
            "id": "STR_COST",
            "columns": [
                {"id": "COL_COST", "position": [0, 0, 0], "width_m": 0.3, "depth_m": 0.3, "height_m": 3.0}
            ],
            "beams": [
                {"id": "BEAM_COST", "start": [0, 0, 3], "end": [5, 0, 3], "width_m": 0.25, "height_m": 0.45}
            ],
            "foundations": [],
        },
    )

    client = TestClient(_load_saturno_app(tmp_path))
    response = client.post(
        "/cost/estimate/from-project",
        json={
            "project_id": project_id,
            "revision_id": revision_id,
            "month": "2026-03",
            "uf": "SP",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["ok"] is True
    assert payload["project_id"] == project_id
    assert payload["revision_id"] == revision_id
    assert payload["total_cost"] > 0
    assert payload["discipline_totals"]["structural"]["priced_count"] >= 1
    assert any(item["sinapi_code"] == "SINAPI_002" for item in payload["elements"])
