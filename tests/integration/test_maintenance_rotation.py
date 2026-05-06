from __future__ import annotations

from datetime import datetime, timedelta, timezone
import os
from pathlib import Path

from apps.core.maintenance import cleanup_metrics_history, rotate_audit_logs, rotate_backups
from apps.core.runtime_metrics import (
    get_runtime_metrics_history,
    increment_request,
    reset_runtime_metrics,
)


def _write(path: Path, content: str = "line\n") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def test_rotate_audit_logs_removes_old_files(monkeypatch, tmp_path):
    audit_dir = tmp_path / "audit"
    monkeypatch.setenv("AURION_AUDIT_PATH", str(audit_dir))
    monkeypatch.setenv("AURION_AUDIT_RETENTION_DAYS", "2")

    today = datetime.now(timezone.utc).date()
    old_day = (today - timedelta(days=10)).strftime("%Y-%m-%d")
    keep_day = today.strftime("%Y-%m-%d")

    old_audit = audit_dir / f"audit_log_{old_day}.jsonl"
    old_admin = audit_dir / f"admin_audit_{old_day}.jsonl"
    keep_audit = audit_dir / f"audit_log_{keep_day}.jsonl"

    _write(old_audit)
    _write(old_admin)
    _write(keep_audit)

    result = rotate_audit_logs()
    assert result["removed"] >= 2
    assert not old_audit.exists()
    assert not old_admin.exists()
    assert keep_audit.exists()


def test_rotate_backups_removes_old_directories(monkeypatch, tmp_path):
    backup_root = tmp_path / "backups"
    monkeypatch.setenv("AURION_BACKUP_PATH", str(backup_root))
    monkeypatch.setenv("AURION_AUDIT_RETENTION_DAYS", "2")

    old_backup = backup_root / "backup_old"
    recent_backup = backup_root / "backup_recent"
    _write(old_backup / "manifest.json", "{}")
    _write(recent_backup / "manifest.json", "{}")

    old_time = (datetime.now(timezone.utc) - timedelta(days=10)).timestamp()
    os.utime(old_backup, (old_time, old_time))
    os.utime(old_backup / "manifest.json", (old_time, old_time))

    result = rotate_backups()
    assert result["removed"] >= 1
    assert not old_backup.exists()
    assert recent_backup.exists()


def test_cleanup_metrics_history_trims_samples(monkeypatch):
    monkeypatch.setenv("AURION_METRICS_HISTORY_LIMIT", "5000")
    reset_runtime_metrics()
    for _ in range(50):
        increment_request()

    assert len(get_runtime_metrics_history(limit=1000)) >= 50

    monkeypatch.setenv("AURION_METRICS_HISTORY_LIMIT", "10")
    cleanup_result = cleanup_metrics_history()
    assert cleanup_result["after"] <= 10
    assert len(get_runtime_metrics_history(limit=1000)) <= 10
