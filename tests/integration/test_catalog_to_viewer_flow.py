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


def test_catalog_to_viewer_flow_with_analysis_and_frontend_contract(monkeypatch, tmp_path):
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
    orchestrator_app = _load_app(tmp_path, "apps/orchestrator/orchestrator_app.py", "catalog_viewer_orchestrator")
    client = TestClient(orchestrator_app)

    project_id = "CATALOG_VIEWER_FLOW"
    create_project = client.post(
        "/projects",
        json={
            "project_id": project_id,
            "name": "Catalog Viewer Flow",
            "description": "product polish integration",
        },
    )
    assert create_project.status_code == 200

    revision = client.post(
        f"/projects/{project_id}/revisions/create",
        json={"description": "catalog viewer bootstrap", "created_by": "integration-test"},
    )
    assert revision.status_code == 200
    revision_id = revision.json()["revision_id"]

    catalog = client.get("/catalog/items", params={"discipline": "electrical"})
    assert catalog.status_code == 200
    catalog_payload = catalog.json()
    assert catalog_payload["count"] >= 1
    outlet_item = next(item for item in catalog_payload["items"] if item["proxy_type"] == "electrical-fixture")

    marketplace = client.get("/catalog/marketplace", params={"discipline": "electrical"})
    assert marketplace.status_code == 200

    modules = client.get("/system/modules")
    assert modules.status_code == 200
    modules_payload = modules.json()
    assert "legacy_modules" in modules_payload
    assert {item["module_id"] for item in modules_payload["legacy_modules"]} == {
        "vulcano",
        "netuno",
        "jupiter",
        "lares",
    }

    point_create = client.post(
        f"/projects/{project_id}/revisions/{revision_id}/electrical/points",
        json={
            "id": "PNT_CATALOG",
            "point_type": outlet_item["default_parameters"]["point_type"],
            "position": [0.0, 0.0, 0.3],
            "power_w": 3500,
            "voltage_v": 127,
            "circuit_id": "CIR_CATALOG",
        },
    )
    assert point_create.status_code == 200

    circuit_create = client.post(
        f"/projects/{project_id}/revisions/{revision_id}/electrical/circuits",
        json={"id": "CIR_CATALOG", "path_start": [0, 0, 2.6], "path_end": [4, 0, 2.6]},
    )
    assert circuit_create.status_code == 200

    element_update = client.post(
        f"/projects/{project_id}/revisions/{revision_id}/elements/update",
        json={
            "element_id": "PNT_CATALOG",
            "discipline": "electrical",
            "position": [2.0, 1.0, 0.4],
            "parameters": {"power_w": 4200, "circuit_id": "CIR_CATALOG"},
        },
    )
    assert element_update.status_code == 200
    assert element_update.json()["discipline"] == "electrical"

    analysis = client.get(f"/projects/{project_id}/revisions/{revision_id}/analysis/electrical")
    assert analysis.status_code == 200
    analysis_payload = analysis.json()
    assert "warnings" in analysis_payload

    interior_analysis = client.get(f"/projects/{project_id}/revisions/{revision_id}/analysis/interior")
    assert interior_analysis.status_code == 200

    project_root = Path(__file__).resolve().parents[2]
    catalog_api_text = (project_root / "frontend" / "src" / "api" / "catalog.ts").read_text(encoding="utf-8")
    discipline_api_text = (project_root / "frontend" / "src" / "api" / "disciplineEngines.ts").read_text(encoding="utf-8")
    catalog_panel_text = (project_root / "frontend" / "src" / "modules" / "catalog" / "CatalogPanel.tsx").read_text(encoding="utf-8")
    catalog_card_text = (project_root / "frontend" / "src" / "modules" / "catalog" / "CatalogItemCard.tsx").read_text(encoding="utf-8")
    collaboration_api_text = (project_root / "frontend" / "src" / "api" / "collaboration.ts").read_text(encoding="utf-8")
    inspector_text = (project_root / "frontend" / "src" / "modules" / "viewer" / "ElementInspectorPanel.tsx").read_text(encoding="utf-8")
    workspace_text = (project_root / "frontend" / "src" / "modules" / "shared" / "DisciplineWorkspace.tsx").read_text(encoding="utf-8")
    viewer_text = (project_root / "frontend" / "src" / "components" / "viewer" / "BIMViewer.tsx").read_text(encoding="utf-8")
    sidebar_text = (project_root / "frontend" / "src" / "components" / "layout" / "Sidebar.tsx").read_text(encoding="utf-8")

    assert "/catalog/items" in catalog_api_text
    assert "/catalog/marketplace" in catalog_api_text
    assert "/projects/${projectId}/revisions/${revisionId}/elements/update" in discipline_api_text
    assert "/projects/${projectId}/revisions/${revisionId}/analysis/electrical" in discipline_api_text
    assert "/projects/${projectId}/revisions/${revisionId}/analysis/interior" in discipline_api_text
    assert "/projects/${projectId}/collaboration/lock" in collaboration_api_text
    # draggable lives on the extracted card component rendered by the panel
    assert "draggable" in catalog_card_text
    assert "marketplace pronto" in catalog_panel_text
    assert "Update Element" in inspector_text
    assert "Catalog" in workspace_text
    assert "Analysis" in workspace_text
    assert "Inserir tomada" in workspace_text
    assert "Criar circuito automaticamente" in workspace_text
    assert "Gerar rede hidraulica" in workspace_text
    assert "Criar parede com composicao" in workspace_text
    assert "onElementSelect" in viewer_text
    assert "analysis?" in viewer_text
    assert "name: 'Structural'" in sidebar_text
    assert "name: 'Hydraulic'" in sidebar_text
    assert "name: 'Electrical'" in sidebar_text
    assert "name: 'Interior'" in sidebar_text
    assert "name: 'Mercurio'" in sidebar_text
    assert "name: 'Saturno'" in sidebar_text
    assert "name: 'Vulcano'" not in sidebar_text
    assert "name: 'Netuno'" not in sidebar_text
    assert "name: 'Jupiter'" not in sidebar_text
    assert "name: 'Lares'" not in sidebar_text
