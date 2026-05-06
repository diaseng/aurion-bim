from __future__ import annotations

from apps.core.rbac import check_permission


def test_admin_has_full_access():
    assert check_permission("admin", "plugins.execute") is True
    assert check_permission("admin", "simulation.run") is True
    assert check_permission("admin", "admin.read.system_health") is True


def test_operator_permissions():
    assert check_permission("operator", "plugins.execute") is True
    assert check_permission("operator", "simulation.run") is True
    assert check_permission("operator", "projects.read") is True
    assert check_permission("operator", "admin.read.engines") is True


def test_viewer_permissions():
    assert check_permission("viewer", "plugins.read") is True
    assert check_permission("viewer", "projects.read") is True
    assert check_permission("viewer", "admin.read.metrics") is True
    assert check_permission("viewer", "plugins.execute") is False
    assert check_permission("viewer", "simulation.run") is False


def test_unknown_role_or_action_is_denied():
    assert check_permission("unknown", "plugins.read") is False
    assert check_permission("viewer", "") is False
