from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, Iterable, List


ROOT = Path(__file__).resolve().parents[2]
ABNT_MATRIX_PATH = ROOT / "docs" / "ABNT_MODULE_MATRIX.json"

MODULE_ALIASES = {
    "vesta": "vesta",
    "structural": "structural",
    "vulcano": "structural",
    "electrical": "electrical",
    "jupiter": "electrical",
    "hydraulic": "hydraulic",
    "netuno": "hydraulic",
    "interior": "interior",
    "lares": "interior",
    "topos": "topos",
    "flora": "flora",
    "naiade": "naiade",
    "saturno": "saturno",
    "mercurio": "mercurio",
    "ifc": "mercurio",
    "stadium": "stadium",
    "apolo": "apolo",
    "apollo": "apolo",
    "core": "core",
    "kernel": "core",
    "kernel bim": "core",
    "editor": "editor",
    "catalog": "catalog",
    "orchestrator": "core",
    "atlas": "atlas",
    "chronos": "chronos",
    "hermes": "hermes",
    "gaia": "gaia",
    "ai": "ai",
    "minerva": "minerva",
    "urban": "urban",
    "plugins": "plugins",
    "athena": "athena",
    "hephaestus": "hephaestus",
}

GLOBAL_ISO_RULES = [
    "IFC (ISO 16739)",
    "ISO 19650",
    "ISO 12006",
    "COBie",
    "LOD 100-500",
]

GLOBAL_ABNT_BY_MODULE = {
    "vesta": ["NBR 15965", "NBR 6492", "NBR 15575", "NBR 9077"],
    "structural": ["NBR 15965", "NBR 15575"],
    "electrical": ["NBR 15965", "NBR 5410"],
    "hydraulic": ["NBR 15965", "NBR 5626"],
    "interior": ["NBR 15965", "NBR 15575"],
    "topos": ["NBR 15965"],
    "flora": ["NBR 15965"],
    "naiade": ["NBR 15965", "NBR 5626"],
    "saturno": ["NBR 15965"],
    "mercurio": ["NBR 15965"],
    "stadium": ["NBR 15965"],
    "apolo": ["NBR 15965"],
    "core": ["NBR 15965"],
    "editor": ["NBR 15965", "NBR 6492"],
    "catalog": ["NBR 15965", "NBR 15575"],
    "atlas": ["NBR 15965"],
    "chronos": ["NBR 15965"],
    "hermes": ["NBR 15965"],
    "gaia": ["NBR 15965"],
    "ai": ["NBR 15965"],
    "minerva": ["NBR 15965"],
    "urban": ["NBR 15965"],
    "plugins": ["NBR 15965"],
    "athena": ["NBR 15965"],
    "hephaestus": ["NBR 15965"],
}


def _dedupe(values: Iterable[str]) -> List[str]:
    output: List[str] = []
    for value in values:
        text = str(value or "").strip()
        if text and text not in output:
            output.append(text)
    return output


def normalize_module_id(module_id: Any) -> str:
    normalized = str(module_id or "").strip().lower()
    return MODULE_ALIASES.get(normalized, normalized)


@lru_cache(maxsize=1)
def _load_abnt_matrix() -> Dict[str, Any]:
    if not ABNT_MATRIX_PATH.exists():
        return {}
    try:
        payload = json.loads(ABNT_MATRIX_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}
    return payload if isinstance(payload, dict) else {}


def _matrix_entries(module_id: Any) -> List[Dict[str, Any]]:
    normalized = normalize_module_id(module_id)
    payload = _load_abnt_matrix()
    modules = payload.get("modules") if isinstance(payload.get("modules"), dict) else {}
    entries = modules.get(normalized)
    return [item for item in entries if isinstance(item, dict)] if isinstance(entries, list) else []


def build_compliance_summary(module_id: Any) -> Dict[str, Any]:
    normalized = normalize_module_id(module_id)
    entries = _matrix_entries(normalized)
    abnt_rules = _dedupe(
        [item.get("norm") for item in entries if item.get("norm")]
        + GLOBAL_ABNT_BY_MODULE.get(normalized, [])
    )
    iso_rules = _dedupe(GLOBAL_ISO_RULES)

    impact_on_cost = _dedupe(item.get("impact_on_cost") for item in entries if item.get("impact_on_cost"))
    impact_on_documentation = _dedupe(
        item.get("impact_on_documentation") for item in entries if item.get("impact_on_documentation")
    )
    suggestions = _dedupe(
        item.get("suggestion") or item.get("suggestion_text")
        for item in entries
        if item.get("suggestion") or item.get("suggestion_text")
    )
    affected_elements = _dedupe(
        str(value)
        for item in entries
        for value in (item.get("affected_elements") or [])
    )
    severities = _dedupe(item.get("severity") for item in entries if item.get("severity"))

    if abnt_rules and iso_rules and entries:
        compliance_status = "baseline_enforced"
    elif abnt_rules and iso_rules:
        compliance_status = "baseline_mapped"
    else:
        compliance_status = "baseline_pending"

    return {
        "module_id": normalized,
        "compliance_status": compliance_status,
        "abnt_rules_applied": abnt_rules,
        "iso_rules_applied": iso_rules,
        "impact_on_cost": " | ".join(impact_on_cost) if impact_on_cost else "Cost impact must remain traceable from model to Saturno.",
        "impact_on_documentation": (
            " | ".join(impact_on_documentation)
            if impact_on_documentation
            else "Documentation impact must remain explicit from authoring to sheets."
        ),
        "guidance": suggestions,
        "affected_elements": affected_elements,
        "severity_profile": severities,
    }


def build_compliance_detail(module_id: Any) -> Dict[str, Any]:
    normalized = normalize_module_id(module_id)
    summary = build_compliance_summary(normalized)
    entries = _matrix_entries(normalized)
    issues: List[Dict[str, Any]] = []
    for entry in entries:
        issues.append(
            {
                "norm": str(entry.get("norm") or "").strip(),
                "rule": str(entry.get("rule") or entry.get("message") or "").strip(),
                "severity": str(entry.get("severity") or "medium").strip() or "medium",
                "suggestion": str(entry.get("suggestion") or entry.get("suggestion_text") or "").strip(),
                "affected_elements": [str(item) for item in (entry.get("affected_elements") or []) if str(item).strip()],
                "impact_on_cost": str(entry.get("impact_on_cost") or summary["impact_on_cost"]).strip(),
                "impact_on_documentation": str(entry.get("impact_on_documentation") or summary["impact_on_documentation"]).strip(),
            }
        )
    return {
        "module_id": normalized,
        "rules_applied": {
            "abnt": summary["abnt_rules_applied"],
            "iso": summary["iso_rules_applied"],
        },
        "issues": issues,
        "cost_impact": summary["impact_on_cost"],
        "documentation_impact": summary["impact_on_documentation"],
        "compliance_status": summary["compliance_status"],
    }


def build_compliance_map(module_ids: Iterable[Any]) -> Dict[str, Dict[str, Any]]:
    output: Dict[str, Dict[str, Any]] = {}
    for module_id in module_ids:
        normalized = normalize_module_id(module_id)
        output[normalized] = build_compliance_summary(normalized)
    return output
