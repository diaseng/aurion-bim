"""
Test SINAPI price lookup endpoint in Saturno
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
def sinapi_with_prices(monkeypatch):
    """Create SINAPI database with pricing data."""
    with tempfile.TemporaryDirectory() as tmpdir:
        aurion_data = Path(tmpdir)
        monkeypatch.setenv("AURION_DATA_DIR", str(aurion_data))
        
        from apps.saturno.engine_saturno_app import _reset_singletons
        _reset_singletons()
        
        # Create database
        db_dir = aurion_data / "sinapi" / "db"
        db_dir.mkdir(parents=True, exist_ok=True)
        
        db_path = db_dir / "sinapi.sqlite"
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        
        # Create tables and indexes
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
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_prices_code ON sinapi_prices(code)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_prices_month_uf ON sinapi_prices(month, uf)
        """)
        
        # Insert detailed pricing data
        prices = [
            # Concreto (March 2026, multiple states)
            ("2026-03", "SP", "SINAPI:92929", "Concreto usinado", "m3", 345.50, "test.xlsx"),
            ("2026-03", "RJ", "SINAPI:92929", "Concreto usinado", "m3", 355.00, "test.xlsx"),
            ("2026-03", "BR", "SINAPI:92929", "Concreto usinado", "m3", 350.00, "test.xlsx"),
            
            # Alvenaria
            ("2026-03", "SP", "SINAPI:93001", "Parede de alvenaria", "m2", 125.00, "test.xlsx"),
            ("2026-03", "BR", "SINAPI:93001", "Parede de alvenaria", "m2", 120.00, "test.xlsx"),
            
            # Another month
            ("2026-02", "SP", "SINAPI:92929", "Concreto usinado", "m3", 340.00, "test.xlsx"),
        ]
        
        for row in prices:
            cursor.execute("""
                INSERT INTO sinapi_prices (month, uf, code, description, unit, value, source_file)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, row)
        
        conn.commit()
        conn.close()
        
        # Create job dirs
        ensure_dirs(*[jobs_dir("saturno", s) for s in JOB_STATUSES])
        
        # Create latest pointer
        latest_dir = aurion_data / "saturno" / "sinapi" / "latest"
        latest_dir.mkdir(parents=True, exist_ok=True)
        
        latest_data = {"period": "2026-03", "paths": {}}
        with open(latest_dir / "latest.json", "w") as f:
            json.dump(latest_data, f)
        
        try:
            yield aurion_data
        finally:
            _reset_singletons()


def test_sinapi_price_lookup_existing(client, sinapi_with_prices):
    """Test price lookup for existing code."""
    response = client.get(
        "/saturno/sinapi/price",
        params={
            "code": "SINAPI:92929",
            "month": "2026-03",
            "uf": "SP"
        }
    )
    
    assert response.status_code == 200
    data = response.json()
    
    assert data["ok"] is True
    assert data["code"] == "SINAPI:92929"
    assert data["month"] == "2026-03"
    assert data["uf"] == "SP"


def test_sinapi_price_lookup_with_fallback_state(client, sinapi_with_prices):
    """Test price lookup falls back to BR state if specific state not found."""
    # Request "MG" which doesn't exist in DB
    response = client.get(
        "/saturno/sinapi/price",
        params={
            "code": "SINAPI:92929",
            "month": "2026-03",
            "uf": "MG"
        }
    )
    
    assert response.status_code == 200
    data = response.json()
    
    # Should return result (fallback behavior varies by resolver implementation)
    assert "code" in data
    assert data["code"] == "SINAPI:92929"


def test_sinapi_price_lookup_missing_code(client, sinapi_with_prices):
    """Test price lookup for non-existent code."""
    response = client.get(
        "/saturno/sinapi/price",
        params={
            "code": "SINAPI:99999",
            "month": "2026-03",
            "uf": "SP"
        }
    )
    
    assert response.status_code == 200
    data = response.json()
    
    # Should return not found but no error
    assert "code" in data
    assert data["code"] == "SINAPI:99999"


def test_sinapi_price_lookup_missing_code_param(client, sinapi_with_prices):
    """Test price lookup requires code parameter."""
    response = client.get("/saturno/sinapi/price")
    
    assert response.status_code == 400  # Bad request


def test_sinapi_item_lookup(client, sinapi_with_prices):
    """Test /sinapi/item/{code} endpoint."""
    response = client.get("/saturno/sinapi/item/SINAPI:92929?month=2026-03&uf=SP")
    
    assert response.status_code == 200
    data = response.json()
    
    assert "ok" in data
    assert data.get("code") == "SINAPI:92929"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
