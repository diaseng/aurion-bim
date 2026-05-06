#!/usr/bin/env python3
"""
Pipeline Smoke Test: Vesta -> Saturno Integration

Creates a micro-model in Vesta, calls /vesta/scene/quantities,
and saves artifacts for manual verification.

Usage: python tools/pipeline_smoke.py
Returns: exit code 0 on success, 1 on failure
"""

import os
import sys
import json
import requests
from pathlib import Path
from typing import Dict, Any

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# Configuration
VESTA_URL = "http://127.0.0.1:7010"
AURION_DATA_DIR = Path(os.getenv("AURION_DATA_DIR", str(PROJECT_ROOT / "aurion_data")))
PIPELINE_DIR = AURION_DATA_DIR / "pipeline"
QUANTITIES_FILE = PIPELINE_DIR / "last_quantities.json"

def create_micro_model() -> bool:
    """Create a simple micro-model: 1 level, 4 walls, 1 door, 1 slab."""
    try:
        # Create level
        level_resp = requests.post(f"{VESTA_URL}/vesta/levels", json={
            "id": "L1",
            "name": "Ground Floor",
            "elevation_m": 0.0
        })
        if level_resp.status_code != 200:
            print(f"Failed to create level: {level_resp.text}")
            return False

        # Create 4 walls forming a rectangle
        walls = [
            {"id": "W1", "level_id": "L1", "x1": 0.0, "y1": 0.0, "x2": 5.0, "y2": 0.0, "height_m": 2.8, "thickness_m": 0.15},
            {"id": "W2", "level_id": "L1", "x1": 5.0, "y1": 0.0, "x2": 5.0, "y2": 4.0, "height_m": 2.8, "thickness_m": 0.15},
            {"id": "W3", "level_id": "L1", "x1": 5.0, "y1": 4.0, "x2": 0.0, "y2": 4.0, "height_m": 2.8, "thickness_m": 0.15},
            {"id": "W4", "level_id": "L1", "x1": 0.0, "y1": 4.0, "x2": 0.0, "y2": 0.0, "height_m": 2.8, "thickness_m": 0.15},
        ]

        for wall in walls:
            wall_resp = requests.post(f"{VESTA_URL}/vesta/walls", json=wall)
            if wall_resp.status_code != 200:
                print(f"Failed to create wall {wall['id']}: {wall_resp.text}")
                return False

        # Create door in W1
        door_resp = requests.post(f"{VESTA_URL}/vesta/doors", json={
            "id": "D1",
            "wall_id": "W1",
            "level_id": "L1",
            "width_m": 0.9,
            "height_m": 2.1,
            "offset_m": 1.0
        })
        if door_resp.status_code != 200:
            print(f"Failed to create door: {door_resp.text}")
            return False

        # Create slab
        slab_resp = requests.post(f"{VESTA_URL}/vesta/slabs", json={
            "id": "S1",
            "level_id": "L1",
            "polygon": [[0.0, 0.0], [5.0, 0.0], [5.0, 4.0], [0.0, 4.0]],
            "thickness_m": 0.12
        })
        if slab_resp.status_code != 200:
            print(f"Failed to create slab: {slab_resp.text}")
            return False

        return True

    except Exception as e:
        print(f"Error creating micro-model: {e}")
        return False

def get_quantities() -> Dict[str, Any]:
    """Call /vesta/scene/quantities and return the data."""
    try:
        resp = requests.get(f"{VESTA_URL}/vesta/scene/quantities")
        if resp.status_code != 200:
            print(f"Failed to get quantities: {resp.text}")
            return {}
        return resp.json()
    except Exception as e:
        print(f"Error getting quantities: {e}")
        return {}

def save_artifacts(data: Dict[str, Any]) -> bool:
    """Save quantities data to artifacts directory."""
    try:
        PIPELINE_DIR.mkdir(parents=True, exist_ok=True)
        with open(QUANTITIES_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"Saved quantities to: {QUANTITIES_FILE}")
        return True
    except Exception as e:
        print(f"Error saving artifacts: {e}")
        return False

def main() -> int:
    """Main pipeline smoke test."""
    print("Starting pipeline smoke test...")

    # Check if Vesta is running
    try:
        health_resp = requests.get(f"{VESTA_URL}/health", timeout=5)
        if health_resp.status_code != 200:
            print("Vesta server not responding. Please start Vesta first.")
            return 1
    except Exception as e:
        print(f"Cannot connect to Vesta: {e}")
        print("Please start Vesta server first.")
        return 1

    # Create micro-model
    print("Creating micro-model...")
    if not create_micro_model():
        return 1

    # Get quantities
    print("Getting quantities...")
    data = get_quantities()
    if not data:
        return 1

    # Validate basic structure
    required_keys = ["version", "project", "levels", "quantities", "elements"]
    if not all(k in data for k in required_keys):
        print(f"Invalid quantities response. Missing keys: {[k for k in required_keys if k not in data]}")
        return 1

    # Save artifacts
    print("Saving artifacts...")
    if not save_artifacts(data):
        return 1

    # Print summary
    qty = data.get("quantities", {})
    elements = data.get("elements", [])
    print("Pipeline smoke test completed successfully!")
    print(f"  - Walls: {len([e for e in elements if e['type'] == 'wall'])}")
    print(f"  - Slabs: {len([e for e in elements if e['type'] == 'slab'])}")
    print(f"  - Doors: {len([e for e in elements if e['type'] == 'door'])}")
    print(f"  - Wall area: {qty.get('wall_area_m2', 0):.2f} m²")
    print(f"  - Slab area: {qty.get('slab_area_m2', 0):.2f} m²")
    print(f"  - Artifacts saved to: {QUANTITIES_FILE}")

    return 0

if __name__ == "__main__":
    sys.exit(main())