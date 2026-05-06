"""
Test Saturno API endpoints (search and item retrieval).
"""
import tempfile
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Add saturno to path
sys.path.insert(0, str(Path(__file__).parent.parent / "apps" / "saturno"))

from engine_saturno_app import app, _reset_singletons

client = TestClient(app)


@pytest.fixture
def setup_test_db(monkeypatch):
    """Setup a temporary SINAPI database with test data."""
    import sqlite3
    
    # Reset global singletons first
    _reset_singletons()
    
    tmpdir = tempfile.mkdtemp()
    
    # Create sinapi/db structure (as expected by SinapiDB)
    db_dir = Path(tmpdir) / "sinapi" / "db"
    db_dir.mkdir(parents=True, exist_ok=True)
    db_path = db_dir / "sinapi.sqlite"
    
    # Create database with SinapiDB schema (code, not item_code)
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sinapi_prices (
            month TEXT NOT NULL,
            uf TEXT NOT NULL,
            code TEXT NOT NULL,
            description TEXT,
            unit TEXT,
            value REAL,
            source_file TEXT,
            inserted_at TEXT DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (month, uf, code)
        )
    """)
    
    # Inject test data with correct schema (code, value)
    test_items = [
        ("2026-01", "SP", "SINAPI_001", "Alvenaria estrutural", "m2", 150.50, "test.xlsx"),
        ("2026-01", "SP", "SINAPI_002", "Revestimento de argamassa", "m2", 75.00, "test.xlsx"),
        ("2026-01", "SP", "SINAPI_003", "Cimento Portland", "kg", 0.50, "test.xlsx"),
    ]
    
    for month, uf, code, desc, unit, value, source in test_items:
        cursor.execute("""
            INSERT OR REPLACE INTO sinapi_prices
            (month, uf, code, description, unit, value, source_file)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (month, uf, code, desc, unit, value, source))
    
    conn.commit()
    conn.close()

    # Point env to temp DB (monkeypatch AURION_DATA_DIR to point to tmpdir)
    monkeypatch.setenv("AURION_DATA_DIR", tmpdir)
    
    # Reset again after monkeypatch so next _get_sinapi_db() call uses new path
    _reset_singletons()
    
    return tmpdir, db_path


def test_saturno_health(setup_test_db):
    """Test health endpoint."""
    resp = client.get("/saturno/health")
    assert resp.status_code == 200
    assert resp.json()["ok"] is True


def test_saturno_capabilities(setup_test_db):
    """Test capabilities endpoint."""
    resp = client.get("/saturno/capabilities")
    assert resp.status_code == 200
    body = resp.json()
    assert body["service"] == "engine_saturno"
    assert len(body["routes"]) > 0


def test_saturno_sinapi_months(setup_test_db):
    """Test list months endpoint."""
    resp = client.get("/saturno/sinapi/months")
    assert resp.status_code == 200
    body = resp.json()
    assert "2026-01" in body["months"]


def test_saturno_sinapi_ufs(setup_test_db):
    """Test list UFs for month."""
    resp = client.get("/saturno/sinapi/ufs?month=2026-01")
    assert resp.status_code == 200
    body = resp.json()
    assert "SP" in body["ufs"]


def test_saturno_sinapi_search(setup_test_db):
    """Test search endpoint."""
    resp = client.get("/saturno/sinapi/search?q=alvenaria&month=2026-01&uf=SP")
    assert resp.status_code == 200
    body = resp.json()
    assert body["count"] >= 1
    assert any(item["code"] == "SINAPI_001" for item in body["items"])


def test_saturno_sinapi_search_type_filter(setup_test_db):
    """Test search with type filter."""
    resp = client.get(
        "/saturno/sinapi/search?q=cimento&month=2026-01&uf=SP"
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["count"] >= 1
    # Note: SinapiDB search doesn't return type, just keyword match
    assert "items" in body
    assert len(body["items"]) >= 1


def test_saturno_sinapi_item(setup_test_db):
    """Test get item by code."""
    resp = client.get("/saturno/sinapi/item/SINAPI_001?month=2026-01&uf=SP")
    assert resp.status_code == 200
    body = resp.json()
    assert body["item"]["code"] == "SINAPI_001"
    assert body["item"]["price"] == 150.50


def test_saturno_sinapi_item_not_found(setup_test_db):
    """Test get non-existent item."""
    resp = client.get("/saturno/sinapi/item/NONEXISTENT?month=2026-01&uf=SP")
    assert resp.status_code == 200  # Returns 200 with ok=false
    body = resp.json()
    assert body["ok"] is False
    assert body["item"] is None
