from locust import HttpUser, task, between
import json
import uuid
import random
import os
import sys
from pathlib import Path

# Import path fix
ROOT = Path(__file__).parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

class AurionBIMUser(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        """Initialize user session"""
        self.project_ids = []
        self.session_headers = {"Content-Type": "application/json"}

    @task(2)
    def create_project(self):
        """Create a new BIM project"""
        project_data = {
            "id": f"load_test_project_{uuid.uuid4().hex[:8]}",
            "name": f"Load Test Project {random.randint(1, 1000)}",
            "description": "Project created during load testing",
            "location": f"Test City {random.randint(1, 50)}",
            "area_m2": random.randint(100, 10000),
            "created_at": "2026-03-09T12:00:00Z",
            "updated_at": "2026-03-09T12:00:00Z"
        }

        with self.client.post("/projects",
                            json=project_data,
                            headers=self.session_headers,
                            catch_response=True) as response:
            if response.status_code == 200:
                self.project_ids.append(project_data["id"])
                response.success()
            else:
                response.failure(f"Failed to create project: {response.status_code}")

    @task(3)
    def get_projects(self):
        """List all projects"""
        with self.client.get("/projects", catch_response=True) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Failed to get projects: {response.status_code}")

    @task(1)
    def create_vesta_wall(self):
        """Create architectural walls using Vesta"""
        if not self.project_ids:
            return

        wall_data = {
            "walls": [{
                "id": f"wall_{uuid.uuid4().hex[:8]}",
                "length": random.uniform(3.0, 10.0),
                "height": random.uniform(2.5, 4.0),
                "thickness": random.uniform(0.15, 0.30),
                "position": [random.uniform(0, 20), random.uniform(0, 20), 0],
                "rotation": [0, 0, random.uniform(0, 360)]
            }]
        }

        with self.client.post("/vesta/walls",
                            json=wall_data,
                            headers=self.session_headers,
                            catch_response=True) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Failed to create wall: {response.status_code}")

    @task(1)
    def submit_simulation_job(self):
        """Submit a simulation job to Vulcano"""
        job_data = {
            "parameters": {
                "simulation_type": "thermal",
                "duration_hours": random.randint(24, 168),
                "time_step_minutes": random.randint(15, 60),
                "weather_location": "Sao Paulo, Brazil"
            }
        }

        with self.client.post("/vulcano/jobs/submit",
                            json=job_data,
                            headers=self.session_headers,
                            catch_response=True) as response:
            if response.status_code in [200, 201]:
                response.success()
            else:
                response.failure(f"Failed to submit simulation: {response.status_code}")

    @task(1)
    def run_cost_estimation(self):
        """Run cost estimation using Saturno"""
        search_data = {
            "query": "concrete wall",
            "limit": random.randint(5, 20)
        }

        with self.client.post("/saturno/search",
                            json=search_data,
                            headers=self.session_headers,
                            catch_response=True) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Failed cost search: {response.status_code}")

    @task(1)
    def ai_rag_query(self):
        """Query the AI assistant"""
        queries = [
            "What are the best practices for BIM modeling?",
            "How to optimize energy efficiency in buildings?",
            "What materials should I use for sustainable construction?",
            "How to calculate structural loads?",
            "What are the latest IFC standards?"
        ]

        query_data = {
            "query": random.choice(queries),
            "context": "BIM project planning"
        }

        with self.client.post("/minerva/rag/query",
                            json=query_data,
                            headers=self.session_headers,
                            catch_response=True) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Failed AI query: {response.status_code}")

    @task(1)
    def export_ifc(self):
        """Export project to IFC format"""
        if not self.project_ids:
            return

        export_data = {
            "project_id": random.choice(self.project_ids),
            "format": "IFC4",
            "include_geometry": True,
            "include_properties": True
        }

        with self.client.post("/mercurio/exportIFC",
                            json=export_data,
                            headers=self.session_headers,
                            catch_response=True) as response:
            if response.status_code in [200, 201]:
                response.success()
            else:
                response.failure(f"Failed IFC export: {response.status_code}")

    @task(1)
    def landscaping_operations(self):
        """Test landscaping operations with Flora"""
        plant_data = {
            "id": f"plant_{uuid.uuid4().hex[:8]}",
            "species": random.choice(["Oak", "Pine", "Maple", "Birch", "Palm"]),
            "position": [random.uniform(0, 50), random.uniform(0, 50), 0],
            "height": random.uniform(1.0, 10.0),
            "health_status": random.choice(["healthy", "good", "fair"])
        }

        with self.client.post("/flora/plants",
                            json=plant_data,
                            headers=self.session_headers,
                            catch_response=True) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Failed to create plant: {response.status_code}")

    @task(1)
    def solar_system_design(self):
        """Test solar system design with Apolo"""
        system_data = {
            "id": f"solar_system_{uuid.uuid4().hex[:8]}",
            "name": f"Solar System {random.randint(1, 100)}",
            "panels": [],
            "inverters": [],
            "total_capacity_kw": random.uniform(5.0, 50.0),
            "roof_area_m2": random.uniform(50.0, 500.0),
            "estimated_generation_kwh_year": random.uniform(7000, 50000),
            "created_at": "2026-03-09T12:00:00Z"
        }

        with self.client.post("/apolo/solar-systems",
                            json=system_data,
                            headers=self.session_headers,
                            catch_response=True) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Failed to create solar system: {response.status_code}")

    @task(1)
    def check_health_endpoints(self):
        """Check health of all engines"""
        endpoints = [
            "/health",
            "/vesta/health",
            "/saturno/health",
            "/minerva/health",
            "/mercurio/health",
            "/vulcano/health",
            "/flora/health",
            "/apolo/health"
        ]

        for endpoint in endpoints:
            with self.client.get(endpoint, catch_response=True) as response:
                if response.status_code == 200:
                    response.success()
                else:
                    response.failure(f"Health check failed for {endpoint}: {response.status_code}")

    def on_stop(self):
        """Clean up user session"""
        # Clean up created projects (optional, for real load testing you might keep them)
        pass