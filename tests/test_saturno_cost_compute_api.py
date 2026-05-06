"""
Test SATURNO Cost Computation API with Compositions

Tests the composition-based cost endpoints via TestClient.
"""

import tempfile
import json
import pytest
from pathlib import Path
from datetime import datetime
import sys
import os

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "apps" / "saturno"))
sys.path.insert(0, str(PROJECT_ROOT / "libs"))

# Must configure AURION_DATA_DIR before importing engine
tmpdir_for_imports = tempfile.TemporaryDirectory()
os.environ["AURION_DATA_DIR"] = tmpdir_for_imports.name

from engine_saturno_app import app, _reset_singletons
from fastapi.testclient import TestClient
from sinapi_db_full import SinapiDBFull


@pytest.fixture
def client():
    """FastAPI test client."""
    return TestClient(app)


@pytest.fixture
def setup_compositions_db(monkeypatch):
    """Setup test database with compositions."""
    with tempfile.TemporaryDirectory() as tmpdir:
        test_aurion_dir = Path(tmpdir)
        monkeypatch.setenv("AURION_DATA_DIR", str(test_aurion_dir))
        
        # Reset singletons
        _reset_singletons()
        
        # Create DB structure
        db_dir = test_aurion_dir / "saturno"
        db_dir.mkdir(parents=True, exist_ok=True)
        
        db_path = str(db_dir / "saturno.db")
        db = SinapiDBFull(db_path)
        db.connect()
        db.init_db()
        
        month = "2026-01"
        uf = "SP"
        
        # Insert test data
        # Prices
        db.upsert_preco(month, uf, "MAT_001", "kg", 50.00, "test")
        db.upsert_preco(month, uf, "MAT_002", "m3", 150.00, "test")
        db.upsert_preco(month, uf, "LABOR_001", "h", 80.00, "test")
        
        # Composition 1: Wall assembly
        db.upsert_composicao(
            month, "COMP_WALL", "Alvenaria estrutural (m2)", "m2",
            has_insumos=1, has_servicos=1, item_count=3
        )
        db.upsert_composition_item(month, "COMP_WALL", "MAT_001", "Material", "kg", 25.0, "insumo")
        db.upsert_composition_item(month, "COMP_WALL", "MAT_002", "Base", "m3", 0.1, "insumo")
        db.upsert_composition_item(month, "COMP_WALL", "LABOR_001", "Labor", "h", 0.5, "servico")
        
        # Composition 2: Slab
        db.upsert_composicao(
            month, "COMP_SLAB", "Laje de concreto (m2)", "m2",
            has_insumos=1, has_servicos=1, item_count=2
        )
        db.upsert_composition_item(month, "COMP_SLAB", "MAT_002", "Concreto", "m3", 0.15, "insumo")
        db.upsert_composition_item(month, "COMP_SLAB", "LABOR_001", "Labor", "h", 1.0, "servico")
        
        db.disconnect()
        
        # Reset again after creating data
        _reset_singletons()
        monkeypatch.setenv("AURION_DATA_DIR", str(test_aurion_dir))
        
        yield
        
        tmpdir_for_imports.cleanup()


def test_search_compositions_api(client, setup_compositions_db):
    """Test GET /saturno/sinapi/compositions/search."""
    response = client.get(
        "/saturno/sinapi/compositions/search",
        params={"q": "wall", "month": "2026-01"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["ok"] is True
    assert "COMP_WALL" in [item.get("composition_code") for item in data.get("items", [])]


def test_search_compositions_missing_q(client, setup_compositions_db):
    """Test search without q parameter."""
    response = client.get(
        "/saturno/sinapi/compositions/search",
        params={"month": "2026-01"}
    )
    assert response.status_code == 400


def test_get_composition_detail_api(client, setup_compositions_db):
    """Test GET /saturno/sinapi/compositions/{code}."""
    response = client.get(
        "/saturno/sinapi/compositions/COMP_WALL",
        params={"month": "2026-01", "uf": "SP"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["ok"] is True
    assert data["composition_code"] == "COMP_WALL"
    assert data["total_cost_per_unit"] > 0
    assert len(data.get("items", [])) > 0


def test_compute_cost_api(client, setup_compositions_db):
    """Test POST /saturno/cost/compute."""
    response = client.post(
        "/saturno/cost/compute",
        json={
            "month": "2026-01",
            "uf": "SP",
            "composition_code": "COMP_WALL"
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert data["ok"] is True
    assert data["composition_code"] == "COMP_WALL"
    
    # Verify calculation
    # COMP_WALL: (25.0 * 50.00) + (0.1 * 150.00) + (0.5 * 80.00)
    # = 1250 + 15 + 40 = 1305
    assert data["total_cost_per_unit"] == 1305.0


def test_compute_cost_with_missing_prices(client, setup_compositions_db, monkeypatch):
    """Test cost computation with missing prices."""
    # Create a composition with missing price
    with tempfile.TemporaryDirectory() as tmpdir:
        monkeypatch.setenv("AURION_DATA_DIR", str(tmpdir))
        _reset_singletons()
        
        db_path = str(Path(tmpdir) / "saturno" / "saturno.db")
        db = SinapiDBFull(db_path)
        db.connect()
        db.init_db()
        
        month = "2026-01"
        uf = "SP"
        
        # Only one price
        db.upsert_preco(month, uf, "MAT_001", "kg", 50.00, "test")
        # No price for MAT_002
        
        # Composition with both items
        db.upsert_composicao(month, "COMP_MISSING", "Partial", "m2")
        db.upsert_composition_item(month, "COMP_MISSING", "MAT_001", "Available", "kg", 10.0, "insumo")
        db.upsert_composition_item(month, "COMP_MISSING", "MAT_002", "Missing", "m3", 0.1, "insumo")
        
        db.disconnect()
        _reset_singletons()
        monkeypatch.setenv("AURION_DATA_DIR", str(tmpdir))
        
        client = TestClient(app)
        
        response = client.post(
            "/saturno/cost/compute",
            json={
                "month": "2026-01",
                "uf": "SP",
                "composition_code": "COMP_MISSING"
            }
        )
        
        data = response.json()
        assert data["ok"] is True
        assert "MAT_002" in data.get("missing_items", [])
        # Cost should only include MAT_001: 10.0 * 50.00 = 500.0
        assert data["total_cost_per_unit"] == 500.0


def test_composition_not_found(client, setup_compositions_db):
    """Test getting non-existent composition."""
    response = client.get(
        "/saturno/sinapi/compositions/NONEXISTENT",
        params={"month": "2026-01", "uf": "SP"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["ok"] is False


def test_multiple_compositions_cost_comparison(client, setup_compositions_db):
    """Test cost computation for different compositions."""
    # Wall cost
    resp_wall = client.post(
        "/saturno/cost/compute",
        json={"month": "2026-01", "uf": "SP", "composition_code": "COMP_WALL"}
    )
    wall_cost = resp_wall.json()["total_cost_per_unit"]
    
    # Slab cost
    resp_slab = client.post(
        "/saturno/cost/compute",
        json={"month": "2026-01", "uf": "SP", "composition_code": "COMP_SLAB"}
    )
    slab_cost = resp_slab.json()["total_cost_per_unit"]
    
    # Verify: SLAB should be more expensive (more labor and material)
    # SLAB: (0.15 * 150.00) + (1.0 * 80.00) = 22.5 + 80 = 102.5
    # WALL: 1305.0 (from previous test)
    # So WALL > SLAB in this case
    assert wall_cost > slab_cost


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
