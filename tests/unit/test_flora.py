"""
Tests for Flora Engine Module
"""

import pytest
from fastapi.testclient import TestClient
from apps.flora.engine_flora_app import app

client = TestClient(app)

def test_health():
    """Test health endpoint"""
    response = client.get("/flora/health")
    assert response.status_code == 200
    data = response.json()
    assert data["ok"] is True
    assert "ts" in data

def test_capabilities():
    """Test capabilities endpoint"""
    response = client.get("/flora/capabilities")
    assert response.status_code == 200
    data = response.json()
    assert "service" in data
    assert "routes" in data
    assert len(data["routes"]) > 0

def test_create_plant():
    """Test creating a plant"""
    plant_data = {
        "id": "test_plant_001",
        "species": "Oak Tree",
        "position": [10.0, 5.0, 0.0],
        "height": 8.0,
        "canopy_radius": 3.0,
        "sinapi_code": "15.01.001"
    }
    response = client.post("/flora/plants", json=plant_data)
    assert response.status_code == 200
    assert "Plant created" in response.json()["message"]

def test_get_plants():
    """Test getting plants"""
    response = client.get("/flora/plants")
    assert response.status_code == 200
    assert "plants" in response.json()

def test_create_irrigation():
    """Test creating irrigation system"""
    irrigation_data = {
        "id": "test_irrigation_001",
        "type": "drip",
        "coverage_area": 50.0,
        "flow_rate": 2.5,
        "sinapi_code": "16.01.001"
    }
    response = client.post("/flora/irrigation", json=irrigation_data)
    assert response.status_code == 200
    assert "Irrigation system created" in response.json()["message"]

def test_get_irrigation():
    """Test getting irrigation systems"""
    response = client.get("/flora/irrigation")
    assert response.status_code == 200
    assert "systems" in response.json()

def test_create_terrain():
    """Test creating terrain element"""
    terrain_data = {
        "id": "test_terrain_001",
        "type": "grass",
        "area": 100.0,
        "thickness": 0.1,
        "sinapi_code": "17.01.001"
    }
    response = client.post("/flora/terrain", json=terrain_data)
    assert response.status_code == 200
    assert "Terrain element created" in response.json()["message"]

def test_get_terrain():
    """Test getting terrain elements"""
    response = client.get("/flora/terrain")
    assert response.status_code == 200
    assert "elements" in response.json()

def test_submit_job():
    """Test job submission"""
    job_data = {
        "kind": "generate_landscape",
        "data": {
            "area_m2": 200,
            "climate": "tropical"
        }
    }
    response = client.post("/flora/jobs/submit", json=job_data)
    assert response.status_code == 200
    assert "job_id" in response.json()

def test_get_job():
    """Test getting job status"""
    # First submit a job
    job_data = {"kind": "test_job", "data": {}}
    submit_response = client.post("/flora/jobs/submit", json=job_data)
    job_id = submit_response.json()["job_id"]

    # Then get it
    response = client.get(f"/flora/jobs/{job_id}")
    assert response.status_code == 200
    assert response.json()["job_id"] == job_id