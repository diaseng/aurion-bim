"""
Aurion SaaS Configuration

Centralized configuration for SaaS features.
"""

from __future__ import annotations

import os
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from aurion_core.paths import get_aurion_data_dir


FEATURE_FLAG_DEFAULTS = {
    "ENABLE_AI": True,
    "ENABLE_SIMULATION": True,
    "ENABLE_PLUGINS": True,
    "ENABLE_LICENSING_API": True,
    "ENABLE_ASAAS_BILLING": False,
}
FEATURE_FLAG_KEYS = tuple(FEATURE_FLAG_DEFAULTS.keys())
ENV_ALIASES = {
    "development": "dev",
    "dev": "dev",
    "staging": "staging",
    "stage": "staging",
    "production": "prod",
    "prod": "prod",
}


class SaaSConfig:
    """SaaS configuration settings."""

    def __init__(self):
        """Initialize SaaS configuration."""
        self.aurion_data_dir = get_aurion_data_dir()

        # Tenant settings
        self.tenants_dir = self.aurion_data_dir / "tenants"

        # Audit settings
        self.audit_dir = self.aurion_data_dir / "audit"
        self.audit_enabled = os.getenv("AURION_AUDIT_ENABLED", "true").lower() == "true"
        self.audit_path = Path(os.getenv("AURION_AUDIT_PATH", str(self.audit_dir))).expanduser()

        # Auth settings
        self.auth_keys_file = self.aurion_data_dir / "auth_keys.json"
        self.auth_required = os.getenv("AURION_AUTH_REQUIRED", "false").lower() == "true"
        self.admin_token = os.getenv("AURION_ADMIN_TOKEN", "").strip()
        self.env_name = normalize_environment(os.getenv("AURION_ENV", "dev"))
        self.feature_flags_raw = os.getenv("AURION_FEATURE_FLAGS", "").strip()
        self.feature_flags = resolve_feature_flags_for_env(self.env_name)

        # Engine settings
        self.available_engines = self._get_available_engines()

    def _get_available_engines(self) -> List[str]:
        """Get list of available engines from apps directory."""
        # This would be better as a registry, but for now scan apps dir
        apps_dir = Path(__file__).parent.parent
        engines = []

        # Common engine names (could be made configurable)
        potential_engines = [
            "saturno", "vesta", "atlas", "chronos", "gaia", "hermes",
            "netuno", "vulcano", "apolo", "flora", "jupiter", "lares",
            "mercurio", "minerva", "naiade", "orchestrator", "stadium", "topos"
        ]

        for engine in potential_engines:
            engine_dir = apps_dir / engine
            if engine_dir.exists() and engine_dir.is_dir():
                engines.append(engine)

        return sorted(engines)

    def get_tenant_dir(self, tenant_id: str) -> Path:
        """Get tenant directory path."""
        return self.tenants_dir / tenant_id

    def get_tenant_engine_dir(self, tenant_id: str, engine_name: str) -> Path:
        """Get tenant-specific engine directory."""
        return self.get_tenant_dir(tenant_id) / engine_name

    def ensure_tenant_dirs(self, tenant_id: str) -> None:
        """Ensure tenant directories exist."""
        from apps.core.tenants import ensure_tenant_dirs
        ensure_tenant_dirs(tenant_id, *self.available_engines)


def _parse_bool(value: Any, default: bool = True) -> bool:
    if value is None:
        return default
    text = str(value).strip().lower()
    if not text:
        return default
    if text in {"1", "true", "yes", "on"}:
        return True
    if text in {"0", "false", "no", "off"}:
        return False
    return default


def normalize_environment(env_name: Optional[str]) -> str:
    raw = (env_name or "").strip().lower()
    if not raw:
        return "dev"
    return ENV_ALIASES.get(raw, "dev")


def _parse_feature_flag_map(raw: Optional[str], include_defaults: bool) -> Dict[str, bool]:
    parsed: Dict[str, bool] = {}
    if include_defaults:
        parsed = dict(FEATURE_FLAG_DEFAULTS)

    text = (raw or "").strip()
    if not text:
        return parsed

    if text.startswith("{"):
        try:
            data = json.loads(text)
            if isinstance(data, dict):
                for key, value in data.items():
                    normalized_key = str(key).strip().upper()
                    if normalized_key in FEATURE_FLAG_KEYS:
                        parsed[normalized_key] = _parse_bool(
                            value,
                            default=parsed.get(normalized_key, True),
                        )
            return parsed
        except Exception:
            return parsed

    parts = [part.strip() for part in text.split(",") if part.strip()]
    for part in parts:
        if "=" not in part:
            continue
        key, value = part.split("=", 1)
        normalized_key = key.strip().upper()
        if normalized_key in FEATURE_FLAG_KEYS:
            parsed[normalized_key] = _parse_bool(
                value,
                default=parsed.get(normalized_key, True),
            )
    return parsed


def parse_feature_flags(raw_value: Optional[str]) -> Dict[str, bool]:
    """
    Parse feature flag payload from environment.

    Accepted formats:
    - JSON object: {"ENABLE_AI": true, "ENABLE_SIMULATION": false}
    - CSV pairs: ENABLE_AI=true,ENABLE_SIMULATION=false
    """
    return _parse_feature_flag_map(raw_value, include_defaults=True)


def parse_feature_flag_overrides(raw_value: Optional[str]) -> Dict[str, bool]:
    """Parse only explicitly provided feature flags (no defaults injected)."""
    return _parse_feature_flag_map(raw_value, include_defaults=False)


def resolve_feature_flags_for_env(env_name: Optional[str]) -> Dict[str, bool]:
    """
    Resolve effective feature flags using environment rollout policy:
    defaults -> AURION_FEATURE_FLAGS -> AURION_FEATURE_FLAGS_<ENV>.
    """
    normalized_env = normalize_environment(env_name)
    resolved = dict(FEATURE_FLAG_DEFAULTS)

    global_overrides = parse_feature_flag_overrides(os.getenv("AURION_FEATURE_FLAGS", ""))
    resolved.update(global_overrides)

    env_var_name = f"AURION_FEATURE_FLAGS_{normalized_env.upper()}"
    env_overrides = parse_feature_flag_overrides(os.getenv(env_var_name, ""))
    resolved.update(env_overrides)

    return resolved


def get_runtime_config() -> Dict[str, Any]:
    """
    Runtime deploy configuration snapshot with safe fallbacks.
    """
    aurion_data_dir = get_aurion_data_dir()
    audit_path = Path(
        os.getenv("AURION_AUDIT_PATH", str(aurion_data_dir / "audit"))
    ).expanduser()
    backup_path = Path(
        os.getenv("AURION_BACKUP_PATH", str(aurion_data_dir / "backups"))
    ).expanduser()
    normalized_env = normalize_environment(os.getenv("AURION_ENV", "dev"))
    feature_flags = resolve_feature_flags_for_env(normalized_env)
    env_override_var = f"AURION_FEATURE_FLAGS_{normalized_env.upper()}"

    return {
        "aurion_env": normalized_env,
        "admin_token_configured": bool(os.getenv("AURION_ADMIN_TOKEN", "").strip()),
        "asaas_base_url": os.getenv("ASAAS_BASE_URL", "").strip() or "https://api.asaas.com/v3",
        "asaas_api_key_configured": bool(os.getenv("ASAAS_API_KEY", "").strip()),
        "audit_path": str(audit_path),
        "backup_path": str(backup_path),
        "feature_flags": feature_flags,
        "feature_flags_policy": {
            "global_override_var": "AURION_FEATURE_FLAGS",
            "environment_override_var": env_override_var,
            "environment": normalized_env,
        },
    }


# Global config instance
_saas_config = None


def get_saas_config() -> SaaSConfig:
    """Get the global SaaS config instance."""
    global _saas_config
    if _saas_config is None:
        _saas_config = SaaSConfig()
    return _saas_config
