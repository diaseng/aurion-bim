from __future__ import annotations

import json
from pathlib import Path

from tools import codex_generate_catalog


def test_codex_generate_catalog_bundle_writes_mass_catalog(monkeypatch, tmp_path):
    output_root = tmp_path / "catalog"
    monkeypatch.setattr(codex_generate_catalog, "LIBRARY_INDEX_PATH", tmp_path / "library_index.json")

    report = codex_generate_catalog.generate_catalog_bundle(output_root)

    assert report["item_count"] >= 1000
    assert report["sinapi_bound_count"] >= 700

    manifest = json.loads((output_root / "catalog.json").read_text(encoding="utf-8"))
    assert manifest["item_count"] == report["item_count"]
    assert len(manifest["items"]) == report["item_count"]

    walls_manifest = json.loads((output_root / "architecture" / "walls" / "items.json").read_text(encoding="utf-8"))
    assert walls_manifest["count"] == 80

    jobs_manifest = json.loads((output_root / "blender_jobs" / "electrical_outlets.json").read_text(encoding="utf-8"))
    assert jobs_manifest["count"] == 60

    index_payload = json.loads((tmp_path / "library_index.json").read_text(encoding="utf-8"))
    assert any(entry["catalog_id"] == "codex_catalog_sprint45_v1" for entry in index_payload["catalogs"])
