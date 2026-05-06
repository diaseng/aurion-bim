"""
Tests for Aurion SaaS Tenant Isolation
"""

from __future__ import annotations

import pytest
import tempfile
from pathlib import Path

from apps.core.tenants import (
    resolve_tenant_dir,
    ensure_tenant_dirs,
    get_tenant_engine_dir,
    get_tenant_jobs_dir,
    get_tenant_artifacts_dir,
    list_tenants,
    tenant_exists
)


class TestTenantDirectories:
    """Test tenant directory management."""

    def test_resolve_tenant_dir(self):
        """Test tenant directory resolution."""
        with tempfile.TemporaryDirectory() as tmpdir:
            aurion_data = Path(tmpdir)

            # Mock the aurion data dir
            import apps.core.tenants
            original_get_aurion_data_dir = apps.core.tenants.get_aurion_data_dir
            apps.core.tenants.get_aurion_data_dir = lambda: aurion_data

            try:
                tenant_dir = resolve_tenant_dir("test_tenant")
                expected = aurion_data / "tenants" / "test_tenant"
                assert tenant_dir == expected
            finally:
                apps.core.tenants.get_aurion_data_dir = original_get_aurion_data_dir

    def test_ensure_tenant_dirs(self):
        """Test ensuring tenant directories exist."""
        with tempfile.TemporaryDirectory() as tmpdir:
            aurion_data = Path(tmpdir)

            # Mock the aurion data dir
            import apps.core.tenants
            original_get_aurion_data_dir = apps.core.tenants.get_aurion_data_dir
            apps.core.tenants.get_aurion_data_dir = lambda: aurion_data

            try:
                ensure_tenant_dirs("test_tenant", "saturno", "vesta")

                tenant_base = aurion_data / "tenants" / "test_tenant"
                assert tenant_base.exists()
                assert (tenant_base / "saturno").exists()
                assert (tenant_base / "saturno" / "jobs").exists()
                assert (tenant_base / "saturno" / "artifacts").exists()
                assert (tenant_base / "vesta").exists()
                assert (tenant_base / "vesta" / "jobs").exists()
                assert (tenant_base / "vesta" / "artifacts").exists()
            finally:
                apps.core.tenants.get_aurion_data_dir = original_get_aurion_data_dir

    def test_tenant_exists(self):
        """Test checking if tenant exists."""
        with tempfile.TemporaryDirectory() as tmpdir:
            aurion_data = Path(tmpdir)

            # Mock the aurion data dir
            import apps.core.tenants
            original_get_aurion_data_dir = apps.core.tenants.get_aurion_data_dir
            apps.core.tenants.get_aurion_data_dir = lambda: aurion_data

            try:
                # Tenant doesn't exist
                assert not tenant_exists("nonexistent")

                # Create tenant directory
                tenant_dir = aurion_data / "tenants" / "existing_tenant"
                tenant_dir.mkdir(parents=True)

                # Now it exists
                assert tenant_exists("existing_tenant")
            finally:
                apps.core.tenants.get_aurion_data_dir = original_get_aurion_data_dir

    def test_list_tenants(self):
        """Test listing tenants."""
        with tempfile.TemporaryDirectory() as tmpdir:
            aurion_data = Path(tmpdir)

            # Mock the aurion data dir
            import apps.core.tenants
            original_get_aurion_data_dir = apps.core.tenants.get_aurion_data_dir
            apps.core.tenants.get_aurion_data_dir = lambda: aurion_data

            try:
                # No tenants initially
                assert list_tenants() == []

                # Create some tenant directories
                (aurion_data / "tenants" / "tenant_a").mkdir(parents=True)
                (aurion_data / "tenants" / "tenant_b").mkdir(parents=True)
                (aurion_data / "tenants" / "tenant_c").mkdir(parents=True)

                tenants = list_tenants()
                assert len(tenants) == 3
                assert "tenant_a" in tenants
                assert "tenant_b" in tenants
                assert "tenant_c" in tenants
            finally:
                apps.core.tenants.get_aurion_data_dir = original_get_aurion_data_dir


class TestTenantEngineDirs:
    """Test tenant-specific engine directory functions."""

    def test_get_tenant_engine_dir(self):
        """Test getting tenant engine directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            aurion_data = Path(tmpdir)

            # Mock the aurion data dir
            import apps.core.tenants
            original_get_aurion_data_dir = apps.core.tenants.get_aurion_data_dir
            apps.core.tenants.get_aurion_data_dir = lambda: aurion_data

            try:
                engine_dir = get_tenant_engine_dir("test_tenant", "saturno")
                expected = aurion_data / "tenants" / "test_tenant" / "saturno"
                assert engine_dir == expected
            finally:
                apps.core.tenants.get_aurion_data_dir = original_get_aurion_data_dir

    def test_get_tenant_jobs_dir(self):
        """Test getting tenant jobs directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            aurion_data = Path(tmpdir)

            # Mock the aurion data dir
            import apps.core.tenants
            original_get_aurion_data_dir = apps.core.tenants.get_aurion_data_dir
            apps.core.tenants.get_aurion_data_dir = lambda: aurion_data

            try:
                jobs_dir = get_tenant_jobs_dir("test_tenant", "vesta")
                expected = aurion_data / "tenants" / "test_tenant" / "vesta" / "jobs"
                assert jobs_dir == expected
            finally:
                apps.core.tenants.get_aurion_data_dir = original_get_aurion_data_dir

    def test_get_tenant_artifacts_dir(self):
        """Test getting tenant artifacts directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            aurion_data = Path(tmpdir)

            # Mock the aurion data dir
            import apps.core.tenants
            original_get_aurion_data_dir = apps.core.tenants.get_aurion_data_dir
            apps.core.tenants.get_aurion_data_dir = lambda: aurion_data

            try:
                artifacts_dir = get_tenant_artifacts_dir("test_tenant", "gaia")
                expected = aurion_data / "tenants" / "test_tenant" / "gaia" / "artifacts"
                assert artifacts_dir == expected
            finally:
                apps.core.tenants.get_aurion_data_dir = original_get_aurion_data_dir