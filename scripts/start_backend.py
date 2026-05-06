from __future__ import annotations

import argparse
import importlib.util
import os
import subprocess
import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
DEFAULT_APP = "apps.backend_orchestrator.app:app"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Start the Aurion BIM backend orchestrator.")
    parser.add_argument("--host", default=os.getenv("AURION_BACKEND_HOST", "0.0.0.0"))
    parser.add_argument("--port", default=os.getenv("AURION_BACKEND_PORT", "8000"))
    parser.add_argument("--app", default=os.getenv("AURION_BACKEND_APP", DEFAULT_APP))
    return parser


def ensure_uvicorn_available() -> bool:
    if importlib.util.find_spec("uvicorn") is not None:
        return True

    print(
        "Uvicorn is not installed in the active Python environment. "
        "Run `pip install -r requirements.txt` before starting the backend.",
        file=sys.stderr,
    )
    return False


def main() -> int:
    if not ensure_uvicorn_available():
        return 1

    args = build_parser().parse_args()
    env = os.environ.copy()
    existing_pythonpath = env.get("PYTHONPATH", "").strip()
    env["PYTHONPATH"] = (
        str(ROOT_DIR)
        if not existing_pythonpath
        else os.pathsep.join([str(ROOT_DIR), existing_pythonpath])
    )

    command = [
        sys.executable,
        "-m",
        "uvicorn",
        args.app,
        "--host",
        str(args.host),
        "--port",
        str(args.port),
    ]
    return subprocess.run(command, cwd=str(ROOT_DIR), env=env, check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
