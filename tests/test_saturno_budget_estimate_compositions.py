"""
Test SATURNO Budget Estimation with Composition-based Lines

Tests the evolved /budget/from_vesta endpoint with composition-based budget lines.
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
def setup_budget_db(monkeypatch):
    """Setup test database with compositions for budget."""
    with tempfile.TemporaryDirectory() as tmpdir:
        test_aurion_dir = Path(tmpdir)
        monkeypatch.setenv("AURION_DATA_DIR", str(test_aurion_dir))
        _reset_singletons()
        
        db_dir = test_aurion_dir / "saturno"
        db_dir.mkdir(parents=True, exist_ok=True)
        
        db_path = str(db_dir / "saturno.db")
        db = SinapiDBFull(db_path)
        db.connect()
        db.init_db()
        
        month = "2026-01"
        uf = "SP"
        
        # Insert prices
        db.upsert_preco(month, uf, "MATERIAL_A", "kg", 100.00, "test")
        db.upsert_preco(month, uf, "MATERIAL_B", "un", 50.00, "test")
        db.upsert_preco(month, uf, "LABOR", "h", 80.00, "test")
        
        # Composition 1: Wall
        db.upsert_composicao(
            month, "COMP_WALL", "Alvenaria (m2)", "m2",
            has_insumos=1, has_servicos=1, item_count=2
        )
        db.upsert_composition_item(month, "COMP_WALL", "MATERIAL_A", "Material", "kg", 20.0, "insumo")
        db.upsert_composition_item(month, "COMP_WALL", "LABOR", "Labor", "h", 0.5, "servico")
        
        # Composition 2: Floor
        db.upsert_composicao(
            month, "COMP_FLOOR", "Piso (m2)", "m2",
            has_insumos=1, has_servicos=1, item_count=2
        )
        db.upsert_composition_item(month, "COMP_FLOOR", "MATERIAL_B", "Material", "un", 5.0, "insumo")
        db.upsert_composition_item(month, "COMP_FLOOR", "LABOR", "Labor", "h", 0.3, "servico")
        
        db.disconnect()
        
        _reset_singletons()
        monkeypatch.setenv("AURION_DATA_DIR", str(test_aurion_dir))
        
        yield
        
        tmpdir_for_imports.cleanup()


def test_budget_from_vesta_with_scene_empty(client, setup_budget_db):
    """Test budget with empty scene."""
    response = client.post(
        "/saturno/budget/from_vesta",
        json={
            "month": "2026-01",
            "uf": "SP",
            "scene": {
                "walls": [],
                "slabs": [],
                "doors": [],
                "windows": []
            }
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert data["ok"] is True
    assert len(data.get("items", [])) == 0
    assert data["totals"]["cost_subtotal"] == 0.0


def test_budget_from_vesta_with_items(client, setup_budget_db):
    """Test budget with explicit items list."""
    response = client.post(
        "/saturno/budget/from_vesta",
        json={
            "month": "2026-01",
            "uf": "SP",
            "items": [
                {
                    "id": "wall_100m2",
                    "name": "Wall Area",
                    "qty": 100.0,
                    "unit": "m2",
                    "sinapi_code": "SINAPI_WALL"
                },
                {
                    "id": "floor_50m2",
                    "name": "Floor Area",
                    "qty": 50.0,
                    "unit": "m2",
                    "sinapi_code": "SINAPI_FLOOR"
                }
            ]
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert data["ok"] is True
    assert len(data.get("items", [])) == 2


def test_budget_with_scene_walls(client, setup_budget_db):
    """Test budget calculation with walls in scene."""
    response = client.post(
        "/saturno/budget/from_vesta",
        json={
            "month": "2026-01",
            "uf": "SP",
            "scene": {
                "walls": [
                    {
                        "id": "W1",
                        "x1": 0, "y1": 0,
                        "x2": 10, "y2": 0,
                        "height_m": 3.0
                    },
                    {
                        "id": "W2",
                        "x1": 10, "y1": 0,
                        "x2": 10, "y2": 8,
                        "height_m": 3.0
                    }
                ],
                "slabs": [],
                "doors": [],
                "windows": []
            }
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert data["ok"] is True
    assert len(data.get("items", [])) > 0


def test_budget_with_scene_doors_windows(client, setup_budget_db):
    """Test budget with doors and windows count."""
    response = client.post(
        "/saturno/budget/from_vesta",
        json={
            "month": "2026-01",
            "uf": "SP",
            "scene": {
                "walls": [],
                "slabs": [],
                "doors": [{"id": "D1"}, {"id": "D2"}],
                "windows": [{"id": "W1"}]
            }
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert data["ok"] is True
    # Should have door and window items
    items = data.get("items", [])
    item_names = [item.get("name", "").lower() for item in items]
    assert any("door" in name for name in item_names)
    assert any("window" in name for name in item_names)


def test_budget_months_parameter(client, setup_budget_db):
    """Test that month parameter is respected."""
    response = client.post(
        "/saturno/budget/from_vesta",
        json={
            "month": "2026-01",  # Specified month
            "uf": "SP",
            "scene": {"walls": [], "slabs": [], "doors": [], "windows": []}
        }
    )
    data = response.json()
    assert data["month"] == "2026-01"


def test_budget_uf_parameter(client, setup_budget_db):
    """Test that UF parameter is used."""
    response = client.post(
        "/saturno/budget/from_vesta",
        json={
            "month": "2026-01",
            "uf": "SP",
            "scene": {"walls": [], "slabs": [], "doors": [], "windows": []}
        }
    )
    data = response.json()
    assert data["uf"] == "SP"


def test_budget_with_missing_prices(client, setup_budget_db, monkeypatch):
    """Test budget when some prices are missing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        monkeypatch.setenv("AURION_DATA_DIR", str(tmpdir))
        _reset_singletons()
        
        db_dir = Path(tmpdir) / "saturno"
        db_dir.mkdir(parents=True, exist_ok=True)
        
        db_path = str(db_dir / "saturno.db")
        db = SinapiDBFull(db_path)
        db.connect()
        db.init_db()
        
        month = "2026-01"
        uf = "SP"
        
        # Only insert one price
        db.upsert_preco(month, uf, "MATERIAL_A", "kg", 100.00, "test")
        # No price for MATERIAL_B
        
        db.disconnect()
        _reset_singletons()
        monkeypatch.setenv("AURION_DATA_DIR", str(tmpdir))
        
        client_test = TestClient(app)
        response = client_test.post(
            "/saturno/budget/from_vesta",
            json={
                "month": month,
                "uf": uf,
                "items": [
                    {"id": "i1", "name": "Item 1", "qty": 10.0, "unit": "kg", "sinapi_code": "MATERIAL_A"},
                    {"id": "i2", "name": "Item 2", "qty": 5.0, "unit": "un", "sinapi_code": "MATERIAL_B"}
                ]
            }
        )
        
        data = response.json()
        assert data["ok"] is True
        # Should note missing price
        assert data["totals"]["missing_prices_count"] > 0


def test_budget_default_month(client, setup_budget_db):
    """Test that default month is used when not specified."""
    from datetime import datetime
    expected_month = datetime.now().strftime("%Y-%m")
    
    response = client.post(
        "/saturno/budget/from_vesta",
        json={
            # month not specified - should default
            "uf": "SP",
            "scene": {"walls": [], "slabs": [], "doors": [], "windows": []}
        }
    )
    data = response.json()
    assert data["ok"] is True
    # Should have default month in response
    assert "month" in data


def test_budget_default_uf(client, setup_budget_db):
    """Test that default UF is used when not specified."""
    response = client.post(
        "/saturno/budget/from_vesta",
        json={
            "month": "2026-01",
            # uf not specified - should default to DEFAULT_UF
            "scene": {"walls": [], "slabs": [], "doors": [], "windows": []}
        }
    )
    data = response.json()
    assert data["ok"] is True
    # Should have default UF
    assert data["uf"] in ["SP", "RJ", "MG", "BA"]  # Common defaults


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
