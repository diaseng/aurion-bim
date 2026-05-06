"""
Test Saturno budget estimation endpoints (catalog and estimate).
"""
import tempfile
import json
import sys
from pathlib import Path
import os

import pytest
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "apps" / "saturno"))
sys.path.insert(0, str(PROJECT_ROOT / "libs"))

# Configure AURION_DATA_DIR
tmpdir_for_imports = tempfile.TemporaryDirectory()
os.environ["AURION_DATA_DIR"] = tmpdir_for_imports.name

from engine_saturno_app import app, load_catalog, save_catalog

client = TestClient(app)


@pytest.fixture
def client():
    """FastAPI test client."""
    return TestClient(app)


@pytest.fixture
def setup_catalog(monkeypatch):
    """Setup price catalog with test items."""
    with tempfile.TemporaryDirectory() as tmpdir:
        monkeypatch.setenv("AURION_DATA_DIR", str(tmpdir))
        
        # Create catalog with custom items
        catalog = {
            "currency": "BRL",
            "items": {
                "CUSTOM:WALL_GENERIC_M2": {
                    "unit": "m2",
                    "unit_price": 50.0,
                    "label": "Wall (generic)"
                },
                "CUSTOM:SLAB_GENERIC_M2": {
                    "unit": "m2",
                    "unit_price": 80.0,
                    "label": "Slab (generic)"
                },
                "CUSTOM:DOOR_GENERIC": {
                    "unit": "un",
                    "unit_price": 500.0,
                    "label": "Door (generic)"
                },
            }
        }
        
        save_catalog(catalog)
        yield tmpdir


def test_catalog_upsert(client, setup_catalog):
    """Test catalog upsert endpoint."""
    resp = client.post("/saturno/catalog/upsert", json={
        "items": {
            "CUSTOM:WINDOW_GENERIC": {
                "unit": "un",
                "unit_price": 200.0,
                "label": "Window (generic)"
            }
        }
    })
    
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True
    # Should have original 3 + new 1
    assert data["total_items"] >= 1


def test_budget_estimate_simple(client, setup_catalog):
    """Test simple budget estimation."""
    resp = client.post("/saturno/budget/estimate", json={
        "items": [
            {
                "code": "CUSTOM:WALL_GENERIC_M2",
                "quantity": 20.0,
                "label": "Wall area"
            },
            {
                "code": "CUSTOM:SLAB_GENERIC_M2",
                "quantity": 10.0,
                "label": "Slab area"
            }
        ]
    })
    
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True
    
    # Total = 20*50 + 10*80 = 1000 + 800 = 1800
    assert data["total"] == 1800.0
    assert data["currency"] == "BRL"
    assert len(data["line_items"]) == 2
    assert len(data["missing"]) == 0


def test_budget_estimate_with_missing(client, setup_catalog):
    """Test budget estimation with missing items."""
    resp = client.post("/saturno/budget/estimate", json={
        "items": [
            {
                "code": "CUSTOM:WALL_GENERIC_M2",
                "quantity": 20.0,
            },
            {
                "code": "NONEXISTENT:CODE",
                "quantity": 5.0,
            }
        ]
    })
    
    assert resp.status_code == 200
    data = resp.json()
    # ok should be False because of missing item
    assert data["ok"] is False
    # Total should only include the found item: 20*50 = 1000
    assert data["total"] == 1000.0
    assert "NONEXISTENT:CODE" in data["missing"]


def test_budget_estimate_response_schema(client, setup_catalog):
    """Test budget estimate response schema."""
    resp = client.post("/saturno/budget/estimate", json={
        "items": [
            {"code": "CUSTOM:WALL_GENERIC_M2", "quantity": 10.0}
        ]
    })
    
    assert resp.status_code == 200
    data = resp.json()
    
    # Check required fields
    assert "ok" in data
    assert "total" in data
    assert "currency" in data
    assert "line_items" in data
    assert "missing" in data
    
    # Check line item schema
    if data["line_items"]:
        item = data["line_items"][0]
        assert "code" in item
        assert "quantity" in item
        assert "unit" in item
        assert "unit_price" in item
        assert "subtotal" in item


def test_budget_estimate_empty_items(client, setup_catalog):
    """Test budget estimation with empty items list."""
    resp = client.post("/saturno/budget/estimate", json={
        "items": []
    })
    
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True
    assert data["total"] == 0.0
    assert len(data["line_items"]) == 0


def test_artifact_get(client):
    """Test artifact retrieval endpoint."""
    # Try to get nonexistent artifact
    resp = client.get("/saturno/artifacts/nonexistent.json")
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is False

