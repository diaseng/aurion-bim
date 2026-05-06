from __future__ import annotations

import json
import os
from copy import deepcopy
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping

from apps.core.project_model import utc_now_iso

from .pdf_parser import extract_source_text, summarize_source_text


ROOT = Path(__file__).resolve().parents[2]
PACKAGE_ROOT = Path(__file__).resolve().parent
DEFAULT_EXTERNAL_SOURCE_DIR = Path(
    os.environ.get("AURION_KNOWLEDGE_SOURCE_DIR", ROOT / "external_sources" / "knowledge")
)
DEFAULT_PLAYLIST_URL = "https://youtube.com/playlist?list=PLuMT1MGjhVRgSjQ160sqcqDI0cKMBhpOU"

WORKFLOW_PATTERNS = [
    r"criando o projeto",
    r"lan[çc]amento das vigas",
    r"lan[çc]amento das lajes",
    r"lan[çc]amento das colunas",
    r"rede de alimenta[çc][ãa]o",
    r"dimensionamento",
    r"biblioteca de m[óo]dulos",
    r"ambiente 3d",
    r"quadro[s]? e circuito[s]?",
    r"worksharing",
]

KEYWORD_GROUPS = {
    "parametric_architecture": ["parede", "porta", "janela", "camadas", "telhado", "família", "familia"],
    "structural_launch": ["pilares", "vigas", "lajes", "fundação", "fundacoes", "processamento"],
    "hydraulic_networks": ["rede", "coluna", "tubulação", "tubulacao", "pressão", "dimensionamento"],
    "commercial_interiors": ["cozinha", "banheiro", "quarto", "biblioteca", "ambiente", "arrastar"],
    "electrical_design": ["circuito", "quadro", "carga", "dimensionamento", "distribuição", "distribuicao"],
}


def _load_json(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _default_source_manifest() -> List[Dict[str, Any]]:
    return [
        {
            "source_id": "revit_pdf",
            "name": "Apostila Revit",
            "vendor": "Revit",
            "type": "pdf",
            "path": str(DEFAULT_EXTERNAL_SOURCE_DIR / "ApostilaRevit3ed.pdf"),
        },
        {
            "source_id": "altoqi_structural_pdf",
            "name": "Curso Eberick / QiBuilder Basico",
            "vendor": "AltoQi",
            "type": "pdf",
            "path": str(DEFAULT_EXTERNAL_SOURCE_DIR / "Curso-Eberick-e-QiBuilder-Básico.pdf"),
        },
        {
            "source_id": "altoqi_hydros_pdf",
            "name": "Curso Hydros",
            "vendor": "AltoQi",
            "type": "pdf",
            "path": str(DEFAULT_EXTERNAL_SOURCE_DIR / "CURSO-HYDROS-V-4.pdf"),
        },
        {
            "source_id": "promob_pdf",
            "name": "Manual Promob",
            "vendor": "Promob",
            "type": "pdf",
            "path": str(DEFAULT_EXTERNAL_SOURCE_DIR / "manual-treinamento-promob.pdf"),
        },
        {
            "source_id": "lumine_pdf",
            "name": "Apostila Lumine",
            "vendor": "Lumine",
            "type": "pdf",
            "path": str(DEFAULT_EXTERNAL_SOURCE_DIR / "tutorial elétrico 270 págs - Lumine - Desbloqueado.pdf"),
        },
        {
            "source_id": "edificius_playlist",
            "name": "Workflow Playlist",
            "vendor": "Edificius",
            "type": "youtube_playlist",
            "url": DEFAULT_PLAYLIST_URL,
        },
    ]


def _source_manifest() -> List[Dict[str, Any]]:
    manifest_raw = os.environ.get("AURION_KNOWLEDGE_SOURCE_MANIFEST", "").strip()
    manifest_path = Path(manifest_raw) if manifest_raw else None
    if manifest_path and manifest_path.exists():
        payload = _load_json(manifest_path)
        sources = payload.get("sources") if isinstance(payload.get("sources"), list) else []
        return [dict(source) for source in sources if isinstance(source, Mapping)]
    return _default_source_manifest()


def _load_pack(path: Path, key: str) -> List[Dict[str, Any]]:
    payload = _load_json(path)
    entries = payload.get(key) if isinstance(payload.get(key), list) else []
    return [dict(entry) for entry in entries if isinstance(entry, Mapping)]


@lru_cache(maxsize=1)
def _load_packaged_source_summaries() -> List[Dict[str, Any]]:
    payload = _load_json(PACKAGE_ROOT / "knowledge_sources" / "default.json")
    entries = payload.get("sources") if isinstance(payload.get("sources"), list) else []
    return [dict(entry) for entry in entries if isinstance(entry, Mapping)]


def _activate_entry(entry: Mapping[str, Any], source_summaries: Mapping[str, Dict[str, Any]]) -> Dict[str, Any]:
    activated = deepcopy(dict(entry))
    source_ids = [str(item) for item in activated.get("source_ids", []) if str(item).strip()]
    matched_sources: List[str] = []
    activation_score = 0
    for source_id in source_ids:
        summary = source_summaries.get(source_id) or {}
        keyword_hits = summary.get("keyword_hits") if isinstance(summary.get("keyword_hits"), dict) else {}
        if keyword_hits:
            matched_sources.append(source_id)
            activation_score += sum(int(value) for value in keyword_hits.values())
    activated["matched_sources"] = matched_sources
    activated["activation_score"] = activation_score
    return activated


def _load_source_summaries() -> List[Dict[str, Any]]:
    manifest_raw = os.environ.get("AURION_KNOWLEDGE_SOURCE_MANIFEST", "").strip()
    parse_default_sources = os.environ.get("AURION_KNOWLEDGE_PARSE_DEFAULT_SOURCES", "").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }
    if not manifest_raw and not parse_default_sources:
        return deepcopy(_load_packaged_source_summaries())

    summaries: List[Dict[str, Any]] = []
    for source in _source_manifest():
        source_type = str(source.get("type") or "").strip().lower()
        if source_type == "youtube_playlist":
            summaries.append(
                {
                    **source,
                    "status": "referenced",
                    "text_length": 0,
                    "workflow_hits": ["continuous modeling-review workflow"],
                    "keyword_hits": {},
                    "snippets": [
                        "Playlist externa referenciada como gatilho de workflow continuo modelar -> analisar -> revisar -> corrigir."
                    ],
                }
            )
            continue

        path = Path(str(source.get("path") or ""))
        extracted_text = extract_source_text(path)
        if not extracted_text:
            summaries.append(
                {
                    **source,
                    "status": "missing" if not path.exists() else "unreadable",
                    "text_length": 0,
                    "workflow_hits": [],
                    "keyword_hits": {},
                    "snippets": [],
                }
            )
            continue

        conceptual = summarize_source_text(
            extracted_text,
            workflow_patterns=WORKFLOW_PATTERNS,
            keyword_groups=KEYWORD_GROUPS,
        )
        summaries.append(
            {
                **source,
                "status": "loaded",
                **conceptual,
            }
        )
    return summaries


def build_knowledge_summary() -> Dict[str, Any]:
    source_summaries = _load_source_summaries()
    source_map = {str(source.get("source_id")): source for source in source_summaries}

    rules = [
        _activate_entry(entry, source_map)
        for entry in _load_pack(PACKAGE_ROOT / "knowledge_rules" / "default.json", "rules")
    ]
    workflows = [
        _activate_entry(entry, source_map)
        for entry in _load_pack(PACKAGE_ROOT / "knowledge_workflows" / "default.json", "workflows")
    ]
    presets = [
        _activate_entry(entry, source_map)
        for entry in _load_pack(PACKAGE_ROOT / "knowledge_presets" / "default.json", "presets")
    ]

    return {
        "generated_at": utc_now_iso(),
        "source_count": len(source_summaries),
        "sources": source_summaries,
        "rules": rules,
        "workflows": workflows,
        "presets": presets,
    }


def get_knowledge_rule(rule_id: str) -> Dict[str, Any]:
    normalized = str(rule_id or "").strip().lower()
    for entry in build_knowledge_summary()["rules"]:
        if str(entry.get("rule_id") or "").strip().lower() == normalized:
            return entry
    raise ValueError(f"Knowledge rule {rule_id} not found")


def get_knowledge_workflows() -> List[Dict[str, Any]]:
    return build_knowledge_summary()["workflows"]


def get_knowledge_presets() -> List[Dict[str, Any]]:
    return build_knowledge_summary()["presets"]


def _reference_existing_item(existing_items: Mapping[str, Dict[str, Any]], item_id: str) -> Dict[str, Any]:
    return deepcopy(existing_items.get(item_id) or {})


def _materialize_template_children(
    children: Iterable[Mapping[str, Any]],
    existing_items: Mapping[str, Dict[str, Any]],
) -> List[Dict[str, Any]]:
    materialized: List[Dict[str, Any]] = []
    for child in children:
        base_item = _reference_existing_item(existing_items, str(child.get("catalog_item_id") or ""))
        base_parameters = base_item.get("default_parameters", {}) if isinstance(base_item.get("default_parameters"), dict) else {}
        materialized.append(
            {
                "catalog_item_id": str(child.get("catalog_item_id") or ""),
                "quantity": int(child.get("quantity") or 1),
                "relative_position": list(child.get("relative_position") or [0.0, 0.0, 0.0]),
                "parameter_overrides": dict(child.get("parameter_overrides") or {}),
                "resolved_name": base_item.get("name"),
                "resolved_category": base_item.get("category"),
                "resolved_material_preset": base_parameters.get("material_preset"),
            }
        )
    return materialized


def build_knowledge_catalog_items(existing_items: Iterable[Mapping[str, Any]]) -> List[Dict[str, Any]]:
    existing_map = {
        str(item.get("item_id") or item.get("id") or ""): deepcopy(dict(item))
        for item in existing_items
        if isinstance(item, Mapping)
    }
    catalog_items: List[Dict[str, Any]] = []
    for preset in get_knowledge_presets():
        base_item = _reference_existing_item(existing_map, str(preset.get("base_item_id") or ""))
        default_parameters = dict(base_item.get("default_parameters") or {})
        default_parameters.update(dict(preset.get("default_parameters") or {}))
        asset_representations = dict(base_item.get("asset_representations") or {})
        preview_asset = base_item.get("preview_asset")
        placeholder = bool(preset.get("placeholder", not bool(base_item)))
        catalog_items.append(
            {
                "item_id": preset.get("item_id"),
                "name": preset.get("name"),
                "category": preset.get("category"),
                "discipline": preset.get("discipline"),
                "family_type": preset.get("family_type"),
                "version": preset.get("version", "v1"),
                "proxy_type": preset.get("proxy_type") or base_item.get("proxy_type"),
                "default_parameters": default_parameters,
                "asset_representations": asset_representations,
                "preview_asset": preview_asset,
                "tags": list(
                    dict.fromkeys(
                        [
                            *(preset.get("tags") or []),
                            "knowledge-driven",
                            str(preset.get("discipline") or ""),
                        ]
                    )
                ),
                "source_type": str(preset.get("source_type") or "native"),
                "source_ref": preset.get("source_ref") or "apps/knowledge/knowledge_presets/default.json",
                "placeholder": placeholder,
                "generation_metadata": {
                    **dict(base_item.get("generation_metadata") or {}),
                    **dict(preset.get("generation_metadata") or {}),
                    "knowledge_driven": True,
                    "template_children": _materialize_template_children(
                        preset.get("template_children") or [],
                        existing_map,
                    ),
                    "workflow_hint": preset.get("workflow_hint"),
                    "knowledge_source_ids": list(preset.get("source_ids") or []),
                },
            }
        )
    return catalog_items
