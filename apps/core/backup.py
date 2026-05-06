"""
Operational backup helpers for runtime hardening.

SAFE MODE:
- Local filesystem snapshots only.
- No external storage/service integration.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
from typing import Any, Dict, Optional

from aurion_core.paths import get_aurion_data_dir

from apps.core.audit import get_audit_logger
from apps.core.config import get_runtime_config
from apps.core.runtime_metrics import (
    apply_runtime_metrics_snapshot,
    get_runtime_metrics,
    get_runtime_metrics_history,
)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _backup_dir_name() -> str:
    return datetime.now(timezone.utc).strftime("backup_%Y%m%d_%H%M%S")


def _backup_root(default_data_dir: Path) -> Path:
    configured = os.getenv("AURION_BACKUP_PATH", "").strip()
    if configured:
        return Path(configured).expanduser()
    return default_data_dir / "backups"


def _next_backup_dir(base_dir: Path) -> Path:
    candidate = base_dir / _backup_dir_name()
    if not candidate.exists():
        return candidate
    suffix = 1
    while True:
        with_suffix = base_dir / f"{candidate.name}_{suffix:02d}"
        if not with_suffix.exists():
            return with_suffix
        suffix += 1


def _file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as fp:
        while True:
            chunk = fp.read(8192)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def _build_manifest_payload(backup_dir: Path, files: list[str]) -> Dict[str, Any]:
    sorted_files = sorted(files)
    file_checksums: Dict[str, str] = {}
    aggregate = hashlib.sha256()
    for rel_path in sorted_files:
        file_path = backup_dir / rel_path
        file_hash = _file_sha256(file_path)
        file_checksums[rel_path] = file_hash
        aggregate.update(rel_path.encode("utf-8"))
        aggregate.update(file_hash.encode("utf-8"))

    return {
        "timestamp": _utc_now_iso(),
        "aurion_version": os.getenv("AURION_VERSION", "0.1.0"),
        "backup_path": str(backup_dir),
        "files": sorted_files,
        "file_checksums": file_checksums,
        "checksum": aggregate.hexdigest(),
    }


def _load_manifest(backup_dir: Path) -> Dict[str, Any]:
    preferred = backup_dir / "backup_manifest.json"
    legacy = backup_dir / "manifest.json"
    manifest_path = preferred if preferred.exists() else legacy
    if not manifest_path.exists():
        raise ValueError("Backup manifest not found")

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError("Backup manifest is invalid JSON") from exc

    required = ("timestamp", "aurion_version", "files", "checksum")
    for key in required:
        if key not in manifest:
            raise ValueError(f"Backup manifest missing required field: {key}")

    if not isinstance(manifest.get("files"), list):
        raise ValueError("Backup manifest files must be a list")

    return manifest


def _validate_manifest_checksums(backup_dir: Path, manifest: Dict[str, Any]) -> None:
    files = [str(item) for item in manifest.get("files", [])]
    checksums = manifest.get("file_checksums") if isinstance(manifest.get("file_checksums"), dict) else {}
    aggregate = hashlib.sha256()

    for rel_path in sorted(files):
        file_path = backup_dir / rel_path
        if not file_path.exists():
            raise ValueError(f"Backup file listed in manifest is missing: {rel_path}")

        actual_hash = _file_sha256(file_path)
        expected_hash = checksums.get(rel_path)
        if expected_hash and str(expected_hash) != actual_hash:
            raise ValueError(f"Backup file checksum mismatch: {rel_path}")

        aggregate.update(rel_path.encode("utf-8"))
        aggregate.update(actual_hash.encode("utf-8"))

    if str(manifest.get("checksum", "")) != aggregate.hexdigest():
        raise ValueError("Backup aggregate checksum mismatch")


def create_operational_backup(destination_root: Optional[Path] = None) -> Dict[str, Any]:
    """
    Create a lightweight local snapshot of operational runtime artifacts.

    Snapshot includes:
    - runtime config snapshot
    - retained audit logs (request + admin)
    - runtime metrics basic counters + in-memory history
    """
    aurion_data_dir = get_aurion_data_dir()
    backup_root = (destination_root or _backup_root(aurion_data_dir)).expanduser()
    backup_root.mkdir(parents=True, exist_ok=True)

    backup_dir = _next_backup_dir(backup_root)
    backup_dir.mkdir(parents=True, exist_ok=False)

    config_dir = backup_dir / "config"
    audit_dir = backup_dir / "audit"
    metrics_dir = backup_dir / "metrics"
    config_dir.mkdir(parents=True, exist_ok=True)
    audit_dir.mkdir(parents=True, exist_ok=True)
    metrics_dir.mkdir(parents=True, exist_ok=True)

    runtime_cfg = get_runtime_config()
    runtime_config_file = config_dir / "runtime_config.json"
    runtime_config_file.write_text(
        json.dumps(runtime_cfg, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    metrics_payload: Dict[str, Any] = {
        "generated_at": _utc_now_iso(),
        "basic": get_runtime_metrics(),
        "history": get_runtime_metrics_history(limit=1000),
    }
    metrics_file = metrics_dir / "runtime_metrics_history.json"
    metrics_file.write_text(
        json.dumps(metrics_payload, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    logger = get_audit_logger()
    copied_files: list[str] = [
        "config/runtime_config.json",
        "metrics/runtime_metrics_history.json",
    ]
    audit_files = logger.get_request_log_files() + logger.get_admin_log_files()
    for source in audit_files:
        if not source.exists():
            continue
        destination = audit_dir / source.name
        shutil.copy2(source, destination)
        copied_files.append(f"audit/{destination.name}")

    manifest = _build_manifest_payload(backup_dir, copied_files)
    manifest_text = json.dumps(manifest, indent=2, ensure_ascii=False)
    (backup_dir / "backup_manifest.json").write_text(
        manifest_text,
        encoding="utf-8",
    )
    # Compatibility file maintained for previous sprint consumers.
    (backup_dir / "manifest.json").write_text(manifest_text, encoding="utf-8")

    try:
        from apps.core.maintenance import run_operational_maintenance

        run_operational_maintenance()
    except Exception:
        # Backup creation should not fail when maintenance task fails.
        pass

    return {
        "status": "created",
        "path": str(backup_dir),
        "audit_files_count": len([item for item in copied_files if item.startswith("audit/")]),
        "manifest": "backup_manifest.json",
    }


def restore_backup(path: str) -> Dict[str, Any]:
    """
    Restore minimum operational artifacts from a backup directory.
    """
    backup_dir = Path(str(path or "").strip()).expanduser()
    if not backup_dir.exists() or not backup_dir.is_dir():
        raise ValueError("Backup path not found")

    manifest = _load_manifest(backup_dir)
    _validate_manifest_checksums(backup_dir, manifest)

    runtime_cfg = get_runtime_config()
    audit_target = Path(str(runtime_cfg.get("audit_path", ""))).expanduser()
    audit_target.mkdir(parents=True, exist_ok=True)

    restored_audit_files = 0
    for source in (backup_dir / "audit").glob("*.jsonl"):
        if not source.is_file():
            continue
        destination = audit_target / source.name
        shutil.copy2(source, destination)
        restored_audit_files += 1

    metrics_file = backup_dir / "metrics" / "runtime_metrics_history.json"
    if not metrics_file.exists():
        raise ValueError("Backup metrics snapshot not found")

    try:
        metrics_payload = json.loads(metrics_file.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError("Backup metrics snapshot is invalid JSON") from exc

    basic_metrics = metrics_payload.get("basic", {})
    history_metrics = metrics_payload.get("history", [])
    apply_runtime_metrics_snapshot(basic=basic_metrics, history=history_metrics)

    aurion_data_dir = get_aurion_data_dir()
    restored_config_dir = aurion_data_dir / "config"
    restored_metrics_dir = aurion_data_dir / "metrics"
    restored_config_dir.mkdir(parents=True, exist_ok=True)
    restored_metrics_dir.mkdir(parents=True, exist_ok=True)

    config_source = backup_dir / "config" / "runtime_config.json"
    if not config_source.exists():
        raise ValueError("Backup config snapshot not found")
    shutil.copy2(config_source, restored_config_dir / "runtime_config_restored.json")
    shutil.copy2(metrics_file, restored_metrics_dir / "runtime_metrics_history_restored.json")

    try:
        from apps.core.maintenance import rotate_audit_logs, cleanup_metrics_history

        rotate_audit_logs()
        cleanup_metrics_history()
    except Exception:
        pass

    return {
        "status": "restored",
        "path": str(backup_dir),
        "restored_audit_files": restored_audit_files,
    }
