from __future__ import annotations

from pathlib import Path

from apps.catalog.catalog_service import get_catalog_item
from apps.core.project_model import project_manager
from apps.core.revisions import RevisionManager
from apps.ifc.service import import_ifc_revision


IFC_SAMPLE = """ISO-10303-21;
HEADER;
FILE_DESCRIPTION(('IFC test'),'2;1');
FILE_NAME('safe_mode.ifc','2026-03-18',('user'),(''),'Aurion','Aurion','');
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
ENDSEC;
END-ISO-10303-21;
"""


def _bootstrap_revision(monkeypatch, tmp_path: Path, project_id: str) -> str:
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("AURION_UNIFIED_CATALOG_REGISTRY", str(tmp_path / "unified_catalog_registry.json"))
    if project_manager.get_project(project_id) is None:
        project_manager.create_project(project_id, "IFC Import Test")
    revision = RevisionManager(project_id).create_revision(description="ifc", created_by="unit-test")
    return revision.revision_id


def test_ifc_import_registers_catalog_items_and_manifest(monkeypatch, tmp_path):
    project_id = "ifc_import_unit"
    revision_id = _bootstrap_revision(monkeypatch, tmp_path, project_id)

    source_path = tmp_path / "sample.ifc"
    source_path.write_text(IFC_SAMPLE, encoding="utf-8")

    payload = import_ifc_revision(
        project_id,
        revision_id,
        {
            "source_path": str(source_path),
            "import_name": "Unit IFC",
        },
    )

    assert payload["status"] == "imported"
    assert payload["round_trip_ready"] is True
    assert payload["entity_counts"]["IFCWALL"] == 1
    assert payload["discipline_counts"]["interior"] >= 3
    assert payload["discipline_counts"]["electrical"] == 2
    assert payload["discipline_counts"]["hydraulic"] == 2

    manifest = payload["manifest"]
    manifest_path = Path(manifest["manifest_path"])
    assert manifest_path.exists()
    assert manifest["catalog_item_ids"]
    assert "interior" in manifest["snapshot_ids"]
    assert "electrical" in manifest["snapshot_ids"]
    assert "hydraulic" in manifest["snapshot_ids"]

    imported_wall = next(item for item in manifest["imported_elements"] if item["entity_type"] == "IFCWALL")
    assert imported_wall["discipline"] == "interior"
    catalog_item = get_catalog_item("ifc-imported-interior-wall")
    assert catalog_item["item"]["source_type"] == "ifc_imported"
