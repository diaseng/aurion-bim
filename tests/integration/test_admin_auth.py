from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from apps.admin import admin_app


TEST_ADMIN_TOKEN = "admin-auth-token"
ADMIN_ENDPOINTS = [
    "/admin/system/health",
    "/admin/engines",
    "/admin/projects",
    "/admin/metrics/basic",
]


@pytest.mark.parametrize("endpoint", ADMIN_ENDPOINTS)
def test_admin_access_without_token_returns_401(monkeypatch, endpoint):
    monkeypatch.setenv("AURION_ADMIN_TOKEN", TEST_ADMIN_TOKEN)
    monkeypatch.setattr(admin_app.orchestrator_app, "ENGINES", [], raising=False)

    client = TestClient(admin_app.app)
    response = client.get(endpoint)

    assert response.status_code == 401


@pytest.mark.parametrize("endpoint", ADMIN_ENDPOINTS)
def test_admin_access_with_valid_token_returns_200(monkeypatch, endpoint):
    monkeypatch.setenv("AURION_ADMIN_TOKEN", TEST_ADMIN_TOKEN)
    monkeypatch.setattr(admin_app.orchestrator_app, "ENGINES", [], raising=False)

    client = TestClient(admin_app.app)
    response = client.get(endpoint, headers={"Authorization": f"Bearer {TEST_ADMIN_TOKEN}"})

    assert response.status_code == 200
