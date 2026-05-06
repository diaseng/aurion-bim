from __future__ import annotations

import json
from pathlib import Path

from apps.knowledge.service import build_knowledge_summary, get_knowledge_rule


def test_knowledge_summary_activates_rules_from_manifest_sources(monkeypatch, tmp_path: Path):
    revit = tmp_path / "revit.txt"
    revit.write_text(
        "Modelar paredes, portas, janelas e camadas. Worksharing e familias hospedadas em parede.",
        encoding="utf-8",
    )
    lumine = tmp_path / "lumine.txt"
    lumine.write_text(
        "Quadros e circuitos. Dimensionamento e distribuicao de cargas com circuito e quadro.",
        encoding="utf-8",
    )
    promob = tmp_path / "promob.txt"
    promob.write_text(
        "Biblioteca de modulos. Ambiente 3D. Cozinha e banheiro com arrastar e materiais.",
        encoding="utf-8",
    )

    manifest = tmp_path / "knowledge_sources.json"
    manifest.write_text(
        json.dumps(
            {
                "sources": [
                    {"source_id": "revit_pdf", "name": "Revit", "type": "txt", "path": str(revit)},
                    {"source_id": "lumine_pdf", "name": "Lumine", "type": "txt", "path": str(lumine)},
                    {"source_id": "promob_pdf", "name": "Promob", "type": "txt", "path": str(promob)},
                    {"source_id": "edificius_playlist", "name": "Playlist", "type": "youtube_playlist", "url": "https://youtube.com/playlist?list=test"},
                ]
            },
            ensure_ascii=True,
        ),
        encoding="utf-8",
    )
    monkeypatch.setenv("AURION_KNOWLEDGE_SOURCE_MANIFEST", str(manifest))

    summary = build_knowledge_summary()

    assert summary["source_count"] == 4
    assert any(source["status"] == "loaded" for source in summary["sources"])
    revit_rule = get_knowledge_rule("revit.parametric_hosting")
    assert revit_rule["activation_score"] > 0
    assert "revit_pdf" in revit_rule["matched_sources"]

    workflow_names = {workflow["name"] for workflow in summary["workflows"]}
    assert "Modelar -> analisar -> revisar -> corrigir" in workflow_names
    preset_ids = {preset["item_id"] for preset in summary["presets"]}
    assert "preset-door-standard-br" in preset_ids
