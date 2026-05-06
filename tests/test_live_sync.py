"""
Test Live Sync
==============

Tests for live synchronization system.
"""

import os
import sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import pytest
import os
from unittest.mock import patch, MagicMock
from apps.kernel.sync import SyncManager, Delta, Revision, sync_manager


class TestLiveSync:
    """Test cases for live synchronization"""

    def test_delta_creation(self):
        """Test creating a delta"""
        delta = Delta(
            delta_id="test_delta_001",
            operation="create",
            element_type="instance",
            element_id="wall_1",
            new_state={"family_id": "basic_wall", "parameters": {"length": 5.0}}
        )

        assert delta.delta_id == "test_delta_001"
        assert delta.operation == "create"
        assert delta.element_type == "instance"
        assert delta.element_id == "wall_1"
        assert delta.new_state["family_id"] == "basic_wall"

    def test_delta_hash(self):
        """Test delta hash generation"""
        delta = Delta(
            delta_id="test_hash",
            operation="update",
            element_type="instance",
            element_id="wall_1",
            old_state={"length": 5.0},
            new_state={"length": 10.0}
        )

        hash_value = delta.get_hash()
        assert isinstance(hash_value, str)
        assert len(hash_value) > 0

        # Same delta should produce same hash
        delta2 = Delta(
            delta_id="test_hash",
            operation="update",
            element_type="instance",
            element_id="wall_1",
            old_state={"length": 5.0},
            new_state={"length": 10.0}
        )
        assert delta2.get_hash() == hash_value

    def test_revision_creation(self):
        """Test creating a revision"""
        revision = Revision(
            revision_id="rev_001",
            project_id="project_1",
            description="Test revision"
        )

        assert revision.revision_id == "rev_001"
        assert revision.project_id == "project_1"
        assert revision.description == "Test revision"
        assert len(revision.deltas) == 0

    def test_revision_with_deltas(self):
        """Test revision with deltas"""
        revision = Revision(
            revision_id="rev_002",
            project_id="project_1"
        )

        # Add deltas
        delta1 = Delta(delta_id="d1", operation="create", element_type="instance", element_id="elem1")
        delta2 = Delta(delta_id="d2", operation="update", element_type="instance", element_id="elem2")

        revision.add_delta(delta1)
        revision.add_delta(delta2)

        assert len(revision.deltas) == 2
        assert revision.deltas[0].delta_id == "d1"
        assert revision.deltas[1].delta_id == "d2"

    def test_revision_hash(self):
        """Test revision hash generation"""
        revision = Revision(
            revision_id="rev_hash",
            project_id="project_1"
        )

        delta = Delta(delta_id="d1", operation="create", element_type="instance", element_id="elem1")
        revision.add_delta(delta)

        hash_value = revision.get_hash()
        assert isinstance(hash_value, str)
        assert len(hash_value) > 0

    def test_sync_manager_initialization(self):
        """Test sync manager initialization"""
        manager = SyncManager()

        assert len(manager.pending_deltas) == 0
        assert manager.project_id is None
        assert manager.current_revision is None

    def test_sync_manager_project_init(self):
        """Test initializing sync manager for a project"""
        manager = SyncManager()
        manager.initialize_project("test_project", "parent_rev_001")

        assert manager.project_id == "test_project"
        assert manager.current_revision is not None
        assert manager.current_revision.project_id == "test_project"
        assert manager.current_revision.parent_revision == "parent_rev_001"

    @patch('os.makedirs')
    @patch('builtins.open', new_callable=MagicMock)
    def test_sync_element_to_central_model(self, mock_open, mock_makedirs):
        """Test syncing element to central model"""
        manager = SyncManager()
        manager.initialize_project("test_project")

        # Mock successful file operations
        mock_open.return_value.__enter__.return_value = MagicMock()

        success = manager.sync_element_to_central_model(
            element_id="wall_1",
            operation="create",
            new_state={"family_id": "basic_wall"}
        )

        assert success
        assert len(manager.pending_deltas) == 1
        assert manager.pending_deltas[0].operation == "create"

    def test_update_revision(self):
        """Test updating revision with pending deltas"""
        manager = SyncManager()
        manager.initialize_project("test_project")

        # Add some pending deltas
        delta1 = Delta(delta_id="d1", operation="create", element_type="instance", element_id="elem1")
        delta2 = Delta(delta_id="d2", operation="update", element_type="instance", element_id="elem2")
        manager.pending_deltas.extend([delta1, delta2])

        with patch('os.makedirs'), patch('builtins.open', new_callable=MagicMock):
            revision = manager.update_revision("Test revision update")

        assert revision is not None
        assert revision.description == "Test revision update"
        assert len(revision.deltas) == 2
        assert len(manager.pending_deltas) == 0  # Should be cleared

    def test_update_revision_without_deltas(self):
        """Test updating revision when no deltas are pending"""
        manager = SyncManager()
        manager.initialize_project("test_project")

        revision = manager.update_revision()

        assert revision is None  # No deltas to commit

    def test_clear_pending_deltas(self):
        """Test clearing pending deltas"""
        manager = SyncManager()

        # Add deltas
        manager.pending_deltas.append(Delta(delta_id="d1", operation="create", element_type="instance", element_id="elem1"))
        manager.pending_deltas.append(Delta(delta_id="d2", operation="update", element_type="instance", element_id="elem2"))

        assert len(manager.pending_deltas) == 2

        manager.clear_pending_deltas()

        assert len(manager.pending_deltas) == 0

    def test_get_pending_deltas(self):
        """Test getting pending deltas"""
        manager = SyncManager()

        delta1 = Delta(delta_id="d1", operation="create", element_type="instance", element_id="elem1")
        delta2 = Delta(delta_id="d2", operation="update", element_type="instance", element_id="elem2")
        manager.pending_deltas.extend([delta1, delta2])

        pending = manager.get_pending_deltas()

        assert len(pending) == 2
        assert pending[0] == delta1
        assert pending[1] == delta2

        # Should return a copy, not the original list
        assert pending is not manager.pending_deltas

    def test_get_current_revision(self):
        """Test getting current revision"""
        manager = SyncManager()

        # No revision yet
        assert manager.get_current_revision() is None

        # Initialize project
        manager.initialize_project("test_project")

        revision = manager.get_current_revision()
        assert revision is not None
        assert revision.project_id == "test_project"

    @patch('os.makedirs', side_effect=OSError("Permission denied"))
    def test_publish_delta_failure(self, mock_makedirs):
        """Test delta publishing failure"""
        manager = SyncManager()
        manager.initialize_project("test_project")

        success = manager.sync_element_to_central_model(
            element_id="wall_1",
            operation="create"
        )

        assert not success

    @patch('os.makedirs', side_effect=OSError("Permission denied"))
    def test_publish_revision_failure(self, mock_makedirs):
        """Test revision publishing failure"""
        manager = SyncManager()
        manager.initialize_project("test_project")

        # Add a delta
        manager.pending_deltas.append(Delta(delta_id="d1", operation="create", element_type="instance", element_id="elem1"))

        revision = manager.update_revision()

        assert revision is None  # Should fail due to OSError

    def test_global_sync_manager(self):
        """Test the global sync manager instance"""
        # Clear any existing state
        sync_manager.pending_deltas.clear()
        sync_manager.project_id = None
        sync_manager.current_revision = None

        # Initialize
        sync_manager.initialize_project("global_test")

        assert sync_manager.project_id == "global_test"
        assert sync_manager.current_revision is not None

    def test_sync_without_project_init(self):
        """Test syncing without project initialization"""
        manager = SyncManager()

        success = manager.sync_element_to_central_model(
            element_id="wall_1",
            operation="create"
        )

        assert not success  # Should fail without project initialization