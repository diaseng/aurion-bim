"""
Aurion SaaS Tenant Management

Handles tenant-specific data isolation and directory resolution.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from aurion_core.paths import get_aurion_data_dir


def resolve_tenant_dir(tenant_id: str, engine_name: Optional[str] = None) -> Path:
    """Resolve tenant-specific directory for an engine.

    Args:
        tenant_id: The tenant identifier
        engine_name: Optional engine name (e.g., "saturno", "vesta")

    Returns:
        Path: Tenant-specific directory path
    """
    aurion_data_dir = get_aurion_data_dir()
    tenant_base = aurion_data_dir / "tenants" / tenant_id

    if engine_name:
        return tenant_base / engine_name
    else:
        return tenant_base


def ensure_tenant_dirs(tenant_id: str, *engine_names: str) -> None:
    """Ensure tenant directories exist for specified engines.

    Args:
        tenant_id: The tenant identifier
        *engine_names: Engine names to create directories for
    """
    aurion_data_dir = get_aurion_data_dir()
    tenant_base = aurion_data_dir / "tenants" / tenant_id

    # Always create base tenant directory
    tenant_base.mkdir(parents=True, exist_ok=True)

    # Create engine-specific directories
    for engine_name in engine_names:
        engine_dir = tenant_base / engine_name
        engine_dir.mkdir(parents=True, exist_ok=True)

        # Create standard subdirectories
        (engine_dir / "jobs").mkdir(parents=True, exist_ok=True)
        (engine_dir / "artifacts").mkdir(parents=True, exist_ok=True)


def get_tenant_engines_dir(tenant_id: str) -> Path:
    """Get the tenant's engines directory.

    Args:
        tenant_id: The tenant identifier

    Returns:
        Path: Tenant engines directory
    """
    return resolve_tenant_dir(tenant_id)


def get_tenant_engine_dir(tenant_id: str, engine_name: str) -> Path:
    """Get tenant-specific engine directory.

    Args:
        tenant_id: The tenant identifier
        engine_name: The engine name

    Returns:
        Path: Tenant engine directory
    """
    return resolve_tenant_dir(tenant_id, engine_name)


def get_tenant_jobs_dir(tenant_id: str, engine_name: str) -> Path:
    """Get tenant-specific jobs directory.

    Args:
        tenant_id: The tenant identifier
        engine_name: The engine name

    Returns:
        Path: Tenant jobs directory
    """
    return get_tenant_engine_dir(tenant_id, engine_name) / "jobs"


def get_tenant_artifacts_dir(tenant_id: str, engine_name: str) -> Path:
    """Get tenant-specific artifacts directory.

    Args:
        tenant_id: The tenant identifier
        engine_name: The engine name

    Returns:
        Path: Tenant artifacts directory
    """
    return get_tenant_engine_dir(tenant_id, engine_name) / "artifacts"


def list_tenants() -> list[str]:
    """List all tenant IDs that have directories.

    Returns:
        List of tenant IDs
    """
    aurion_data_dir = get_aurion_data_dir()
    tenants_dir = aurion_data_dir / "tenants"

    if not tenants_dir.exists():
        return []

    return [d.name for d in tenants_dir.iterdir() if d.is_dir()]


def tenant_exists(tenant_id: str) -> bool:
    """Check if tenant directory exists.

    Args:
        tenant_id: The tenant identifier

    Returns:
        True if tenant exists, False otherwise
    """
    tenant_dir = resolve_tenant_dir(tenant_id)
    return tenant_dir.exists()