"""
Pytest configuration and fixtures for Aurion BIM
"""

import pytest
import os
import tempfile
from pathlib import Path
from typing import Dict, Any
from fastapi.testclient import TestClient
from tests.pytest_segments import infer_segment_markers


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    for item in items:
        for marker_name in infer_segment_markers(Path(str(item.fspath))):
            item.add_marker(getattr(pytest.mark, marker_name))

# Test configuration
@pytest.fixture(scope="session")
def test_config():
    """Global test configuration"""
    return {
        "aurion_data_dir": Path(tempfile.mkdtemp(prefix="aurion_test_")),
        "test_timeout": 30,
        "mock_external_services": True
    }

@pytest.fixture(scope="session")
def aurion_data_dir(test_config):
    """Temporary directory for Aurion data"""
    return test_config["aurion_data_dir"]

@pytest.fixture
def saturno_client(aurion_data_dir, monkeypatch):
    """TestClient for Saturno app"""
    monkeypatch.setenv("AURION_DATA_DIR", str(aurion_data_dir))
    try:
        from apps.saturno.engine_saturno_app import app
        return TestClient(app)
    except ImportError:
        pytest.skip("Saturno app not available")

@pytest.fixture
def vesta_client(aurion_data_dir, monkeypatch):
    """TestClient for Vesta app"""
    monkeypatch.setenv("AURION_DATA_DIR", str(aurion_data_dir))
    try:
        from apps.vesta.engine_vesta_app import app
        return TestClient(app)
    except ImportError:
        pytest.skip("Vesta app not available")

@pytest.fixture
def project_data():
    """Sample project data for testing"""
    return {
        "id": "test_project_001",
        "name": "Test Project",
        "location": "São Paulo, Brazil",
        "area_m2": 100.0,
        "floors": 2
    }

@pytest.fixture
def geometry_data():
    """Sample geometry data for testing"""
    return {
        "walls": [
            {
                "id": "wall_001",
                "start": [0, 0, 0],
                "end": [5, 0, 0],
                "height": 3.0,
                "thickness": 0.15
            }
        ],
        "doors": [
            {
                "id": "door_001",
                "wall_id": "wall_001",
                "position": [2.5, 0, 0],
                "width": 0.8,
                "height": 2.1
            }
        ],
        "windows": [
            {
                "id": "window_001",
                "wall_id": "wall_001",
                "position": [1.0, 0, 1.0],
                "width": 1.2,
                "height": 1.5
            }
        ]
    }

@pytest.fixture
def simulation_data():
    """Sample simulation data for testing"""
    return {
        "energy": {
            "location": "São Paulo, Brazil",
            "orientation": "north",
            "expected_kwh": 1500.0
        },
        "daylight": {
            "sensor_points": [[2.5, 2.5, 1.5]],
            "expected_lux": 300.0
        }
    }

@pytest.fixture
def job_data():
    """Sample job data for testing"""
    return {
        "kind": "test_job",
        "payload": {
            "input": "test_data",
            "parameters": {"param1": "value1"}
        },
        "expected_status": "completed"
    }

@pytest.fixture
def mock_registry():
    """Mock engine registry for testing"""
    return {
        "vesta": {"url": "http://localhost:7011", "status": "healthy"},
        "saturno": {"url": "http://localhost:7021", "status": "healthy"},
        "minerva": {"url": "http://localhost:7031", "status": "healthy"},
        "vulcano": {"url": "http://localhost:7040", "status": "healthy"}
    }

@pytest.fixture(autouse=True)
def setup_test_environment(monkeypatch, test_config):
    """Setup test environment variables"""
    monkeypatch.setenv("AURION_DATA_DIR", str(test_config["aurion_data_dir"]))
    monkeypatch.setenv("AURION_TEST_MODE", "true")

@pytest.fixture
def temp_dir():
    """Temporary directory for test files"""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)

@pytest.fixture
def sample_ifc_file(temp_dir):
    """Create a sample IFC file for testing"""
    ifc_content = """ISO-10303-21;
HEADER;
FILE_DESCRIPTION(('Aurion BIM Test Model'),'2;1');
FILE_NAME('test.ifc','2024-01-01T00:00:00',(''),(''),(''),'','','');
FILE_SCHEMA(('IFC4'));
ENDSEC;
DATA;
#1=IFCPROJECT('TestProject',$,'Test Project',$,$,$,$,$,$);
ENDSEC;
END-ISO-10303-21;
"""
    ifc_file = temp_dir / "test.ifc"
    ifc_file.write_text(ifc_content)
    return ifc_file

@pytest.fixture
def sample_sinapi_data():
    """Sample SINAPI data for testing"""
    return {
        "items": [
            {
                "code": "01.01.001",
                "description": "Concrete wall",
                "unit": "m²",
                "cost_per_unit": 150.0
            },
            {
                "code": "02.01.001",
                "description": "Steel door",
                "unit": "unit",
                "cost_per_unit": 500.0
            }
        ]
    }
