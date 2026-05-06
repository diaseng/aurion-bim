#!/usr/bin/env python3
"""
Quality Gate for Aurion BIM Federation System

This script performs comprehensive quality checks:
1. Code compilation and syntax validation
2. Import validation
3. Test execution
4. Code coverage analysis
5. Linting and style checks
"""

import sys
import subprocess
import importlib.util
from pathlib import Path
from typing import List, Tuple


def log(message: str, level: str = "INFO"):
    """Log message with level."""
    print(f"[{level}] {message}")


def run_command(cmd: List[str], cwd: Path = None) -> Tuple[int, str, str]:
    """Run a command and return exit code, stdout, stderr."""
    try:
        result = subprocess.run(
            cmd,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=300  # 5 minute timeout
        )
        return result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return -1, "", "Command timed out"
    except Exception as e:
        return -1, "", str(e)


def check_python_syntax():
    """Check Python syntax for all .py files."""
    log("Checking Python syntax...")

    project_root = Path(__file__).parent.parent
    python_files = list(project_root.rglob("*.py"))

    failed_files = []
    for py_file in python_files:
        # Skip __pycache__ and hidden directories
        if "__pycache__" in str(py_file) or py_file.name.startswith('.'):
            continue

        exit_code, stdout, stderr = run_command(["python", "-m", "py_compile", str(py_file)])
        if exit_code != 0:
            log(f"❌ Syntax error in {py_file}: {stderr.strip()}", "ERROR")
            failed_files.append(py_file)
        else:
            log(f"✓ {py_file.name}")

    if failed_files:
        log(f"❌ Syntax check failed for {len(failed_files)} files", "ERROR")
        return False

    log("✓ All Python files compile successfully")
    return True


def check_imports():
    """Check that all modules can be imported."""
    log("Checking module imports...")

    project_root = Path(__file__).parent.parent
    sys.path.insert(0, str(project_root))

    # Core modules to test
    modules_to_test = [
        "apps.core.contracts",
        "apps.core.project_model",
        "apps.core.revisions",
        "apps.core.federation",
        "apps.orchestrator.orchestrator_app",
        "apps.vesta.engine_vesta_app",
        "apps.saturno.engine_saturno_app",
        "apps.mercurio.engine_mercurio_app"
    ]

    failed_modules = []
    for module_name in modules_to_test:
        try:
            spec = importlib.util.find_spec(module_name)
            if spec is None:
                raise ImportError(f"Module {module_name} not found")

            # Try to import the module
            module = importlib.import_module(module_name)
            log(f"✓ {module_name}")
        except Exception as e:
            log(f"❌ Failed to import {module_name}: {e}", "ERROR")
            failed_modules.append(module_name)

    if failed_modules:
        log(f"❌ Import check failed for {len(failed_modules)} modules", "ERROR")
        return False

    log("✓ All modules import successfully")
    return True


def run_tests():
    """Run the test suite."""
    log("Running test suite...")

    project_root = Path(__file__).parent.parent

    # Run pytest on tests directory
    exit_code, stdout, stderr = run_command(
        ["python", "-m", "pytest", "tests/", "-v", "--tb=short"],
        cwd=project_root
    )

    if exit_code != 0:
        log("❌ Test suite failed", "ERROR")
        log("STDOUT:", "ERROR")
        log(stdout, "ERROR")
        log("STDERR:", "ERROR")
        log(stderr, "ERROR")
        return False

    # Parse test results
    lines = stdout.strip().split('\n')
    for line in lines:
        if line.startswith('=') and ('passed' in line or 'failed' in line):
            log(f"✓ Test results: {line}")

    log("✓ All tests passed")
    return True


def check_code_style():
    """Check code style with flake8 if available."""
    log("Checking code style...")

    project_root = Path(__file__).parent.parent

    # Try to run flake8
    exit_code, stdout, stderr = run_command(
        ["python", "-m", "flake8", "--max-line-length=100", "--extend-ignore=E203,W503", "apps/", "tests/"],
        cwd=project_root
    )

    if exit_code == 0:
        log("✓ Code style check passed")
        return True
    elif exit_code == 2:  # flake8 not installed
        log("⚠ flake8 not installed, skipping style check")
        return True
    else:
        log("❌ Code style issues found", "ERROR")
        log(stdout, "ERROR")
        return False


def check_test_coverage():
    """Check test coverage if pytest-cov is available."""
    log("Checking test coverage...")

    project_root = Path(__file__).parent.parent

    # Try to run pytest with coverage
    exit_code, stdout, stderr = run_command(
        ["python", "-m", "pytest", "--cov=apps", "--cov-report=term-missing", "tests/"],
        cwd=project_root
    )

    if exit_code == 0:
        # Parse coverage results
        lines = stdout.strip().split('\n')
        for line in lines:
            if 'TOTAL' in line and '%' in line:
                log(f"✓ Coverage: {line}")
                # Check for minimum coverage (80%)
                try:
                    coverage_pct = float(line.split()[-1].rstrip('%'))
                    if coverage_pct < 80.0:
                        log(f"❌ Coverage below 80%: {coverage_pct}%", "ERROR")
                        return False
                except (ValueError, IndexError):
                    pass
        log("✓ Test coverage check passed")
        return True
    elif exit_code == 2:  # coverage not installed
        log("⚠ pytest-cov not installed, skipping coverage check")
        return True
    else:
        log("❌ Coverage check failed", "ERROR")
        log(stdout, "ERROR")
        return False


def run_smoke_test():
    """Run the smoke test script."""
    log("Running smoke test...")

    project_root = Path(__file__).parent.parent
    smoke_script = project_root / "tools" / "smoke_federation_pipeline.py"

    if not smoke_script.exists():
        log("⚠ Smoke test script not found, skipping")
        return True

    exit_code, stdout, stderr = run_command(
        ["python", str(smoke_script)],
        cwd=project_root
    )

    if exit_code != 0:
        log("❌ Smoke test failed", "ERROR")
        log(stdout, "ERROR")
        log(stderr, "ERROR")
        return False

    log("✓ Smoke test passed")
    return True


def main():
    """Run all quality checks."""
    log("Starting Aurion BIM Federation Quality Gate")
    log("=" * 60)

    checks = [
        ("Python Syntax", check_python_syntax),
        ("Module Imports", check_imports),
        ("Test Suite", run_tests),
        ("Code Style", check_code_style),
        ("Test Coverage", check_test_coverage),
        ("Smoke Test", run_smoke_test)
    ]

    passed = 0
    total = len(checks)

    for check_name, check_func in checks:
        log(f"\n--- {check_name} ---")
        try:
            if check_func():
                passed += 1
            else:
                log(f"❌ {check_name} failed", "ERROR")
        except Exception as e:
            log(f"❌ {check_name} failed with exception: {e}", "ERROR")

    log("\n" + "=" * 60)
    log(f"Quality Gate Results: {passed}/{total} checks passed")

    if passed == total:
        log("🎉 ALL QUALITY CHECKS PASSED!")
        log("Federation system is ready for deployment.")
        return 0
    else:
        log("❌ QUALITY GATE FAILED!")
        log("Please fix the failed checks before proceeding.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
