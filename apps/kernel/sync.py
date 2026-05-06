"""
Aurion BIM Live Synchronization System
======================================

Real-time synchronization between parametric editor and central model.
Manages deltas, revisions, and federated updates.
"""

import os
import json
import copy
import hashlib
from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pydantic import BaseModel, Field


class Delta(BaseModel):
    """Represents a change delta"""
    delta_id: str
    operation: str  # create, update, delete
    element_type: str  # instance, family, etc.
    element_id: str
    old_state: Optional[Dict[str, Any]] = None
    new_state: Optional[Dict[str, Any]] = None
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    author: str = "parametric_editor"

    def get_hash(self) -> str:
        """Get hash of the delta"""
        data = {
            "delta_id": self.delta_id,
            "operation": self.operation,
            "element_type": self.element_type,
            "element_id": self.element_id,
            "old_state": self.old_state,
            "new_state": self.new_state
        }
        data_str = json.dumps(data, sort_keys=True, default=str)
        return hashlib.sha256(data_str.encode()).hexdigest()


class Revision(BaseModel):
    """Represents a model revision"""
    revision_id: str
    project_id: str
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    author: str = "parametric_editor"
    description: str = ""
    parent_revision: Optional[str] = None
    deltas: List[Delta] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    def add_delta(self, delta: Delta):
        """Add a delta to this revision"""
        self.deltas.append(delta)

    def get_hash(self) -> str:
        """Get hash of the revision"""
        data = {
            "revision_id": self.revision_id,
            "project_id": self.project_id,
            "timestamp": self.timestamp,
            "deltas": [d.get_hash() for d in self.deltas]
        }
        data_str = json.dumps(data, sort_keys=True)
        return hashlib.sha256(data_str.encode()).hexdigest()


class SyncManager:
    """Manages synchronization between editor and central model"""

    def __init__(self):
        self.pending_deltas: List[Delta] = []
        self.current_revision: Optional[Revision] = None
        self.project_id: Optional[str] = None

    def initialize_project(self, project_id: str, base_revision: Optional[str] = None):
        """Initialize sync manager for a project"""
        self.project_id = project_id
        self.current_revision = Revision(
            revision_id=f"rev_{datetime.now(timezone.utc).timestamp()}",
            project_id=project_id,
            parent_revision=base_revision,
            description="Parametric editor session"
        )
        self.pending_deltas.clear()

    def sync_element_to_central_model(self, element_id: str, operation: str,
                                    old_state: Optional[Dict[str, Any]] = None,
                                    new_state: Optional[Dict[str, Any]] = None) -> bool:
        """
        Sync an element change to the central model

        Args:
            element_id: ID of the element being changed
            operation: "create", "update", or "delete"
            old_state: Previous state of the element (for update/delete)
            new_state: New state of the element (for create/update)

        Returns:
            True if sync was successful
        """
        try:
            from .families import family_registry

            # Determine element type
            element_type = "instance"  # Default for family instances

            # Create delta
            delta = Delta(
                delta_id=f"delta_{datetime.now(timezone.utc).timestamp()}",
                operation=operation,
                element_type=element_type,
                element_id=element_id,
                old_state=old_state,
                new_state=new_state,
                metadata={
                    "source": "parametric_editor",
                    "project_id": self.project_id
                }
            )

            # Add to pending deltas
            self.pending_deltas.append(delta)

            # Add to current revision
            if self.current_revision:
                self.current_revision.add_delta(delta)

            # Publish to central model
            return self._publish_delta(delta)

        except Exception as e:
            print(f"Failed to sync element to central model: {e}")
            return False

    def sync_delta(self, delta: Delta) -> bool:
        """Sync a specific delta to central model"""
        try:
            # Add to pending deltas
            self.pending_deltas.append(delta)

            # Add to current revision
            if self.current_revision:
                self.current_revision.add_delta(delta)

            # Publish delta
            return self._publish_delta(delta)

        except Exception as e:
            print(f"Failed to sync delta: {e}")
            return False

    def update_revision(self, description: str = "") -> Optional[Revision]:
        """Create a new revision with pending deltas"""
        if not self.current_revision or not self.pending_deltas:
            return None

        try:
            # Add pending deltas to current revision
            self.current_revision.deltas.extend(self.pending_deltas)

            # Set revision description
            self.current_revision.description = description or f"Revision at {datetime.now(timezone.utc).isoformat()}"

            # Publish revision
            success = self._publish_revision(self.current_revision)

            if success:
                # Create new revision for continued work
                new_revision = Revision(
                    revision_id=f"rev_{datetime.now(timezone.utc).timestamp()}",
                    project_id=self.project_id,
                    parent_revision=self.current_revision.revision_id,
                    description="Continued parametric editing"
                )

                old_revision = self.current_revision
                self.current_revision = new_revision
                self.pending_deltas.clear()

                return old_revision

        except Exception as e:
            print(f"Failed to update revision: {e}")

        return None

    def _publish_delta(self, delta: Delta) -> bool:
        """Publish a delta to the central model"""
        try:
            # In a real implementation, this would publish to the federation system
            # For now, we'll simulate by writing to a local file

            if not self.project_id:
                return False

            # Create projects directory structure
            projects_dir = os.path.join("projects", self.project_id, "deltas")
            os.makedirs(projects_dir, exist_ok=True)

            # Write delta to file
            delta_file = os.path.join(projects_dir, f"{delta.delta_id}.json")
            with open(delta_file, 'w', encoding='utf-8') as f:
                json.dump(delta.model_dump(), f, indent=2, ensure_ascii=False)

            print(f"Published delta {delta.delta_id} to central model")
            return True

        except Exception as e:
            print(f"Failed to publish delta: {e}")
            return False

    def _publish_revision(self, revision: Revision) -> bool:
        """Publish a revision to the central model"""
        try:
            if not self.project_id:
                return False

            # Create revisions directory
            revisions_dir = os.path.join("projects", self.project_id, "revisions")
            os.makedirs(revisions_dir, exist_ok=True)

            # Write revision to file
            revision_file = os.path.join(revisions_dir, f"{revision.revision_id}.json")
            with open(revision_file, 'w', encoding='utf-8') as f:
                json.dump(revision.model_dump(), f, indent=2, ensure_ascii=False)

            print(f"Published revision {revision.revision_id} to central model")
            return True

        except Exception as e:
            print(f"Failed to publish revision: {e}")
            return False

    def get_pending_deltas(self) -> List[Delta]:
        """Get list of pending deltas"""
        return self.pending_deltas.copy()

    def clear_pending_deltas(self):
        """Clear all pending deltas"""
        self.pending_deltas.clear()

    def get_current_revision(self) -> Optional[Revision]:
        """Get current working revision"""
        return self.current_revision


# Global sync manager instance
sync_manager = SyncManager()


def sync_element_to_central_model(element_id: str, operation: str,
                                old_state: Optional[Dict[str, Any]] = None,
                                new_state: Optional[Dict[str, Any]] = None) -> bool:
    """Global function to sync element to central model"""
    return sync_manager.sync_element_to_central_model(element_id, operation, old_state, new_state)


def sync_delta(delta: Delta) -> bool:
    """Global function to sync a delta"""
    return sync_manager.sync_delta(delta)


def update_revision(description: str = "") -> Optional[Revision]:
    """Global function to update revision"""
    return sync_manager.update_revision(description)
