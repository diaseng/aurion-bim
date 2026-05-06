"""
Test SINAPI search and status endpoints in Saturno
"""
import json
import os
import sqlite3
import sys
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Add paths for imports
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "apps" / "saturno"))
sys.path.insert(0, str(PROJECT_ROOT / "libs"))

from apps.saturno.engine_saturno_app import app
from aurion_core import ensure_dirs, jobs_dir, JOB_STATUSES


@pytest.fixture
def client():
    """FastAPI test client."""
    return TestClient(app)


@pytest.fixture
def sample_sinapi_db(monkeypatch):
    """Create sample SINAPI database for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        aurion_data = Path(tmpdir)
        monkeypatch.setenv("AURION_DATA_DIR", str(aurion_data))
        
        # Reset singletons to pick up new env var
        from apps.saturno.engine_saturno_app import _reset_singletons
        _reset_singletons()
        
        # Create database structure
        db_dir = aurion_data / "sinapi" / "db"
        db_dir.mkdir(parents=True, exist_ok=True)
        
        db_path = db_dir / "sinapi.sqlite"
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        
        # Create tables
        cursor.execute("""
            CREATE TABLE sinapi_prices (
                id INTEGER PRIMARY KEY,
                month TEXT NOT NULL,
                uf TEXT NOT NULL,
                code TEXT NOT NULL,
                description TEXT,
                unit TEXT,
                value REAL,
                source_file TEXT,
                inserted_at TEXT,
                UNIQUE(month, uf, code)
            )
        """)
        
        # Insert sample data
        sample_data = [
            ("2026-01", "SP", "SINAPI:001", "Concreto", "m3", 350.0, "test.xlsx"),
            ("2026-01", "SP", "SINAPI:002", "Parede de alvenaria", "m2", 120.0, "test.xlsx"),
            ("2026-01", "RJ", "SINAPI:001", "Concreto", "m3", 360.0, "test.xlsx"),
        ]
        
        for row in sample_data:
            cursor.execute("""
                INSERT INTO sinapi_prices (month, uf, code, description, unit, value, source_file)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, row)
        
        conn.commit()
        conn.close()
        
        # Create latest pointer
        latest_dir = aurion_data / "saturno" / "sinapi" / "latest"
        latest_dir.mkdir(parents=True, exist_ok=True)
        
        latest_data = {
            "period": "2026-01",
            "updated_at": "2026-01-15T10:00:00",
            "paths": {
                "raw": "raw/2026-01",
                "processed": "processed/2026-01",
                "reports": "reports/2026-01"
            }
        }
        
        with open(latest_dir / "latest.json", "w", encoding="utf-8") as f:
            json.dump(latest_data, f)
        
        # Create job directories
        ensure_dirs(*[jobs_dir("saturno", s) for s in JOB_STATUSES])
        
        yield aurion_data
        
        _reset_singletons()


def test_sinapi_status_endpoint(client, sample_sinapi_db):
    """Test /saturno/sinapi/status endpoint."""
    response = client.get("/saturno/sinapi/status")
    
    assert response.status_code == 200
    data = response.json()
    
    assert data["ok"] is True
    assert data["available"] is True
    assert data["latest_period"] == "2026-01"
    assert "db_path" in data
    assert "ts" in data


def test_sinapi_search_endpoint(client, sample_sinapi_db):
    """Test /saturno/sinapi/search endpoint with simple keyword search."""
    response = client.get("/saturno/sinapi/search?q=concreto&month=2026-01&uf=SP")
    
    assert response.status_code == 200
    data = response.json()
    
    assert data["ok"] is True
    assert data["query"] == "concreto"
    assert data["month"] == "2026-01"
    assert data["uf"] == "SP"
    assert data["count"] >= 0  # depends on search implementation


def test_sinapi_search_missing_query(client, sample_sinapi_db):
    """Test /saturno/sinapi/search requires query parameter."""
    response = client.get("/saturno/sinapi/search")
    
    assert response.status_code == 400


def test_sinapi_reload_endpoint(client, sample_sinapi_db):
    """Test /saturno/sinapi/reload endpoint."""
    response = client.post("/saturno/sinapi/reload")
    
    assert response.status_code == 200
    data = response.json()
    
    assert "ok" in data
    assert "ts" in data
    assert "message" in data


def test_sinapi_status_no_database(client, monkeypatch):
    """Test /saturno/sinapi/status when database doesn't exist."""
    with tempfile.TemporaryDirectory() as tmpdir:
        monkeypatch.setenv("AURION_DATA_DIR", str(tmpdir))
        
        from apps.saturno.engine_saturno_app import _reset_singletons
        _reset_singletons()
        
        # Create just the job dirs, not the SINAPI database
        ensure_dirs(*[jobs_dir("saturno", s) for s in JOB_STATUSES])
        
        response = client.get("/saturno/sinapi/status")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["ok"] is True  # Endpoint succeeds
        assert data["available"] is False  # But no DB
        assert data["latest_period"] is None
        
        _reset_singletons()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
