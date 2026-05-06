"""
Operational maintenance tasks for runtime hardening.

SAFE MODE:
- Local retention/cleanup only.
- No external dependencies or schedulers.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import re
import shutil
from typing import Any, Dict

from aurion_core.paths import get_aurion_data_dir

from apps.core.config import FEATURE_FLAG_KEYS, get_runtime_config
from apps.core.runtime_metrics import cleanup_runtime_metrics_history


def _parse_retention_days(raw_value: str | None) -> int:
    text = str(raw_value or "").strip()
    try:
        value = int(text)
    except ValueError:
        value = 14
    return min(max(value, 1), 365)


def _retention_days() -> int:
    return _parse_retention_days(os.getenv("AURION_AUDIT_RETENTION_DAYS", "14"))


def _backup_root() -> Path:
    configured = os.getenv("AURION_BACKUP_PATH", "").strip()
    if configured:
        return Path(configured).expanduser()
    return get_aurion_data_dir() / "backups"


def _is_path_writable(path: Path) -> bool:
    try:
        path.mkdir(parents=True, exist_ok=True)
        probe = path / ".aurion_integrity_probe"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
        return True
    except Exception:
        return False


def rotate_audit_logs() -> Dict[str, int]:
    """
    Remove audit/admin audit files older than retention window.
    """
    runtime_cfg = get_runtime_config()
    audit_dir = Path(str(runtime_cfg.get("audit_path", ""))).expanduser()
    audit_dir.mkdir(parents=True, exist_ok=True)

    retention_days = _retention_days()
    cutoff_date = datetime.now(timezone.utc).date() - timedelta(days=retention_days - 1)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    pattern = re.compile(r"^(audit_log|admin_audit)_(\d{4}-\d{2}-\d{2})\.jsonl$")

    removed = 0
    kept = 0
    for file_path in audit_dir.glob("*.jsonl"):
        match = pattern.match(file_path.name)
        if not match:
            kept += 1
            continue

        date_text = match.group(2)
        if date_text == today:
            kept += 1
            continue

        try:
            file_date = datetime.strptime(date_text, "%Y-%m-%d").date()
        except ValueError:
            kept += 1
            continue

        if file_date < cutoff_date:
            try:
                file_path.unlink()
                removed += 1
            except OSError:
                kept += 1
        else:
            kept += 1

    return {"removed": removed, "kept": kept}


def rotate_backups() -> Dict[str, int]:
    """
    Remove backup directories older than retention window.
    """
    root = _backup_root()
    root.mkdir(parents=True, exist_ok=True)

    retention_days = _retention_days()
    cutoff = datetime.now(timezone.utc) - timedelta(days=retention_days)

    removed = 0
    kept = 0
    for child in root.iterdir():
        if not child.is_dir():
            kept += 1
            continue

        try:
            modified = datetime.fromtimestamp(child.stat().st_mtime, tz=timezone.utc)
        except OSError:
            kept += 1
            continue

        if modified < cutoff:
            try:
                shutil.rmtree(child)
                removed += 1
            except OSError:
                kept += 1
        else:
            kept += 1

    return {"removed": removed, "kept": kept}


def cleanup_metrics_history() -> Dict[str, int]:
    """
    Enforce runtime metrics in-memory history limits.
    """
    return cleanup_runtime_metrics_history(limit=None)


def run_operational_maintenance() -> Dict[str, Any]:
    """
    Execute minimal operational maintenance tasks.
    """
    return {
        "audit_rotation": rotate_audit_logs(),
        "backup_rotation": rotate_backups(),
        "metrics_cleanup": cleanup_metrics_history(),
    }


def check_operational_integrity() -> Dict[str, Any]:
    """
    Validate minimum runtime integrity dependencies.
    """
    runtime_cfg = get_runtime_config()
    audit_path = Path(str(runtime_cfg.get("audit_path", ""))).expanduser()
    backup_path = _backup_root().expanduser()
    flags = runtime_cfg.get("feature_flags", {})
    flags_valid = isinstance(flags, dict) and all(
        isinstance(flags.get(key, True), bool) for key in FEATURE_FLAG_KEYS
    )

    checks = {
        "audit_path_accessible": _is_path_writable(audit_path),
        "backup_path_accessible": _is_path_writable(backup_path),
        "config_loaded": isinstance(runtime_cfg, dict) and bool(runtime_cfg),
        "feature_flags_valid": bool(flags_valid),
    }
    integrity = "ok" if all(checks.values()) else "degraded"
    return {
        "integrity": integrity,
        "checks": checks,
        "audit_path": str(audit_path),
        "backup_path": str(backup_path),
    }
