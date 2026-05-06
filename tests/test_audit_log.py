"""
Tests for Aurion SaaS Audit Logging
"""

from __future__ import annotations

import json
import pytest
import tempfile
from pathlib import Path
from datetime import datetime

from apps.core.audit import AuditLogger, get_audit_logger, log_request


class TestAuditLogger:
    """Test AuditLogger functionality."""

    def test_log_request(self):
        """Test logging a request."""
        with tempfile.TemporaryDirectory() as tmpdir:
            audit_dir = Path(tmpdir) / "audit"
            logger = AuditLogger(audit_dir)

            # Log a request
            logger.log_request(
                tenant_id="tenant_test",
                endpoint="GET /health",
                method="GET",
                response_code=200,
                duration_ms=150.5,
                payload_size=1024,
                user_agent="test-agent",
                remote_ip="192.168.1.1"
            )

            # Check log file was created
            today = datetime.now().strftime("%Y-%m-%d")
            log_file = audit_dir / f"audit_log_{today}.jsonl"
            assert log_file.exists()

            # Check log content
            with open(log_file, 'r') as f:
                lines = f.readlines()
                assert len(lines) == 1

                log_entry = json.loads(lines[0])
                assert log_entry["tenant_id"] == "tenant_test"
                assert log_entry["endpoint"] == "GET /health"
                assert log_entry["method"] == "GET"
                assert log_entry["response_code"] == 200
                assert log_entry["duration_ms"] == 150.5
                assert log_entry["payload_size"] == 1024
                assert log_entry["user_agent"] == "test-agent"
                assert log_entry["remote_ip"] == "192.168.1.1"
                assert "timestamp" in log_entry

    def test_get_recent_logs(self):
        """Test retrieving recent logs."""
        with tempfile.TemporaryDirectory() as tmpdir:
            audit_dir = Path(tmpdir) / "audit"
            logger = AuditLogger(audit_dir)

            # Log multiple requests
            for i in range(5):
                logger.log_request(
                    tenant_id=f"tenant_{i}",
                    endpoint=f"GET /test/{i}",
                    method="GET",
                    response_code=200,
                    duration_ms=100.0 + i
                )

            # Get recent logs
            recent_logs = logger.get_recent_logs(limit=3)
            assert len(recent_logs) == 3

            # Should be in reverse chronological order (newest first)
            assert recent_logs[0]["tenant_id"] == "tenant_4"
            assert recent_logs[1]["tenant_id"] == "tenant_3"
            assert recent_logs[2]["tenant_id"] == "tenant_2"

    def test_get_logs_for_tenant(self):
        """Test filtering logs by tenant."""
        with tempfile.TemporaryDirectory() as tmpdir:
            audit_dir = Path(tmpdir) / "audit"
            logger = AuditLogger(audit_dir)

            # Log requests for different tenants
            tenants = ["tenant_a", "tenant_b", "tenant_a", "tenant_c", "tenant_a"]
            for tenant in tenants:
                logger.log_request(
                    tenant_id=tenant,
                    endpoint="GET /test",
                    method="GET",
                    response_code=200,
                    duration_ms=100.0
                )

            # Get logs for tenant_a
            tenant_logs = logger.get_logs_for_tenant("tenant_a", limit=10)
            assert len(tenant_logs) == 3
            for log in tenant_logs:
                assert log["tenant_id"] == "tenant_a"

    def test_empty_logs(self):
        """Test behavior with no logs."""
        with tempfile.TemporaryDirectory() as tmpdir:
            audit_dir = Path(tmpdir) / "audit"
            logger = AuditLogger(audit_dir)

            # No logs yet
            recent_logs = logger.get_recent_logs()
            assert recent_logs == []

            tenant_logs = logger.get_logs_for_tenant("nonexistent")
            assert tenant_logs == []


class TestAuditIntegration:
    """Integration tests for audit system."""

    def test_audit_logger_singleton(self):
        """Test that get_audit_logger returns singleton."""
        logger1 = get_audit_logger()
        logger2 = get_audit_logger()
        assert logger1 is logger2

    def test_log_request_convenience_function(self):
        """Test the log_request convenience function."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Temporarily change audit directory
            import apps.core.audit
            original_init = apps.core.audit.AuditLogger.__init__

            def mock_init(self, audit_dir=None):
                if audit_dir is None:
                    audit_dir = Path(tmpdir) / "audit"
                original_init(self, audit_dir)

            apps.core.audit.AuditLogger.__init__ = mock_init

            try:
                # Reset global logger
                apps.core.audit._audit_logger = None

                # Log using convenience function
                log_request(
                    tenant_id="test_tenant",
                    endpoint="POST /api/test",
                    method="POST",
                    response_code=201,
                    duration_ms=250.0,
                    extra_data={"test_field": "test_value"}
                )

                # Check log was created
                logger = get_audit_logger()
                recent_logs = logger.get_recent_logs()
                assert len(recent_logs) == 1

                log_entry = recent_logs[0]
                assert log_entry["tenant_id"] == "test_tenant"
                assert log_entry["endpoint"] == "POST /api/test"
                assert log_entry["response_code"] == 201
                assert log_entry["duration_ms"] == 250.0
                assert log_entry["extra"]["test_field"] == "test_value"

            finally:
                apps.core.audit.AuditLogger.__init__ = original_init
                apps.core.audit._audit_logger = None