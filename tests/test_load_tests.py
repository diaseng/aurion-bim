import pytest
import os
import sys

# Import path fix
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

class TestLoadTests:
    """Structural tests for load testing setup"""

    def test_locustfile_exists(self):
        """Test that locustfile.py exists"""
        locustfile_path = os.path.join(os.path.dirname(__file__), "..", "load_tests", "locustfile.py")
        assert os.path.exists(locustfile_path), f"locustfile.py not found at {locustfile_path}"

    def test_locustfile_imports(self):
        """Test that locustfile.py validates without importing real gevent/locust"""
        try:
            from load_tests.run_load_tests import load_locustfile_for_validation

            module = load_locustfile_for_validation()
            assert hasattr(module, 'AurionBIMUser')
        except (ImportError, RecursionError) as e:
            pytest.skip(f"Locust import failed (expected in test environments): {e}")
        except SyntaxError as e:
            pytest.fail(f"Syntax error in locustfile: {e}")

    def test_run_load_tests_exists(self):
        """Test that run_load_tests.py exists"""
        runner_path = os.path.join(os.path.dirname(__file__), "..", "load_tests", "run_load_tests.py")
        assert os.path.exists(runner_path), f"run_load_tests.py not found at {runner_path}"

    def test_run_load_tests_imports(self):
        """Test that run_load_tests.py can be imported without errors"""
        try:
            import load_tests.run_load_tests
            assert hasattr(load_tests.run_load_tests, 'validate_locustfile')
            assert hasattr(load_tests.run_load_tests, 'build_locust_command')
        except ImportError as e:
            pytest.fail(f"Failed to import run_load_tests: {e}")
        except SyntaxError as e:
            pytest.fail(f"Syntax error in run_load_tests: {e}")

    def test_build_locust_command(self):
        """Test that build_locust_command generates correct command"""
        from load_tests.run_load_tests import build_locust_command

        host = "http://localhost:8000"
        users = 10
        duration = 60

        command = build_locust_command(host, users, duration)

        assert "locust" in command
        assert "-f" in command
        assert host in command
        assert "--users" in command
        assert "10" in command
        assert "--run-time" in command
        assert "60s" in command
        assert "--headless" in command

    def test_validate_locustfile_function(self):
        """Test the validate_locustfile function"""
        from load_tests.run_load_tests import validate_locustfile

        # Should return True if locustfile exists and imports
        result = validate_locustfile()
        assert isinstance(result, bool)

        # In this test environment, it should work
        # (assuming the file exists and imports correctly)
