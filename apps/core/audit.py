"""
Aurion SaaS Audit Logging

Records all API requests for observability and compliance.
"""

from __future__ import annotations

import json
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from aurion_core.paths import get_aurion_data_dir


class AuditLogger:
    """Handles audit logging to JSONL files."""

    def __init__(self, audit_dir: Optional[Path] = None):
        """Initialize audit logger.

        Args:
            audit_dir: Directory for audit logs. If None, uses default.
        """
        if audit_dir is None:
            configured_path = os.getenv("AURION_AUDIT_PATH", "").strip()
            if configured_path:
                self.audit_dir = Path(configured_path).expanduser()
            else:
                aurion_data_dir = get_aurion_data_dir()
                self.audit_dir = aurion_data_dir / "audit"
        else:
            self.audit_dir = audit_dir

        # Ensure directory exists
        self.audit_dir.mkdir(parents=True, exist_ok=True)
        self.retention_days = _parse_retention_days(os.getenv("AURION_AUDIT_RETENTION_DAYS", "14"))

        # Current log file (daily rotation)
        self._current_date = None
        self._current_file = None
        self._current_admin_date = None
        self._current_admin_file = None

    @staticmethod
    def _extract_date(name: str, prefix: str) -> str:
        pattern = rf"^{re.escape(prefix)}_(\d{{4}}-\d{{2}}-\d{{2}})\.jsonl$"
        match = re.match(pattern, name)
        if not match:
            return ""
        return match.group(1)

    def _list_log_files(self, prefix: str) -> list[Path]:
        files: list[Path] = []
        for path in self.audit_dir.glob(f"{prefix}_*.jsonl"):
            if self._extract_date(path.name, prefix):
                files.append(path)
        files.sort(key=lambda p: p.name)
        return files

    def _enforce_retention(self, prefix: str) -> None:
        files = self._list_log_files(prefix)
        if len(files) <= self.retention_days:
            return

        to_remove = files[: len(files) - self.retention_days]
        for file_path in to_remove:
            try:
                file_path.unlink()
            except OSError:
                continue

    def _get_log_file(self) -> Path:
        """Get current log file path (rotates daily)."""
        today = datetime.now().strftime("%Y-%m-%d")
        if self._current_date != today:
            self._current_date = today
            self._current_file = self.audit_dir / f"audit_log_{today}.jsonl"
            self._enforce_retention("audit_log")
        return self._current_file

    def _get_admin_log_file(self) -> Path:
        """Get current admin audit file path (rotates daily)."""
        today = datetime.now().strftime("%Y-%m-%d")
        if self._current_admin_date != today:
            self._current_admin_date = today
            self._current_admin_file = self.audit_dir / f"admin_audit_{today}.jsonl"
            self._enforce_retention("admin_audit")
        return self._current_admin_file

    def log_request(
        self,
        tenant_id: Optional[str],
        endpoint: str,
        method: str,
        response_code: int,
        duration_ms: float,
        payload_size: Optional[int] = None,
        user_agent: Optional[str] = None,
        remote_ip: Optional[str] = None,
        extra_data: Optional[Dict[str, Any]] = None
    ) -> None:
        """Log an API request.

        Args:
            tenant_id: Tenant identifier (None for unauthenticated)
            endpoint: API endpoint path
            method: HTTP method
            response_code: HTTP response code
            duration_ms: Request duration in milliseconds
            payload_size: Request payload size in bytes
            user_agent: User agent string
            remote_ip: Remote IP address
            extra_data: Additional data to log
        """
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "tenant_id": tenant_id,
            "endpoint": endpoint,
            "method": method,
            "response_code": response_code,
            "duration_ms": round(duration_ms, 2),
            "payload_size": payload_size,
            "user_agent": user_agent,
            "remote_ip": remote_ip,
        }

        if extra_data:
            log_entry["extra"] = extra_data

        # Write to JSONL file
        log_file = self._get_log_file()
        try:
            with open(log_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(log_entry, ensure_ascii=False) + '\n')
        except IOError as e:
            # Log to stderr if file write fails
            import sys
            print(f"Warning: Failed to write audit log: {e}", file=sys.stderr)

    def get_recent_logs(self, limit: int = 100) -> list[Dict[str, Any]]:
        """Get recent audit log entries.

        Args:
            limit: Maximum number of entries to return

        Returns:
            List of log entries (most recent first)
        """
        log_file = self._get_log_file()
        if not log_file.exists():
            return []

        entries = []
        try:
            with open(log_file, 'r', encoding='utf-8') as f:
                for line in f:
                    if line.strip():
                        entries.append(json.loads(line))
        except (IOError, json.JSONDecodeError):
            return []

        # Return most recent entries
        return entries[-limit:][::-1]  # Reverse to get newest first

    def get_logs_for_tenant(self, tenant_id: str, limit: int = 50) -> list[Dict[str, Any]]:
        """Get audit logs for a specific tenant.

        Args:
            tenant_id: Tenant identifier
            limit: Maximum number of entries to return

        Returns:
            List of log entries for the tenant
        """
        all_logs = self.get_recent_logs(limit * 2)  # Get more to filter
        tenant_logs = [log for log in all_logs if log.get("tenant_id") == tenant_id]
        return tenant_logs[:limit]

    def log_admin_action(
        self,
        endpoint: str,
        actor: str,
        action: str,
        status: str,
        method: Optional[str] = None,
        role: Optional[str] = None,
        extra_data: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Log a dedicated administrative action record."""
        entry: Dict[str, Any] = {
            "timestamp": datetime.now().isoformat(),
            "endpoint": endpoint,
            "actor": actor,
            "action": action,
            "status": status,
        }
        if method:
            entry["method"] = method
        if role:
            entry["role"] = role
        if extra_data:
            entry["extra"] = extra_data

        log_file = self._get_admin_log_file()
        try:
            with open(log_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        except IOError as e:
            import sys
            print(f"Warning: Failed to write admin audit log: {e}", file=sys.stderr)

    def get_recent_admin_actions(self, limit: int = 100) -> list[Dict[str, Any]]:
        """Get recent admin action records."""
        return self.get_admin_actions(limit=limit)

    def get_admin_actions(
        self,
        limit: int = 100,
        actor: Optional[str] = None,
        action: Optional[str] = None,
        status: Optional[str] = None,
    ) -> list[Dict[str, Any]]:
        """Read recent admin audit entries with optional filters."""
        try:
            safe_limit = max(1, min(int(limit), 1000))
        except (TypeError, ValueError):
            safe_limit = 100
        actor_filter = (actor or "").strip()
        action_filter = (action or "").strip()
        status_filter = (status or "").strip()

        files = self._list_log_files("admin_audit")
        if not files:
            return []

        out: list[Dict[str, Any]] = []
        for file_path in reversed(files):
            try:
                with open(file_path, "r", encoding="utf-8") as fp:
                    lines = fp.readlines()
            except IOError:
                continue

            for line in reversed(lines):
                if not line.strip():
                    continue
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    continue

                if actor_filter and str(entry.get("actor", "")) != actor_filter:
                    continue
                if action_filter and str(entry.get("action", "")) != action_filter:
                    continue
                if status_filter and str(entry.get("status", "")) != status_filter:
                    continue

                out.append(entry)
                if len(out) >= safe_limit:
                    return out

        return out

    def get_admin_log_files(self) -> list[Path]:
        """Expose retained admin audit files for operational backup tooling."""
        return self._list_log_files("admin_audit")

    def get_request_log_files(self) -> list[Path]:
        """Expose retained request audit files for operational backup tooling."""
        return self._list_log_files("audit_log")


def _parse_retention_days(raw_value: str) -> int:
    value = str(raw_value or "").strip()
    try:
        parsed = int(value)
    except ValueError:
        parsed = 14
    return min(max(parsed, 1), 365)


# Global audit logger instance
_audit_logger = None


def get_audit_logger() -> AuditLogger:
    """Get the global audit logger instance."""
    global _audit_logger
    if _audit_logger is None:
        _audit_logger = AuditLogger()
    return _audit_logger


def reset_audit_logger() -> None:
    """Reset global audit logger singleton (used by tests)."""
    global _audit_logger
    _audit_logger = None


def log_request(
    tenant_id: Optional[str],
    endpoint: str,
    method: str,
    response_code: int,
    duration_ms: float,
    **kwargs
) -> None:
    """Convenience function to log a request.

    Args:
        tenant_id: Tenant identifier
        endpoint: API endpoint
        method: HTTP method
        response_code: Response code
        duration_ms: Duration in milliseconds
        **kwargs: Additional log data
    """
    logger = get_audit_logger()
    logger.log_request(
        tenant_id=tenant_id,
        endpoint=endpoint,
        method=method,
        response_code=response_code,
        duration_ms=duration_ms,
        **kwargs
    )


def log_admin_action(
    endpoint: str,
    actor: str,
    action: str,
    status: str,
    method: Optional[str] = None,
    role: Optional[str] = None,
    extra_data: Optional[Dict[str, Any]] = None,
) -> None:
    """Convenience function for admin action audit logging."""
    logger = get_audit_logger()
    logger.log_admin_action(
        endpoint=endpoint,
        actor=actor,
        action=action,
        status=status,
        method=method,
        role=role,
        extra_data=extra_data,
    )


def get_recent_admin_actions(limit: int = 100) -> list[Dict[str, Any]]:
    """Convenience function to read recent admin audit records."""
    logger = get_audit_logger()
    return logger.get_recent_admin_actions(limit=limit)


def get_admin_actions(
    limit: int = 100,
    actor: Optional[str] = None,
    action: Optional[str] = None,
    status: Optional[str] = None,
) -> list[Dict[str, Any]]:
    """Convenience function to read filtered recent admin audit records."""
    logger = get_audit_logger()
    return logger.get_admin_actions(limit=limit, actor=actor, action=action, status=status)
