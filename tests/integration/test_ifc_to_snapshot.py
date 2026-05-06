from __future__ import annotations

import importlib.util
import os
import uuid
from pathlib import Path

from fastapi.testclient import TestClient


IFC_SAMPLE = """ISO-10303-21;
HEADER;
FILE_DESCRIPTION(('IFC test'),'2;1');
FILE_NAME('integration.ifc','2026-03-18',('user'),(''),'Aurion','Aurion','');
FILE_SCHEMA(('IFC4'));
ENDSEC;
DATA;
#1=IFCWALL('wall-guid',#0,'Parede IFC',$,$,$,$,$,.ELEMENT.);
#2=IFCDOOR('door-guid',#0,'Porta IFC',$,$,$,$,$,.ELEMENT.);
#3=IFCWINDOW('window-guid',#0,'Janela IFC',$,$,$,$,$,.ELEMENT.);
#4=IFCSLAB('slab-guid',#0,'Laje IFC',$,$,$,$,$,.ELEMENT.);
#5=IFCLIGHTFIXTURE('light-guid',#0,'Luminaria IFC',$,$,$,$,$,.ELEMENT.);
#6=IFCOUTLET('outlet-guid',#0,'Tomada IFC',$,$,$,$,$,.ELEMENT.);
#7=IFCSANITARYTERMINAL('san-guid',#0,'Sanitario IFC',$,$,$,$,$,.ELEMENT.);
#8=IFCPIPESEGMENT('pipe-guid',#0,'Pipe IFC',$,$,$,$,$,.ELEMENT.);
#9=IFCCOLUMN('column-guid',#0,'Pilar IFC',$,$,$,$,$,.ELEMENT.);
#10=IFCBEAM('beam-guid',#0,'Viga IFC',$,$,$,$,$,.ELEMENT.);
ENDSEC;
END-ISO-10303-21;
"""


def _load_app(tmpdir: Path, rel_file: str, module_prefix: str):
    project_root = Path(__file__).resolve().parents[2]
    os.environ["AURION_DATA_DIR"] = str(tmpdir)
    os.environ["AURION_UNIFIED_CATALOG_REGISTRY"] = str(tmpdir / "unified_catalog_registry.json")

    module_name = f"{module_prefix}_{uuid.uuid4().hex}"
    spec = importlib.util.spec_from_file_location(module_name, str(project_root / rel_file))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module from {rel_file}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.app


def test_ifc_import_endpoint_persists_revision_snapshots(monkeypatch, tmp_path):
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("AURION_UNIFIED_CATALOG_REGISTRY", str(tmp_path / "unified_catalog_registry.json"))

    orchestrator_app = _load_app(tmp_path, "apps/orchestrator/orchestrator_app.py", "ifc_orchestrator")
    client = TestClient(orchestrator_app)

    project_id = "IFC_SNAPSHOT_FLOW"
    create_project = client.post(
        "/projects",
        json={
            "project_id": project_id,
            "name": "IFC Snapshot Flow",
            "description": "ifc import integration",
        },
    )
    assert create_project.status_code == 200

    revision = client.post(
        f"/projects/{project_id}/revisions/create",
        json={"description": "ifc bootstrap", "created_by": "integration-test"},
    )
    assert revision.status_code == 200
    revision_id = revision.json()["revision_id"]

    import_response = client.post(
        f"/projects/{project_id}/revisions/{revision_id}/ifc/import",
        json={"filename": "integration.ifc", "ifc_content": IFC_SAMPLE, "import_name": "Integration IFC"},
    )
    assert import_response.status_code == 200
    import_payload = import_response.json()
    assert import_payload["status"] == "imported"
    assert import_payload["round_trip_ready"] is True
    assert import_payload["entity_counts"]["IFCWALL"] == 1
    assert "interior" in import_payload["snapshot_ids"]
    assert "structural" in import_payload["snapshot_ids"]
    assert "electrical" in import_payload["snapshot_ids"]
    assert "hydraulic" in import_payload["snapshot_ids"]

    interior = client.get(f"/projects/{project_id}/revisions/{revision_id}/interior/layout")
    assert interior.status_code == 200
    layouts = interior.json()["layouts"]
    wall = next(item for item in layouts[0]["furniture"] if item["type"] == "wall")
    assert wall["catalog"]["source_type"] == "ifc_imported"
    assert wall["ifc"]["entity_type"] == "IFCWALL"

    structural = client.get(f"/projects/{project_id}/revisions/{revision_id}/structural/analysis")
    assert structural.status_code == 200
    structural_payload = structural.json()["analyses"][0]
    assert any(item["ifc"]["entity_type"] == "IFCSLAB" for item in structural_payload["foundations"])
    assert any(item["ifc"]["entity_type"] == "IFCCOLUMN" for item in structural_payload["columns"])

    electrical = client.get(f"/projects/{project_id}/revisions/{revision_id}/electrical/circuits")
    assert electrical.status_code == 200
    electrical_payload = electrical.json()
    assert electrical_payload["points"]
    assert all(point["catalog"]["source_type"] == "ifc_imported" for point in electrical_payload["points"])

    hydraulic = client.get(f"/projects/{project_id}/revisions/{revision_id}/hydraulic/network")
    assert hydraulic.status_code == 200
    hydraulic_payload = hydraulic.json()["networks"][0]
    assert hydraulic_payload["fixtures"]
    assert hydraulic_payload["segments"]
