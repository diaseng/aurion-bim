"""
Tests for Aurion SaaS Authentication
"""

from __future__ import annotations

import json
import pytest
import tempfile
from pathlib import Path
from unittest.mock import Mock

from fastapi import Request
from fastapi.testclient import TestClient

from apps.core.auth import AuthManager, get_auth_manager, get_tenant_from_request


class TestAuthManager:
    """Test AuthManager functionality."""

    def test_create_default_keys(self):
        """Test default key creation."""
        with tempfile.TemporaryDirectory() as tmpdir:
            auth_file = Path(tmpdir) / "auth_keys.json"
            manager = AuthManager(auth_file)

            # Should create default keys
            assert manager.is_valid_key("demo-key-123")
            assert manager.is_valid_key("test-key-456")
            assert manager.get_tenant_id("demo-key-123") == "tenant_demo"
            assert manager.get_tenant_id("test-key-456") == "tenant_test"

    def test_add_and_remove_keys(self):
        """Test adding and removing API keys."""
        with tempfile.TemporaryDirectory() as tmpdir:
            auth_file = Path(tmpdir) / "auth_keys.json"
            manager = AuthManager(auth_file)

            # Add new key
            assert manager.add_key("new-key", "tenant_new")
            assert manager.is_valid_key("new-key")
            assert manager.get_tenant_id("new-key") == "tenant_new"

            # Remove key
            assert manager.remove_key("new-key")
            assert not manager.is_valid_key("new-key")
            assert manager.get_tenant_id("new-key") is None

    def test_invalid_key_operations(self):
        """Test operations with invalid keys."""
        with tempfile.TemporaryDirectory() as tmpdir:
            auth_file = Path(tmpdir) / "auth_keys.json"
            manager = AuthManager(auth_file)

            # Invalid key
            assert not manager.is_valid_key("invalid-key")
            assert manager.get_tenant_id("invalid-key") is None
            assert not manager.remove_key("nonexistent-key")


class TestTenantFromRequest:
    """Test tenant extraction from requests."""

    def test_valid_api_key_header(self):
        """Test extracting tenant from valid API key header."""
        with tempfile.TemporaryDirectory() as tmpdir:
            auth_file = Path(tmpdir) / "auth_keys.json"
            manager = AuthManager(auth_file)

            # Create mock request with valid API key
            mock_request = Mock()
            mock_request.headers = {"X-Aurion-Key": "demo-key-123"}

            tenant_id = get_tenant_from_request(mock_request)
            assert tenant_id == "tenant_demo"

    def test_missing_api_key_header(self):
        """Test handling missing API key header."""
        mock_request = Mock()
        mock_request.headers = {}

        tenant_id = get_tenant_from_request(mock_request)
        assert tenant_id is None

    def test_invalid_api_key_header(self):
        """Test handling invalid API key header."""
        with tempfile.TemporaryDirectory() as tmpdir:
            auth_file = Path(tmpdir) / "auth_keys.json"
            manager = AuthManager(auth_file)

            mock_request = Mock()
            mock_request.headers = {"X-Aurion-Key": "invalid-key"}

            tenant_id = get_tenant_from_request(mock_request)
            assert tenant_id is None


class TestAuthIntegration:
    """Integration tests for authentication system."""

    def test_auth_manager_singleton(self):
        """Test that get_auth_manager returns singleton."""
        manager1 = get_auth_manager()
        manager2 = get_auth_manager()
        assert manager1 is manager2

    def test_persistence(self):
        """Test that keys persist across manager instances."""
        with tempfile.TemporaryDirectory() as tmpdir:
            auth_file = Path(tmpdir) / "auth_keys.json"

            # Create manager and add key
            manager1 = AuthManager(auth_file)
            manager1.add_key("persist-key", "tenant_persist")

            # Create new manager instance
            manager2 = AuthManager(auth_file)
            assert manager2.is_valid_key("persist-key")
            assert manager2.get_tenant_id("persist-key") == "tenant_persist"