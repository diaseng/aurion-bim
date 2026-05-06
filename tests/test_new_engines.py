"""Test suite for Aurion BIM engine modules."""
import pytest
import json
import uuid
from pathlib import Path
import sys
import os

# Add libs to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "libs"))

from fastapi.testclient import TestClient
from common.engine_module_utils import now_iso

# Import engine apps
from apps.poseidon.engine_poseidon_app import app as poseidon_app
from apps.hephaestus.engine_hephaestus_app import app as hephaestus_app
from apps.athena.engine_athena_app import app as athena_app
from apps.apollo.engine_apollo_app import app as apollo_app

# Test clients
poseidon_client = TestClient(poseidon_app)
hephaestus_client = TestClient(hephaestus_app)
athena_client = TestClient(athena_app)
apollo_client = TestClient(apollo_app)

# Test data
TEST_MODEL_DATA = {
    "elements": [
        {"id": "elem1", "type": "beam", "material": "concrete"},
        {"id": "elem2", "type": "column", "material": "steel"}
    ]
}

TEST_CAMERA_SETTINGS = {
    "position": [10, 5, 3],
    "target": [0, 0, 0],
    "fov": 45
}

TEST_RENDER_SETTINGS = {
    "resolution": [1920, 1080],
    "samples": 64,
    "format": "png"
}

# =============================================================================
# POSEIDON ENGINE TESTS (Structural Simulation)
# =============================================================================

class TestPoseidonEngine:
    """Test suite for Poseidon structural simulation engine."""

    def test_health_endpoint(self):
        """Test health endpoint returns correct response."""
        response = poseidon_client.get("/poseidon/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["engine"] == "poseidon"
        assert "ts" in data

    def test_capabilities_endpoint(self):
        """Test capabilities endpoint returns engine information."""
        response = poseidon_client.get("/poseidon/capabilities")
        assert response.status_code == 200
        data = response.json()
        assert data["service"] == "engine_poseidon"
        assert "routes" in data
        assert len(data["routes"]) >= 5  # health, capabilities, jobs/submit, jobs/{id}, jobs/queue, artifacts
        assert "supported_analysis_types" in data

    def test_submit_job(self):
        """Test job submission with valid structural analysis request."""
        request_data = {
            "model_data": TEST_MODEL_DATA,
            "analysis_type": "static",
            "load_cases": [{"type": "dead_load", "magnitude": 1000}],
            "boundary_conditions": [{"node_id": "n1", "type": "fixed"}]
        }

        response = poseidon_client.post("/poseidon/jobs/submit", json=request_data)
        assert response.status_code == 200
        data = response.json()
        assert "job_id" in data
        assert data["status"] == "queued"
        assert "estimated_time_seconds" in data

        # Store job_id for other tests
        self.poseidon_job_id = data["job_id"]

    def test_get_job_status(self):
        """Test retrieving job status."""
        # First submit a job
        self.test_submit_job()

        response = poseidon_client.get(f"/poseidon/jobs/{self.poseidon_job_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["job_id"] == self.poseidon_job_id
        assert "status" in data
        assert "created_at" in data

    def test_list_jobs(self):
        """Test listing jobs."""
        response = poseidon_client.get("/poseidon/jobs/queue")
        assert response.status_code == 200
        data = response.json()
        assert "jobs" in data
        assert isinstance(data["jobs"], list)

    def test_invalid_job_id(self):
        """Test requesting status for non-existent job."""
        response = poseidon_client.get("/poseidon/jobs/invalid-job-id")
        assert response.status_code == 404

# =============================================================================
# HEPHAESTUS ENGINE TESTS (Construction Detailing)
# =============================================================================

class TestHephaestusEngine:
    """Test suite for Hephaestus construction detailing engine."""

    def test_health_endpoint(self):
        """Test health endpoint returns correct response."""
        response = hephaestus_client.get("/hephaestus/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["engine"] == "hephaestus"

    def test_capabilities_endpoint(self):
        """Test capabilities endpoint returns engine information."""
        response = hephaestus_client.get("/hephaestus/capabilities")
        assert response.status_code == 200
        data = response.json()
        assert data["service"] == "engine_hephaestus"
        assert "supported_detail_types" in data
        assert "supported_scales" in data

    def test_submit_job(self):
        """Test job submission with valid detailing request."""
        request_data = {
            "model_data": TEST_MODEL_DATA,
            "detail_types": ["plans", "sections"],
            "scale": "1:100",
            "format": "pdf",
            "include_dimensions": True
        }

        response = hephaestus_client.post("/hephaestus/jobs/submit", json=request_data)
        assert response.status_code == 200
        data = response.json()
        assert "job_id" in data
        assert data["status"] == "queued"

        self.hephaestus_job_id = data["job_id"]

    def test_get_job_status(self):
        """Test retrieving job status."""
        self.test_submit_job()

        response = hephaestus_client.get(f"/hephaestus/jobs/{self.hephaestus_job_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["job_id"] == self.hephaestus_job_id

# =============================================================================
# ATHENA ENGINE TESTS (AI Design)
# =============================================================================

class TestAthenaEngine:
    """Test suite for Athena AI design engine."""

    def test_health_endpoint(self):
        """Test health endpoint returns correct response."""
        response = athena_client.get("/athena/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["engine"] == "athena"

    def test_capabilities_endpoint(self):
        """Test capabilities endpoint returns engine information."""
        response = athena_client.get("/athena/capabilities")
        assert response.status_code == 200
        data = response.json()
        assert data["service"] == "engine_athena"
        assert "supported_model_types" in data
        assert "supported_objectives" in data

    def test_submit_job(self):
        """Test job submission with valid AI design request."""
        request_data = {
            "design_problem": "Optimize building structure for minimal cost and maximum safety",
            "constraints": {
                "max_cost": 1000000,
                "min_safety_factor": 1.5,
                "max_displacement": 0.01
            },
            "objectives": ["cost", "performance", "sustainability"],
            "model_type": "parametric",
            "iterations": 50
        }

        response = athena_client.post("/athena/jobs/submit", json=request_data)
        assert response.status_code == 200
        data = response.json()
        assert "job_id" in data
        assert data["status"] == "queued"

        self.athena_job_id = data["job_id"]

# =============================================================================
# APOLLO ENGINE TESTS (Rendering)
# =============================================================================

class TestApolloEngine:
    """Test suite for Apollo rendering engine."""

    def test_health_endpoint(self):
        """Test health endpoint returns correct response."""
        response = apollo_client.get("/apollo/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["engine"] == "apollo"

    def test_capabilities_endpoint(self):
        """Test capabilities endpoint returns engine information."""
        response = apollo_client.get("/apollo/capabilities")
        assert response.status_code == 200
        data = response.json()
        assert data["service"] == "engine_apollo"
        assert "supported_formats" in data
        assert "supported_resolutions" in data

    def test_submit_job(self):
        """Test job submission with valid rendering request."""
        request_data = {
            "scene_data": TEST_MODEL_DATA,
            "camera_settings": TEST_CAMERA_SETTINGS,
            "lighting_setup": [{"type": "directional", "intensity": 1.0}],
            "render_settings": TEST_RENDER_SETTINGS,
            "materials": [{"name": "concrete", "color": [0.8, 0.8, 0.8]}]
        }

        response = apollo_client.post("/apollo/jobs/submit", json=request_data)
        assert response.status_code == 200
        data = response.json()
        assert "job_id" in data
        assert data["status"] == "queued"

        self.apollo_job_id = data["job_id"]

# =============================================================================
# CROSS-ENGINE TESTS
# =============================================================================

class TestEngineConsistency:
    """Test consistency across all engines."""

    def test_all_engines_have_health(self):
        """Test that all engines have working health endpoints."""
        engines = [
            ("poseidon", poseidon_client),
            ("hephaestus", hephaestus_client),
            ("athena", athena_client),
            ("apollo", apollo_client)
        ]

        for engine_name, client in engines:
            response = client.get(f"/{engine_name}/health")
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "ok"
            assert data["engine"] == engine_name

    def test_all_engines_have_capabilities(self):
        """Test that all engines have capabilities endpoints."""
        engines = [
            ("poseidon", poseidon_client),
            ("hephaestus", hephaestus_client),
            ("athena", athena_client),
            ("apollo", apollo_client)
        ]

        for engine_name, client in engines:
            response = client.get(f"/{engine_name}/capabilities")
            assert response.status_code == 200
            data = response.json()
            assert data["service"] == f"engine_{engine_name}"
            assert "routes" in data
            assert len(data["routes"]) >= 5

    def test_all_engines_have_job_endpoints(self):
        """Test that all engines have job management endpoints."""
        engines = [
            ("poseidon", poseidon_client),
            ("hephaestus", hephaestus_client),
            ("athena", athena_client),
            ("apollo", apollo_client)
        ]

        for engine_name, client in engines:
            # Test jobs/queue endpoint
            response = client.get(f"/{engine_name}/jobs/queue")
            assert response.status_code == 200

            # Test invalid job ID
            response = client.get(f"/{engine_name}/jobs/invalid-id")
            assert response.status_code == 404

if __name__ == "__main__":
    pytest.main([__file__])