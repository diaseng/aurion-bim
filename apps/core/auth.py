"""
Aurion SaaS Authentication Module

Simple API key authentication mapping keys to tenant IDs.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Optional

from aurion_core.paths import get_aurion_data_dir


class AuthManager:
    """Manages API key to tenant mapping."""

    def __init__(self, auth_keys_file: Optional[Path] = None):
        """Initialize auth manager.

        Args:
            auth_keys_file: Path to auth keys JSON file. If None, uses default.
        """
        if auth_keys_file is None:
            aurion_data_dir = get_aurion_data_dir()
            self.auth_keys_file = aurion_data_dir / "auth_keys.json"
        else:
            self.auth_keys_file = auth_keys_file

        # Ensure directory exists
        self.auth_keys_file.parent.mkdir(parents=True, exist_ok=True)

        # Load or create default keys
        self._keys = self._load_keys()

    def _load_keys(self) -> dict:
        """Load auth keys from file, create defaults if not exists."""
        if self.auth_keys_file.exists():
            try:
                with open(self.auth_keys_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError) as e:
                print(f"Warning: Could not load auth keys file: {e}")
                return self._create_default_keys()
        else:
            return self._create_default_keys()

    def _create_default_keys(self) -> dict:
        """Create default auth keys for development."""
        default_keys = {
            "demo-key-123": "tenant_demo",
            "test-key-456": "tenant_test"
        }

        # Save defaults
        try:
            with open(self.auth_keys_file, 'w', encoding='utf-8') as f:
                json.dump(default_keys, f, indent=2, ensure_ascii=False)
        except IOError as e:
            print(f"Warning: Could not save default auth keys: {e}")

        return default_keys

    def get_tenant_id(self, api_key: str) -> Optional[str]:
        """Get tenant ID for API key.

        Args:
            api_key: The API key to look up

        Returns:
            Tenant ID if key is valid, None otherwise
        """
        return self._keys.get(api_key)

    def is_valid_key(self, api_key: str) -> bool:
        """Check if API key is valid.

        Args:
            api_key: The API key to validate

        Returns:
            True if key exists, False otherwise
        """
        return api_key in self._keys

    def add_key(self, api_key: str, tenant_id: str) -> bool:
        """Add a new API key mapping.

        Args:
            api_key: The API key
            tenant_id: The tenant ID to map to

        Returns:
            True if added successfully, False otherwise
        """
        self._keys[api_key] = tenant_id
        try:
            with open(self.auth_keys_file, 'w', encoding='utf-8') as f:
                json.dump(self._keys, f, indent=2, ensure_ascii=False)
            return True
        except IOError:
            return False

    def remove_key(self, api_key: str) -> bool:
        """Remove an API key.

        Args:
            api_key: The API key to remove

        Returns:
            True if removed, False if not found
        """
        if api_key in self._keys:
            del self._keys[api_key]
            try:
                with open(self.auth_keys_file, 'w', encoding='utf-8') as f:
                    json.dump(self._keys, f, indent=2, ensure_ascii=False)
                return True
            except IOError:
                return False
        return False

    def list_keys(self) -> dict:
        """Get all API key mappings (for admin purposes).

        Returns:
            Dict of api_key -> tenant_id mappings
        """
        return self._keys.copy()


# Global auth manager instance
_auth_manager = None


def get_auth_manager() -> AuthManager:
    """Get the global auth manager instance."""
    global _auth_manager
    if _auth_manager is None:
        _auth_manager = AuthManager()
    return _auth_manager


def get_tenant_from_request(request) -> Optional[str]:
    """Extract tenant ID from request using X-Aurion-Key header.

    Args:
        request: FastAPI request object

    Returns:
        Tenant ID if valid key found, None otherwise
    """
    api_key = request.headers.get("X-Aurion-Key")
    if not api_key:
        return None

    auth_manager = get_auth_manager()
    return auth_manager.get_tenant_id(api_key)