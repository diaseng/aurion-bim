#!/usr/bin/env python3
"""
Aurion BIM Full Product Pipeline Smoke Test

This script demonstrates the complete end-to-end workflow of the Aurion BIM SaaS product.
It creates a project, generates a layout, runs simulations, generates quantities, and exports IFC.

Usage:
    python tools/smoke_full_product_pipeline.py
"""

import requests
import time
import json
from pathlib import Path

# Configuration
ORCH_URL = "http://127.0.0.1:7005"
VESTA_URL = "http://127.0.0.1:7011"
SATURNO_URL = "http://127.0.0.1:7021"
VULCANO_URL = "http://127.0.0.1:7030"
MERCURIO_URL = "http://127.0.0.1:7040"

def api_post(url, payload):
    response = requests.post(url, json=payload, timeout=60)
    response.raise_for_status()
    return response.json()

def api_get(url):
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    return response.json()

def main():
    print("🚀 Starting Aurion BIM Full Product Pipeline Test")

    # Step 1: Health Check
    print("1. Checking system health...")
    health = api_get(f"{ORCH_URL}/health")
    print(f"   Orchestrator health: {health}")

    # Step 2: Create Project (simulated)
    print("2. Creating new project...")
    # Note: Project creation not fully implemented yet
    project_id = "test_project_001"
    print(f"   Project ID: {project_id}")

    # Step 3: Generate Layout with Vesta
    print("3. Generating architectural layout...")
    layout_payload = {
        "kind": "generate_layout",
        "payload": {
            "project_id": project_id,
            "levels": 2,
            "area_m2": 100,
            "rooms": ["living", "kitchen", "bedroom", "bathroom"]
        }
    }
    layout_job = api_post(f"{VESTA_URL}/jobs/submit", layout_payload)
    job_id = layout_job["job_id"]
    print(f"   Layout job submitted: {job_id}")

    # Wait for job completion
    while True:
        job_status = api_get(f"{VESTA_URL}/jobs/{job_id}")
        if job_status["status"] == "completed":
            break
        elif job_status["status"] == "failed":
            raise Exception(f"Layout job failed: {job_status}")
        time.sleep(2)

    print("   Layout generation completed")

    # Step 4: Run Energy Simulation
    print("4. Running energy simulation...")
    sim_payload = {
        "kind": "energy_simulation",
        "payload": {
            "project_id": project_id,
            "location": "São Paulo, Brazil",
            "orientation": "north"
        }
    }
    sim_job = api_post(f"{VULCANO_URL}/jobs/submit", sim_payload)
    sim_job_id = sim_job["job_id"]
    print(f"   Simulation job submitted: {sim_job_id}")

    # Wait for simulation
    while True:
        job_status = api_get(f"{VULCANO_URL}/jobs/{sim_job_id}")
        if job_status["status"] == "completed":
            break
        elif job_status["status"] == "failed":
            raise Exception(f"Simulation job failed: {job_status}")
        time.sleep(5)

    print("   Energy simulation completed")

    # Step 5: Generate Quantities and Budget
    print("5. Generating quantities and budget...")
    budget_payload = {
        "kind": "calculate_budget",
        "payload": {
            "project_id": project_id,
            "include_sinapi": True
        }
    }
    budget_job = api_post(f"{SATURNO_URL}/jobs/submit", budget_payload)
    budget_job_id = budget_job["job_id"]
    print(f"   Budget job submitted: {budget_job_id}")

    # Wait for budget
    while True:
        job_status = api_get(f"{SATURNO_URL}/jobs/{budget_job_id}")
        if job_status["status"] == "completed":
            break
        elif job_status["status"] == "failed":
            raise Exception(f"Budget job failed: {job_status}")
        time.sleep(3)

    print("   Budget calculation completed")

    # Step 6: Export IFC
    print("6. Exporting IFC model...")
    export_payload = {
        "kind": "export_ifc",
        "payload": {
            "project_id": project_id,
            "format": "IFC4",
            "include_simulation": True
        }
    }
    export_job = api_post(f"{MERCURIO_URL}/jobs/submit", export_payload)
    export_job_id = export_job["job_id"]
    print(f"   Export job submitted: {export_job_id}")

    # Wait for export
    while True:
        job_status = api_get(f"{MERCURIO_URL}/jobs/{export_job_id}")
        if job_status["status"] == "completed":
            break
        elif job_status["status"] == "failed":
            raise Exception(f"Export job failed: {job_status}")
        time.sleep(2)

    print("   IFC export completed")

    # Step 7: Retrieve Results
    print("7. Retrieving final results...")
    artifacts = api_get(f"{MERCURIO_URL}/artifacts/{export_job_id}_model.ifc")
    budget_report = api_get(f"{SATURNO_URL}/artifacts/{budget_job_id}_budget.json")
    sim_report = api_get(f"{VULCANO_URL}/artifacts/{sim_job_id}_simulation.json")

    print("   All artifacts retrieved")

    # Summary
    print("\n✅ Full Product Pipeline Completed Successfully!")
    print(f"📊 Project: {project_id}")
    print(f"🏗️  Layout: Generated with {len(layout_job.get('result', {}).get('elements', []))} elements")
    print(f"⚡ Simulation: {sim_report.get('energy_kwh', 'N/A')} kWh/year")
    print(f"💰 Budget: R$ {budget_report.get('total_cost', 'N/A')}")
    print(f"📄 IFC: Exported {len(artifacts)} bytes")

    return {
        "project_id": project_id,
        "layout_job": job_id,
        "simulation_job": sim_job_id,
        "budget_job": budget_job_id,
        "export_job": export_job_id,
        "status": "completed"
    }

if __name__ == "__main__":
    try:
        result = main()
        print(f"\n🎉 Pipeline result: {json.dumps(result, indent=2)}")
    except Exception as e:
        print(f"\n❌ Pipeline failed: {e}")
        raise