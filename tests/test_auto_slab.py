"""Tests for auto slab generation."""
import pytest
from fastapi.testclient import TestClient
from apps.vesta.engine_vesta_app import app

client = TestClient(app)


def test_auto_slab_from_walls():
    """Test automatic slab generation from wall loop."""
    # Create walls forming a rectangle with unique IDs
    walls_data = [
        {
            "id": "RECT_WALL_A1",
            "level_id": "L1",
            "x1": 0.0, "y1": 0.0,
            "x2": 5.0, "y2": 0.0,
            "height_m": 2.8,
            "thickness_m": 0.15,
            "material": "Generic"
        },
        {
            "id": "RECT_WALL_A2",
            "level_id": "L1",
            "x1": 5.0, "y1": 0.0,
            "x2": 5.0, "y2": 4.0,
            "height_m": 2.8,
            "thickness_m": 0.15,
            "material": "Generic"
        },
        {
            "id": "RECT_WALL_A3",
            "level_id": "L1",
            "x1": 5.0, "y1": 4.0,
            "x2": 0.0, "y2": 4.0,
            "height_m": 2.8,
            "thickness_m": 0.15,
            "material": "Generic"
        },
        {
            "id": "RECT_WALL_A4",
            "level_id": "L1",
            "x1": 0.0, "y1": 4.0,
            "x2": 0.0, "y2": 0.0,
            "height_m": 2.8,
            "thickness_m": 0.15,
            "material": "Generic"
        }
    ]

    # Create walls
    for wall in walls_data:
        response = client.post("/vesta/walls", json=wall)
        assert response.status_code == 200

    # Generate auto slab
    slab_request = {
        "level_id": "L1",
        "thickness_m": 0.12,
        "material": "Concrete",
        "auto_id": True
    }

    response = client.post("/vesta/slabs/auto_from_walls", json=slab_request)
    assert response.status_code == 200
    assert response.json()["ok"] is True
    assert response.json()["created"] is True
    # Note: walls_used may include walls from other tests, so just check it's >= 4
    assert response.json()["walls_used"] >= 4

    # Verify slab was created
    slab_id = response.json()["item"]["id"]
    response = client.get(f"/vesta/slabs/{slab_id}")
    assert response.status_code == 200
    slab = response.json()
    assert slab["level_id"] == "L1"
    assert slab["thickness_m"] == 0.12
    assert slab["material"] == "Concrete"
    assert isinstance(slab["polygon"], list)
    assert len(slab["polygon"]) >= 3  # Should be a polygon


def test_auto_slab_insufficient_walls():
    """Test auto slab with insufficient walls."""
    # Create only 2 walls with unique IDs
    walls_data = [
        {
            "id": "FEW_WALL_B1",
            "level_id": "L2",  # Use different level to isolate
            "x1": 0.0, "y1": 0.0,
            "x2": 5.0, "y2": 0.0,
            "height_m": 2.8,
            "thickness_m": 0.15,
            "material": "Generic"
        },
        {
            "id": "FEW_WALL_B2",
            "level_id": "L2",
            "x1": 5.0, "y1": 0.0,
            "x2": 5.0, "y2": 4.0,
            "height_m": 2.8,
            "thickness_m": 0.15,
            "material": "Generic"
        }
    ]

    for wall in walls_data:
        client.post("/vesta/walls", json=wall)

    # Try to generate auto slab
    slab_request = {
        "level_id": "L2",  # Use the same level
        "thickness_m": 0.12,
        "material": "Concrete",
        "auto_id": True
    }

    response = client.post("/vesta/slabs/auto_from_walls", json=slab_request)
    assert response.status_code == 400
    assert "need at least 3 walls" in response.json()["detail"]


def test_scene_graph():
    """Test scene graph retrieval."""
    # Create some test elements
    wall_data = {
        "id": "GRAPH_WALL",
        "level_id": "L1",
        "x1": 0.0, "y1": 0.0,
        "x2": 5.0, "y2": 0.0,
        "height_m": 2.8,
        "thickness_m": 0.15,
        "material": "Generic"
    }

    slab_data = {
        "id": "GRAPH_SLAB",
        "level_id": "L1",
        "polygon": [[0, 0], [5, 0], [5, 4], [0, 4]],
        "thickness_m": 0.12,
        "material": "Concrete"
    }

    client.post("/vesta/walls", json=wall_data)
    client.post("/vesta/slabs", json=slab_data)

    # Get scene graph
    response = client.get("/vesta/scene/graph")
    assert response.status_code == 200

    graph = response.json()
    assert "nodes" in graph
    assert "constraints" in graph
    assert "relations" in graph

    # Check nodes
    nodes = graph["nodes"]
    assert len(nodes) >= 2  # At least wall and slab

    wall_node = next((n for n in nodes if n["id"] == "GRAPH_WALL"), None)
    assert wall_node is not None
    assert wall_node["type"] == "wall"
    assert "params" in wall_node
    assert wall_node["params"]["start"] == [0.0, 0.0]
    assert wall_node["params"]["end"] == [5.0, 0.0]

    slab_node = next((n for n in nodes if n["id"] == "GRAPH_SLAB"), None)
    assert slab_node is not None
    assert slab_node["type"] == "slab"
    assert "params" in slab_node
    assert slab_node["params"]["polygon"] == [[0, 0], [5, 0], [5, 4], [0, 4]]