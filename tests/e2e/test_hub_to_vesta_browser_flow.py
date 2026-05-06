from __future__ import annotations

import subprocess
import urllib.request
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "tests" / "e2e" / "test_hub_to_vesta_browser_flow.mjs"
ARTIFACTS_DIR = ROOT / "tests" / "e2e" / "artifacts" / "sprint78"
REPORT_PATH = ARTIFACTS_DIR / "browser_flow_report.json"


def test_hub_to_vesta_browser_flow():
    try:
        with urllib.request.urlopen("http://127.0.0.1:3000/?panel=hub", timeout=2) as response:
            if getattr(response, "status", 200) >= 400:
                pytest.skip("Hub browser flow requires running frontend at 127.0.0.1:3000")
    except Exception:
        pytest.skip("Hub browser flow requires running frontend at 127.0.0.1:3000")

    command = [
        "node",
        str(SCRIPT),
        "--base-url",
        "http://127.0.0.1:3000/?panel=hub",
        "--report",
        str(REPORT_PATH),
        "--artifacts-dir",
        str(ARTIFACTS_DIR),
    ]
    result = subprocess.run(
        command,
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=180,
        check=False,
    )
    assert result.returncode == 0, f"{result.stdout}\n{result.stderr}"
