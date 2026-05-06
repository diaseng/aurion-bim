import pytest
from apps.apolo.engine_apolo_app import app
from fastapi.testclient import TestClient

client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "apolo"}

def test_capabilities():
    response = client.get("/capabilities")
    assert response.status_code == 200
    data = response.json()
    assert data["service"] == "apolo"
    assert "solar-systems" in str(data["endpoints"])

def test_create_solar_system():
    system_data = {
        "id": "test_system_001",
        "name": "Test Solar System",
        "panels": [],
        "inverters": [],
        "total_capacity_kw": 10.0,
        "roof_area_m2": 100.0,
        "estimated_generation_kwh_year": 15000.0,
        "created_at": "2026-03-09T10:00:00Z"
    }
    response = client.post("/solar-systems", json=system_data)
    assert response.status_code == 200
    assert "Solar system created" in response.json()["message"]

def test_get_solar_system():
    # First create a system
    system_data = {
        "id": "test_system_002",
        "name": "Test Solar System 2",
        "panels": [],
        "inverters": [],
        "total_capacity_kw": 15.0,
        "roof_area_m2": 150.0,
        "estimated_generation_kwh_year": 22500.0,
        "created_at": "2026-03-09T10:00:00Z"
    }
    client.post("/solar-systems", json=system_data)

    # Then get it
    response = client.get("/solar-systems/test_system_002")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Test Solar System 2"
    assert data["total_capacity_kw"] == 0.0
    assert data["topology_summary"]["panel_count"] == 0

def test_add_panel():
    # Create system first
    system_data = {
        "id": "test_system_003",
        "name": "Test Solar System 3",
        "panels": [],
        "inverters": [],
        "total_capacity_kw": 0.0,
        "roof_area_m2": 50.0,
        "estimated_generation_kwh_year": 0.0,
        "created_at": "2026-03-09T10:00:00Z"
    }
    client.post("/solar-systems", json=system_data)

    # Add panel
    panel_data = {
        "id": "panel_001",
        "type": "monocrystalline",
        "power_watts": 400.0,
        "efficiency": 0.22,
        "dimensions": {"width": 1.0, "height": 2.0, "thickness": 0.04},
        "tilt_angle": 30.0,
        "azimuth_angle": 180.0,
        "position": {"x": 0.0, "y": 0.0, "z": 5.0}
    }
    response = client.post("/solar-systems/test_system_003/panels", json=panel_data)
    assert response.status_code == 200
    assert "Panel added" in response.json()["message"]

def test_calculate_efficiency():
    # Create system with panels
    system_data = {
        "id": "test_system_004",
        "name": "Test Solar System 4",
        "panels": [{
            "id": "panel_001",
            "type": "monocrystalline",
            "power_watts": 400.0,
            "efficiency": 0.22,
            "dimensions": {"width": 1.0, "height": 2.0, "thickness": 0.04},
            "tilt_angle": 30.0,
            "azimuth_angle": 180.0,
            "position": {"x": 0.0, "y": 0.0, "z": 5.0}
        }],
        "inverters": [],
        "total_capacity_kw": 0.4,
        "roof_area_m2": 50.0,
        "estimated_generation_kwh_year": 600.0,
        "created_at": "2026-03-09T10:00:00Z"
    }
    client.post("/solar-systems", json=system_data)

    # Calculate efficiency
    location_data = {"solar_irradiance_factor": 1.1}
    response = client.post("/solar-systems/test_system_004/calculate-efficiency", json=location_data)
    assert response.status_code == 200
    data = response.json()
    assert "overall_efficiency" in data
    assert data["base_panel_efficiency"] == 0.22
    assert data["location_factor"] == 1.1
    assert data["string_count"] >= 1
    assert data["alignment_source"] in {"manual", "vesta", "topos"}

def test_topology_alignment_and_cost_link():
    system_data = {
        "id": "test_system_topology_001",
        "name": "Topology System",
        "panels": [],
        "inverters": [],
        "total_capacity_kw": 0.0,
        "roof_area_m2": 120.0,
        "estimated_generation_kwh_year": 0.0,
        "created_at": "2026-03-09T10:00:00Z",
        "alignment_context": {
            "reference_module": "vesta",
            "roof_face_id": "roof_south",
            "roof_tilt_deg": 17.0,
            "roof_azimuth_deg": 185.0,
        },
        "cost_link": {
            "scope": "saturno",
            "budget_group": "solar_pv",
            "phase": "executive",
        },
    }
    create_response = client.post("/solar-systems", json=system_data)
    assert create_response.status_code == 200

    panel_data = {
        "id": "panel_top_001",
        "type": "monocrystalline",
        "power_watts": 550.0,
        "efficiency": 0.22,
        "dimensions": {"width": 1.13, "height": 2.28, "thickness": 0.04},
        "tilt_angle": 17.0,
        "azimuth_angle": 185.0,
        "position": {"x": 0.0, "y": 0.0, "z": 0.12},
        "string_id": "STR_A",
        "roof_face_id": "roof_south",
    }
    inverter_data = {
        "id": "inv_top_001",
        "type": "string",
        "power_rating_kw": 8.0,
        "efficiency": 0.97,
        "mppt_channels": 2,
        "group_id": "GROUP_A",
        "input_string_ids": ["STR_A"],
        "position": {"x": -1.8, "y": 0.0, "z": 1.1},
    }
    assert client.post("/solar-systems/test_system_topology_001/panels", json=panel_data).status_code == 200
    assert client.post("/solar-systems/test_system_topology_001/inverters", json=inverter_data).status_code == 200

    topology_response = client.get("/solar-systems/test_system_topology_001/topology")
    assert topology_response.status_code == 200
    topology = topology_response.json()
    assert topology["alignment"]["reference_module"] == "vesta"
    assert topology["alignment"]["roof_face_id"] == "roof_south"
    assert topology["cost_link"]["scope"] == "saturno"
    assert topology["strings"][0]["string_id"] == "STR_A"
    assert topology["inverter_groups"][0]["group_id"] == "GROUP_A"

def test_simulate_generation():
    # Create system
    system_data = {
        "id": "test_system_005",
        "name": "Test Solar System 5",
        "panels": [{
            "id": "panel_005",
            "type": "monocrystalline",
            "power_watts": 5000.0,
            "efficiency": 0.22,
            "dimensions": {"width": 1.0, "height": 2.0, "thickness": 0.04},
            "tilt_angle": 18.0,
            "azimuth_angle": 180.0,
            "position": {"x": 0.0, "y": 0.0, "z": 0.12}
        }],
        "inverters": [],
        "total_capacity_kw": 5.0,
        "roof_area_m2": 50.0,
        "estimated_generation_kwh_year": 7500.0,
        "created_at": "2026-03-09T10:00:00Z"
    }
    client.post("/solar-systems", json=system_data)

    # Simulate generation
    sim_params = {
        "annual_sunlight_hours": 1600,
        "system_efficiency": 0.8,
        "annual_degradation": 0.005
    }
    response = client.post("/solar-systems/test_system_005/simulate-generation", json=sim_params)
    assert response.status_code == 200
    data = response.json()
    assert "annual_generation_kwh" in data
    assert "monthly_generation_kwh" in data
    assert "capacity_factor" in data
    # Expected: 5kW * 1600h * 0.8 * 0.995 ~= 6368 kWh/year
    assert abs(data["annual_generation_kwh"] - 6368) < 100  # Allow some tolerance
