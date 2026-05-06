"""Tests for parametric wall updates."""
import pytest
from fastapi.testclient import TestClient
from apps.vesta.engine_vesta_app import app

client = TestClient(app)


def test_wall_update_basic():
    """Test basic wall update without snapping."""
    # Create a test wall first
    wall_data = {
        "id": "TEST_WALL_1",
        "level_id": "L1",
        "x1": 0.0,
        "y1": 0.0,
        "x2": 5.0,
        "y2": 0.0,
        "height_m": 2.8,
        "thickness_m": 0.15,
        "material": "Generic"
    }

    # Create wall
    response = client.post("/vesta/walls", json=wall_data)
    assert response.status_code == 200

    # Update wall
    update_data = {
        "id": "TEST_WALL_1",
        "x1": 1.0,
        "y1": 1.0,
        "x2": 6.0,
        "y2": 1.0,
        "apply_snapping": False
    }

    response = client.post("/vesta/walls/update", json=update_data)
    assert response.status_code == 200
    assert response.json()["ok"] is True
    assert response.json()["updated"] is True

    # Verify update
    response = client.get("/vesta/walls/TEST_WALL_1")
    assert response.status_code == 200
    wall = response.json()
    assert wall["x1"] == 1.0
    assert wall["y1"] == 1.0
    assert wall["x2"] == 6.0
    assert wall["y2"] == 1.0


def test_wall_update_with_snapping():
    """Test wall update with geometric snapping."""
    # Create test walls for snapping targets
    wall1_data = {
        "id": "SNAP_WALL_1",
        "level_id": "L1",
        "x1": 0.0,
        "y1": 0.0,
        "x2": 5.0,
        "y2": 0.0,
        "height_m": 2.8,
        "thickness_m": 0.15,
        "material": "Generic"
    }

    wall2_data = {
        "id": "SNAP_WALL_2",
        "level_id": "L1",
        "x1": 5.0,
        "y1": 0.0,
        "x2": 5.0,
        "y2": 5.0,
        "height_m": 2.8,
        "thickness_m": 0.15,
        "material": "Generic"
    }

    client.post("/vesta/walls", json=wall1_data)
    client.post("/vesta/walls", json=wall2_data)

    # Update wall with snapping near vertex
    update_data = {
        "id": "SNAP_WALL_1",
        "x1": 4.98,  # Close to (5.0, 0.0) vertex
        "y1": 0.02,
        "x2": 9.0,
        "y2": 0.0,
        "apply_snapping": True,
        "snap_vertex_tolerance": 0.05
    }

    response = client.post("/vesta/walls/update", json=update_data)
    assert response.status_code == 200
    assert response.json()["snapped"] is True

    # Verify snapping occurred
    response = client.get("/vesta/walls/SNAP_WALL_1")
    wall = response.json()
    assert wall["x1"] == 5.0  # Should snap to vertex
    assert wall["y1"] == 0.0


def test_wall_update_not_found():
    """Test updating non-existent wall."""
    update_data = {
        "id": "NON_EXISTENT_WALL",
        "x1": 1.0,
        "y1": 1.0,
        "x2": 6.0,
        "y2": 1.0,
        "apply_snapping": False
    }

    response = client.post("/vesta/walls/update", json=update_data)
    assert response.status_code == 404
    assert "wall not found" in response.json()["detail"]