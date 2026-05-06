"""
Test Vesta /vesta/scene/quantities endpoint
"""

import tempfile
import json
import pytest
from pathlib import Path
from datetime import datetime
import sys
import os

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "apps" / "vesta"))
sys.path.insert(0, str(PROJECT_ROOT / "libs"))

# Configure AURION_DATA_DIR for Vesta
tmpdir_for_imports = tempfile.TemporaryDirectory()
os.environ["AURION_DATA_DIR"] = tmpdir_for_imports.name

from engine_vesta_app import app
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    """FastAPI test client."""
    return TestClient(app)


@pytest.fixture
def setup_scene(client):
    """Setup a simple scene with levels, walls, slabs, doors."""
    # Create level
    level_resp = client.post("/vesta/levels", json={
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
        resp = client.post("/vesta/walls", json=wall)
        assert resp.status_code == 200

    # Create-door in W1
    door_resp = client.post("/vesta/doors", json={
        "id": "D1",
        "wall_id": "W1",
        "level_id": "L1",
        "width_m": 0.9,
        "height_m": 2.1,
        "offset_m": 1.0
    })
    assert door_resp.status_code == 200

    # Create window in W2
    window_resp = client.post("/vesta/windows", json={
        "id": "WIN1",
        "wall_id": "W2",
        "level_id": "L1",
        "width_m": 1.2,
        "height_m": 1.2,
        "offset_m": 1.5
    })
    assert window_resp.status_code == 200

    # Create slab
    slab_resp = client.post("/vesta/slabs", json={
        "id": "S1",
        "level_id": "L1",
        "polygon": [[0.0, 0.0], [5.0, 0.0], [5.0, 4.0], [0.0, 4.0]],
        "thickness_m": 0.12
    })
    assert slab_resp.status_code == 200

    return True


def test_quantities_endpoint_exists(client):
    """Test that /vesta/scene/quantities endpoint exists."""
    resp = client.get("/vesta/scene/quantities")
    assert resp.status_code == 200


def test_quantities_response_schema(client, setup_scene):
    """Test that quantities response matches schema."""
    resp = client.get("/vesta/scene/quantities")
    assert resp.status_code == 200
    
    data = resp.json()
    
    # Check required keys
    assert "version" in data
    assert "project" in data
    assert "levels" in data
    assert "quantities" in data
    assert "elements" in data
    
    # Check version
    assert data["version"] == "1"
    
    # Check project structure
    project = data["project"]
    assert "id" in project
    assert "name" in project
    assert "units" in project


def test_quantities_aggregates(client, setup_scene):
    """Test that quantities aggregate correctly."""
    resp = client.get("/vesta/scene/quantities")
    assert resp.status_code == 200
    
    data = resp.json()
    qty = data["quantities"]
    
    # Verify basic quantities exist
    assert "wall_area_m2" in qty
    assert "wall_volume_m3" in qty
    assert "slab_area_m2" in qty
    assert "slab_volume_m3" in qty
    assert "openings_count" in qty
    assert "doors_count" in qty
    assert "windows_count" in qty
    
    # Verify counts
    assert qty["doors_count"] == 1
    assert qty["windows_count"] == 1
    assert qty["openings_count"] == 2


def test_quantities_elements(client, setup_scene):
    """Test that elements list is properly populated."""
    resp = client.get("/vesta/scene/quantities")
    assert resp.status_code == 200
    
    data = resp.json()
    elements = data["elements"]
    
    # Should have walls + slab + door + window
    assert len(elements) > 0
    
    # Check wall elements
    wall_elements = [e for e in elements if e["type"] == "wall"]
    assert len(wall_elements) == 4
    for wall in wall_elements:
        assert "id" in wall
        assert "area_m2" in wall
        assert "volume_m3" in wall
        assert "level_id" in wall
        assert wall["area_m2"] > 0
    
    # Check slab elements
    slab_elements = [e for e in elements if e["type"] == "slab"]
    assert len(slab_elements) == 1
    slab = slab_elements[0]
    assert slab["area_m2"] == pytest.approx(20.0, abs=0.01)  # 5*4
    
    # Check door and window
    door_elements = [e for e in elements if e["type"] == "door"]
    assert len(door_elements) == 1
    
    window_elements = [e for e in elements if e["type"] == "window"]
    assert len(window_elements) == 1


def test_quantities_with_no_scene(client):
    """Test quantities when no scene exists."""
    resp = client.get("/vesta/scene/quantities")
    assert resp.status_code == 200
    
    data = resp.json()
    # Should still return valid schema even with empty scene
    assert "version" in data
    assert "quantities" in data
    assert "elements" in data