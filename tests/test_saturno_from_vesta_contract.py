"""
Test Vesta -> Saturno integration contract without HTTP requests (all in-process)
"""

import tempfile
import json
import pytest
from pathlib import Path
import sys
import os

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "apps" / "vesta"))
sys.path.insert(0, str(PROJECT_ROOT / "apps" / "saturno"))
sys.path.insert(0, str(PROJECT_ROOT / "libs"))

# Configure AURION_DATA_DIR 
tmpdir_for_imports = tempfile.TemporaryDirectory()
os.environ["AURION_DATA_DIR"] = tmpdir_for_imports.name

from fastapi.testclient import TestClient
from engine_vesta_app import app as vesta_app
from engine_saturno_app import app as saturno_app, save_catalog


@pytest.fixture
def vesta_client():
    """FastAPI test client for Vesta."""
    return TestClient(vesta_app)


@pytest.fixture
def saturno_client():
    """FastAPI test client for Saturno."""
    return TestClient(saturno_app)


@pytest.fixture
def setup_vesta_scene(vesta_client):
    """Create a test scene in Vesta."""
    # Create level
    level_resp = vesta_client.post("/vesta/levels", json={
        "id": "L1",
        "name": "Ground Floor",
        "elevation_m": 0.0
    })
    assert level_resp.status_code == 200

    # Create 4 walls (5m x 4m rectangle)
    walls = [
        {"id": "W1", "level_id": "L1", "x1": 0.0, "y1": 0.0, "x2": 5.0, "y2": 0.0, "height_m": 2.8, "thickness_m": 0.15},
        {"id": "W2", "level_id": "L1", "x1": 5.0, "y1": 0.0, "x2": 5.0, "y2": 4.0, "height_m": 2.8, "thickness_m": 0.15},
        {"id": "W3", "level_id": "L1", "x1": 5.0, "y1": 4.0, "x2": 0.0, "y2": 4.0, "height_m": 2.8, "thickness_m": 0.15},
        {"id": "W4", "level_id": "L1", "x1": 0.0, "y1": 4.0, "x2": 0.0, "y2": 0.0, "height_m": 2.8, "thickness_m": 0.15},
    ]
    for wall in walls:
        resp = vesta_client.post("/vesta/walls", json=wall)
        assert resp.status_code == 200

    # Create door
    door_resp = vesta_client.post("/vesta/doors", json={
        "id": "D1",
        "wall_id": "W1",
        "level_id": "L1",
        "width_m": 0.9,
        "height_m": 2.1,
        "offset_m": 1.0
    })
    assert door_resp.status_code == 200

    # Create window
    window_resp = vesta_client.post("/vesta/windows", json={
        "id": "WIN1",
        "wall_id": "W2",
        "level_id": "L1",
        "width_m": 1.2,
        "height_m": 1.2,
        "offset_m": 1.5
    })
    assert window_resp.status_code == 200

    # Create slab
    slab_resp = vesta_client.post("/vesta/slabs", json={
        "id": "S1",
        "level_id": "L1",
        "polygon": [[0.0, 0.0], [5.0, 0.0], [5.0, 4.0], [0.0, 4.0]],
        "thickness_m": 0.12
    })
    assert slab_resp.status_code == 200

    return True


@pytest.fixture
def setup_saturno_catalog(monkeypatch):
    """Setup Saturno price catalog."""
    with tempfile.TemporaryDirectory() as tmpdir:
        monkeypatch.setenv("AURION_DATA_DIR", str(tmpdir))
        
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
            }
        }
        
        save_catalog(catalog)
        yield tmpdir


def test_vesta_quantities_contract(vesta_client, setup_vesta_scene):
    """Test that Vesta quantities endpoint returns valid contract."""
    resp = vesta_client.get("/vesta/scene/quantities")
    assert resp.status_code == 200
    
    data = resp.json()
    
    # Validate structure
    assert data["version"] == "1"
    assert "project" in data
    assert "levels" in data
    assert "quantities" in data
    assert "elements" in data
    
    # Validate quantities
    qty = data["quantities"]
    assert qty["wall_area_m2"] > 0
    assert qty["slab_area_m2"] > 0
    assert qty["doors_count"] == 1
    assert qty["windows_count"] == 1  # We created 1 window in setup


def test_vesta_to_saturno_quantity_mapping(vesta_client, saturno_client, setup_vesta_scene, setup_saturno_catalog):
    """
    Test the full contract:
    1. Get quantities from Vesta
    2. Map to Saturno items
    3. Estimate budget
    """
    # Step 1: Get quantities from Vesta
    vesta_resp = vesta_client.get("/vesta/scene/quantities")
    assert vesta_resp.status_code == 200
    vesta_data = vesta_resp.json()
    
    # Extract quantities
    qty = vesta_data["quantities"]
    wall_area = qty["wall_area_m2"]
    slab_area = qty["slab_area_m2"]
    
    assert wall_area > 0
    assert slab_area > 0
    
    # Step 2: Call Saturno estimate with mapped items
    saturno_payload = {
        "items": [
            {
                "code": "CUSTOM:WALL_GENERIC_M2",
                "quantity": wall_area,
                "label": "Walls from Vesta"
            },
            {
                "code": "CUSTOM:SLAB_GENERIC_M2",
                "quantity": slab_area,
                "label": "Slabs from Vesta"
            }
        ]
    }
    
    saturno_resp = saturno_client.post("/saturno/budget/estimate", json=saturno_payload)
    assert saturno_resp.status_code == 200
    
    budget = saturno_resp.json()
    assert budget["ok"] is True
    
    # Verify calculation
    # Wall: 14m² * 50 = 700; Slab: 20m² * 80 = 1600; Total: 2300
    expected_total = wall_area * 50.0 + slab_area * 80.0
    assert budget["total"] == pytest.approx(expected_total, abs=0.01)
    
    # Verify line items
    assert len(budget["line_items"]) == 2
    
    wall_line = [l for l in budget["line_items"] if "WALL" in l["code"]]
    assert len(wall_line) == 1
    assert wall_line[0]["subtotal"] == pytest.approx(wall_area * 50.0, abs=0.01)
    
    slab_line = [l for l in budget["line_items"] if "SLAB" in l["code"]]
    assert len(slab_line) == 1
    assert slab_line[0]["subtotal"] == pytest.approx(slab_area * 80.0, abs=0.01)


def test_vesta_quantities_with_elements(vesta_client, setup_vesta_scene):
    """Test that elements list is properly populated for traceability."""
    resp = vesta_client.get("/vesta/scene/quantities")
    assert resp.status_code == 200
    
    data = resp.json()
    elements = data["elements"]
    
    # Verify element structure
    assert len(elements) > 0
    
    # Check wall elements
    wall_elements = [e for e in elements if e["type"] == "wall"]
    assert len(wall_elements) == 4
    for wall in wall_elements:
        assert "id" in wall
        assert "area_m2" in wall
        assert "level_id" in wall
        assert wall["area_m2"] > 0
    
    # Check slab elements
    slab_elements = [e for e in elements if e["type"] == "slab"]
    assert len(slab_elements) == 1
    assert slab_elements[0]["area_m2"] == pytest.approx(20.0, abs=0.01)
    
    # Check door elements
    door_elements = [e for e in elements if e["type"] == "door"]
    assert len(door_elements) == 1


def test_vesta_levels_in_contract(vesta_client, setup_vesta_scene):
    """Test that levels are included in quantities response."""
    resp = vesta_client.get("/vesta/scene/quantities")
    assert resp.status_code == 200
    
    data = resp.json()
    levels = data["levels"]
    
    # Should have at least 1 level (L1)
    assert len(levels) >= 1
    
    # Check level structure
    level_ids = [l["id"] for l in levels]
    assert "L1" in level_ids
    
    l1 = [l for l in levels if l["id"] == "L1"][0]
    assert "name" in l1
    assert "elevation_m" in l1


def test_saturno_budget_handles_zero_quantities(saturno_client, setup_saturno_catalog):
    """Test that Saturno handles zero quantities gracefully."""
    resp = saturno_client.post("/saturno/budget/estimate", json={
        "items": [
            {"code": "CUSTOM:WALL_GENERIC_M2", "quantity": 0.0},
            {"code": "CUSTOM:SLAB_GENERIC_M2", "quantity": 0.0}
        ]
    })
    
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True
    assert data["total"] == 0.0
    assert len(data["line_items"]) == 2  # Items still listed even with zero qty