from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from apps.admin import admin_app
from apps.core import project_model


TEST_ADMIN_TOKEN = "test-admin-token"


def _seed_jobs(jobs_dir: Path) -> None:
    jobs_dir.mkdir(parents=True, exist_ok=True)
    fixtures = [
        {"job_id": "job_queued", "status": "queued"},
        {"job_id": "job_running", "status": "running"},
        {"job_id": "job_done", "status": "done"},
    ]
    for item in fixtures:
        (jobs_dir / f"{item['job_id']}.json").write_text(json.dumps(item), encoding="utf-8")


def _auth_headers(monkeypatch) -> dict:
    monkeypatch.setenv("AURION_ADMIN_TOKEN", TEST_ADMIN_TOKEN)
    return {"Authorization": f"Bearer {TEST_ADMIN_TOKEN}"}


def test_admin_system_health_endpoint(monkeypatch):
    monkeypatch.setattr(admin_app.orchestrator_app, "ENGINES", [], raising=False)
    client = TestClient(admin_app.app)

    response = client.get("/admin/system/health", headers=_auth_headers(monkeypatch))
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert isinstance(payload["orchestrator"], str)
    assert isinstance(payload["engines"], dict)
    assert isinstance(payload["version"], str)
    assert isinstance(payload["uptime"], str)


def test_admin_engines_endpoint(monkeypatch):
    monkeypatch.setattr(admin_app.orchestrator_app, "ENGINES", [], raising=False)
    client = TestClient(admin_app.app)

    response = client.get("/admin/engines", headers=_auth_headers(monkeypatch))
    assert response.status_code == 200
    payload = response.json()
    assert "engines" in payload
    assert isinstance(payload["engines"], list)


def test_admin_projects_endpoint(monkeypatch, tmp_path):
    monkeypatch.setattr(project_model.project_manager, "data_dir", tmp_path / "projects")
    project_model.create_project("ADM001", "Admin Project 1", "admin panel test", {"origin": "admin-test"})

    client = TestClient(admin_app.app)
    response = client.get("/admin/projects", headers=_auth_headers(monkeypatch))
    assert response.status_code == 200

    payload = response.json()
    assert isinstance(payload["projects"], list)
    target = next((p for p in payload["projects"] if p["project_id"] == "ADM001"), None)
    assert target is not None
    assert target["name"] == "Admin Project 1"
    assert target["status"] == "created"
    assert isinstance(target["created_at"], str)


def test_admin_basic_metrics_endpoint(monkeypatch, tmp_path):
    monkeypatch.setattr(project_model.project_manager, "data_dir", tmp_path / "projects")
    project_model.create_project("ADM100", "Metrics Project", "metrics test")

    jobs_dir = tmp_path / "jobs"
    _seed_jobs(jobs_dir)
    monkeypatch.setattr(admin_app.orchestrator_app, "JOBS_DIR", jobs_dir, raising=False)
    monkeypatch.setattr(admin_app.orchestrator_app, "ENGINES", [], raising=False)

    client = TestClient(admin_app.app)
    response = client.get("/admin/metrics/basic", headers=_auth_headers(monkeypatch))
    assert response.status_code == 200

    payload = response.json()
    assert payload["projects_total"] >= 1
    assert payload["engines_total"] == 0
    assert payload["active_jobs"] == 2
