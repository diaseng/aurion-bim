#!/usr/bin/env python3
"""
Aurion BIM Load Testing Script
==============================

Load testing runner for Aurion BIM platform.
This script validates the load testing setup and provides instructions for execution.

Usage:
    python run_load_tests.py [--host HOST] [--users USERS] [--duration DURATION]

Environment Variables:
    LOAD_TEST_HOST: Base URL for the server (default: http://localhost:8000)
    LOAD_TEST_USERS: Number of concurrent users (default: 10)
    LOAD_TEST_DURATION: Test duration in seconds (default: 60)

Note: This script does NOT execute load tests automatically.
Real load testing requires external server and locust installation.
"""

import argparse
import importlib.util
import os
from pathlib import Path
import sys
import types
import uuid


# Import path fix
ROOT = Path(__file__).parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _build_validation_locust_stub() -> types.ModuleType:
    """Provide the minimum surface needed to validate locustfile syntax safely."""
    stub = types.ModuleType("locust")

    class HttpUser:  # pragma: no cover - trivial validation shim
        wait_time = None

    def task(weight=1):
        if callable(weight):
            return weight

        def decorator(func):
            return func

        return decorator

    def between(min_wait, max_wait):
        return (min_wait, max_wait)

    stub.HttpUser = HttpUser
    stub.task = task
    stub.between = between
    return stub


def load_locustfile_for_validation():
    """Load the locustfile without importing real locust/gevent in test mode."""
    locustfile_path = Path(__file__).parent / "locustfile.py"
    if not locustfile_path.exists():
        raise FileNotFoundError(f"locustfile.py not found at {locustfile_path}")

    module_name = f"aurion_locust_validation_{uuid.uuid4().hex}"
    spec = importlib.util.spec_from_file_location(module_name, str(locustfile_path))
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load locustfile spec from {locustfile_path}")

    module = importlib.util.module_from_spec(spec)
    previous_locust = sys.modules.get("locust")
    sys.modules["locust"] = _build_validation_locust_stub()

    try:
        spec.loader.exec_module(module)
        return module
    finally:
        if previous_locust is not None:
            sys.modules["locust"] = previous_locust
        else:
            sys.modules.pop("locust", None)


def validate_locustfile():
    """Validate that locustfile.py exists and exposes the expected contract."""
    try:
        module = load_locustfile_for_validation()
        if not hasattr(module, "AurionBIMUser"):
            print("ERROR: locustfile.py does not expose AurionBIMUser")
            return False
        print("[OK] locustfile.py found and validated successfully")
        return True
    except FileNotFoundError as e:
        print(f"ERROR: {e}")
        return False
    except ImportError as e:
        print(f"ERROR: Failed to load locustfile.py: {e}")
        return False
    except SyntaxError as e:
        print(f"ERROR: Syntax error in locustfile.py: {e}")
        return False


def build_locust_command(host, users, duration):
    """Build the locust command for execution."""
    locustfile_path = Path(__file__).parent / "locustfile.py"

    command = [
        "locust",
        "-f",
        str(locustfile_path),
        "--host",
        host,
        "--users",
        str(users),
        "--spawn-rate",
        str(min(users, 10)),
        "--run-time",
        f"{duration}s",
        "--headless",
        "--csv",
        "load_test_results",
    ]

    return command


def print_usage_instructions(host, users, duration):
    """Print instructions for running load tests."""
    command = build_locust_command(host, users, duration)

    print("\n" + "=" * 60)
    print("LOAD TESTING INSTRUCTIONS")
    print("=" * 60)
    print()
    print("This script validates the load testing setup.")
    print("To run actual load tests, you need:")
    print("1. A running Aurion BIM server")
    print("2. Locust installed: pip install locust")
    print("3. Execute the following command:")
    print()
    print("Command to run load tests:")
    print(" ".join(f'"{arg}"' if " " in arg else arg for arg in command))
    print()
    print("Alternative: Use the web UI")
    print(f"locust -f load_tests/locustfile.py --host {host}")
    print("Then open http://localhost:8089 in your browser")
    print()
    print("Results will be saved to load_test_results_*.csv")
    print()


def main():
    """Main function."""
    parser = argparse.ArgumentParser(description="Aurion BIM Load Testing Runner")
    parser.add_argument(
        "--host",
        default=os.getenv("LOAD_TEST_HOST", "http://localhost:8000"),
        help="Base URL for the server",
    )
    parser.add_argument(
        "--users",
        type=int,
        default=int(os.getenv("LOAD_TEST_USERS", "10")),
        help="Number of concurrent users",
    )
    parser.add_argument(
        "--duration",
        type=int,
        default=int(os.getenv("LOAD_TEST_DURATION", "60")),
        help="Test duration in seconds",
    )

    args = parser.parse_args()

    print("Aurion BIM Load Testing Setup Validation")
    print("=" * 50)

    if not validate_locustfile():
        sys.exit(1)

    print("[OK] Configuration:")
    print(f"  Host: {args.host}")
    print(f"  Users: {args.users}")
    print(f"  Duration: {args.duration}s")

    print_usage_instructions(args.host, args.users, args.duration)

    print("[OK] Load testing setup is ready!")
    print("Execute the command above to run actual load tests.")


if __name__ == "__main__":
    main()
