#!/usr/bin/env python3
"""Simple validation script for Aurion BIM engines."""

import sys
import os
from pathlib import Path

# Add libs to path
libs_path = Path(__file__).parent / "libs"
sys.path.insert(0, str(libs_path))

def test_engine_import(engine_name):
    """Test if an engine can be imported."""
    try:
        module_name = f"apps.{engine_name}.engine_{engine_name}_app"
        module = __import__(module_name, fromlist=['app'])
        app = getattr(module, 'app')
        print(f"✓ {engine_name}: Successfully imported")
        return True
    except Exception as e:
        print(f"✗ {engine_name}: Failed to import - {e}")
        return False

def test_engine_health(engine_name):
    """Test engine health endpoint."""
    try:
        from fastapi.testclient import TestClient
        module_name = f"apps.{engine_name}.engine_{engine_name}_app"
        module = __import__(module_name, fromlist=['app'])
        app = getattr(module, 'app')
        client = TestClient(app)

        response = client.get(f"/{engine_name}/health")
        if response.status_code == 200:
            data = response.json()
            if data.get("status") == "ok" and data.get("engine") == engine_name:
                print(f"✓ {engine_name}: Health endpoint working")
                return True
        print(f"✗ {engine_name}: Health endpoint failed")
        return False
    except Exception as e:
        print(f"✗ {engine_name}: Health test failed - {e}")
        return False

if __name__ == "__main__":
    engines = ["poseidon", "hephaestus", "athena", "apollo"]

    print("=== ENGINE IMPORT TESTS ===")
    import_success = 0
    for engine in engines:
        if test_engine_import(engine):
            import_success += 1

    print(f"\nImport success: {import_success}/{len(engines)}")

    print("\n=== ENGINE HEALTH TESTS ===")
    health_success = 0
    for engine in engines:
        if test_engine_health(engine):
            health_success += 1

    print(f"\nHealth success: {health_success}/{len(engines)}")

    if import_success == len(engines) and health_success == len(engines):
        print("\n🎉 ALL ENGINES VALIDATED SUCCESSFULLY!")
        sys.exit(0)
    else:
        print("\n❌ SOME ENGINES FAILED VALIDATION!")
        sys.exit(1)