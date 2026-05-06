"""
Runtime feature flags with safe defaults.
"""

from __future__ import annotations

from typing import Dict

from apps.core.config import get_runtime_config


def get_feature_flags() -> Dict[str, bool]:
    cfg = get_runtime_config()
    flags = cfg.get("feature_flags", {})
    if not isinstance(flags, dict):
        return {
            "ENABLE_AI": True,
            "ENABLE_SIMULATION": True,
            "ENABLE_PLUGINS": True,
            "ENABLE_LICENSING_API": True,
            "ENABLE_ASAAS_BILLING": False,
        }
    return {
        "ENABLE_AI": bool(flags.get("ENABLE_AI", True)),
        "ENABLE_SIMULATION": bool(flags.get("ENABLE_SIMULATION", True)),
        "ENABLE_PLUGINS": bool(flags.get("ENABLE_PLUGINS", True)),
        "ENABLE_LICENSING_API": bool(flags.get("ENABLE_LICENSING_API", True)),
        "ENABLE_ASAAS_BILLING": bool(flags.get("ENABLE_ASAAS_BILLING", False)),
    }


def is_feature_enabled(flag_name: str, default: bool = True) -> bool:
    flags = get_feature_flags()
    normalized_name = str(flag_name or "").strip().upper()
    if not normalized_name:
        return default
    return bool(flags.get(normalized_name, default))
