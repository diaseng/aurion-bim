from __future__ import annotations

from typing import Any, Dict, List, Set

from apps.plugins.marketplace import (
    install_plugin as marketplace_install_plugin,
    publish_plugin as marketplace_publish_plugin,
)
from apps.plugins.marketplace_core import (
    install_plugin as marketplace_core_install_plugin,
    publish_plugin as marketplace_core_publish_plugin,
    search_plugins as marketplace_core_search_plugins,
)
from apps.plugins.plugin_registry import (
    list_plugins as registry_list_plugins,
    load_plugin as registry_load_plugin,
    register_plugin as registry_register_plugin,
)
from apps.plugins.plugin_runner import run_plugin, validate_plugin
from apps.plugins.sandbox import safe_execute_plugin

DEFAULT_PLUGIN_CATALOG: List[Dict[str, Any]] = [
    {
        "name": "ifc_validator",
        "description": "Valida estrutura basica IFC antes da importacao.",
        "version": "0.1.0",
        "author": "Aurion",
        "entrypoint": "plugins.ifc_validator.run",
    },
    {
        "name": "quantities_quick_report",
        "description": "Gera relatorio resumido de quantitativos.",
        "version": "0.1.0",
        "author": "Aurion",
        "entrypoint": "plugins.quantities_quick_report.run",
    },
]

_INSTALLED_PLUGINS: Set[str] = set()
_CATALOG_SEEDED = False


def _catalog_by_name() -> Dict[str, Dict[str, Any]]:
    return {plugin["name"]: dict(plugin) for plugin in DEFAULT_PLUGIN_CATALOG}


def _ensure_catalog_seeded() -> None:
    global _CATALOG_SEEDED
    if _CATALOG_SEEDED:
        return

    registry_names = {item.get("name") for item in registry_list_plugins()}
    core_names = {item.get("name") for item in marketplace_core_search_plugins("")}

    for plugin in DEFAULT_PLUGIN_CATALOG:
        plugin_name = plugin["name"]
        if plugin_name not in registry_names:
            registry_register_plugin(
                {
                    "name": plugin_name,
                    "version": plugin["version"],
                    "entrypoint": plugin["entrypoint"],
                }
            )
            registry_names.add(plugin_name)

        marketplace_publish_plugin(
            {
                "name": plugin_name,
                "version": plugin["version"],
                "description": plugin["description"],
                "entrypoint": plugin["entrypoint"],
            }
        )

        if plugin_name not in core_names:
            marketplace_core_publish_plugin(
                {
                    "name": plugin_name,
                    "version": plugin["version"],
                    "author": plugin["author"],
                    "entrypoint": plugin["entrypoint"],
                }
            )
            core_names.add(plugin_name)

    _CATALOG_SEEDED = True


def _normalize_plugin_name(plugin_name: str) -> str:
    normalized = (plugin_name or "").strip()
    if not normalized:
        raise ValueError("plugin_name is required")
    return normalized


def _plugin_exists(plugin_name: str) -> bool:
    return registry_load_plugin(plugin_name) is not None


def list_plugins_contract() -> List[Dict[str, Any]]:
    _ensure_catalog_seeded()
    defaults = _catalog_by_name()

    rows: List[Dict[str, Any]] = []
    for item in registry_list_plugins():
        plugin_name = str(item.get("name") or "").strip()
        if not plugin_name:
            continue

        default_meta = defaults.get(plugin_name, {})
        rows.append(
            {
                "name": plugin_name,
                "description": default_meta.get("description", "Plugin sem descricao."),
                "status": "installed" if plugin_name in _INSTALLED_PLUGINS else "available",
                "version": str(item.get("version") or default_meta.get("version") or "0.1.0"),
                "entrypoint": item.get("entrypoint") or default_meta.get("entrypoint"),
            }
        )

    if not rows:
        for plugin in DEFAULT_PLUGIN_CATALOG:
            rows.append(
                {
                    "name": plugin["name"],
                    "description": plugin["description"],
                    "status": "installed" if plugin["name"] in _INSTALLED_PLUGINS else "available",
                    "version": plugin["version"],
                    "entrypoint": plugin["entrypoint"],
                }
            )

    rows.sort(key=lambda item: str(item.get("name") or ""))
    return rows


def install_plugin_contract(plugin_name: str) -> Dict[str, Any]:
    _ensure_catalog_seeded()
    normalized = _normalize_plugin_name(plugin_name)

    if not _plugin_exists(normalized):
        raise LookupError(f"Plugin '{normalized}' not found")

    installed_ok = (
        marketplace_install_plugin(normalized)
        or marketplace_core_install_plugin(normalized)
        or _plugin_exists(normalized)
    )

    if not installed_ok:
        raise RuntimeError(f"Unable to install plugin '{normalized}'")

    _INSTALLED_PLUGINS.add(normalized)
    return {"status": "installed", "plugin_name": normalized}


def execute_plugin_contract(plugin_name: str, payload: Dict[str, Any] | None = None) -> Dict[str, Any]:
    _ensure_catalog_seeded()
    normalized = _normalize_plugin_name(plugin_name)
    payload_obj = payload or {}

    if not _plugin_exists(normalized):
        raise LookupError(f"Plugin '{normalized}' not found")

    if normalized not in _INSTALLED_PLUGINS:
        raise RuntimeError(f"Plugin '{normalized}' is not installed")

    run_payload = {"plugin_name": normalized, "payload": payload_obj}
    validated = bool(validate_plugin(run_payload))
    sandbox_ok = bool(safe_execute_plugin(run_payload))
    runtime_ok = bool(run_plugin(run_payload))

    if not (validated and sandbox_ok and runtime_ok):
        raise RuntimeError(f"Plugin '{normalized}' execution failed")

    return {
        "status": "executed",
        "plugin_name": normalized,
        "result": {
            "validated": validated,
            "sandboxed": sandbox_ok,
            "runtime_ok": runtime_ok,
            "echo": payload_obj,
        },
    }
