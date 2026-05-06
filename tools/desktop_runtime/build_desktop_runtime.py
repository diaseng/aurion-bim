from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path


def run_pyinstaller(script: Path, name: str, dist_path: Path, work_path: Path, spec_path: Path) -> None:
    dist_path.mkdir(parents=True, exist_ok=True)
    work_path.mkdir(parents=True, exist_ok=True)
    spec_path.mkdir(parents=True, exist_ok=True)
    command = [
        "pyinstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--name",
        name,
        "--distpath",
        str(dist_path),
        "--workpath",
        str(work_path),
        "--specpath",
        str(spec_path),
        str(script),
    ]
    subprocess.run(command, check=True)


def main() -> int:
    root = Path(__file__).resolve().parents[2]
    installer_dir = root / "installer"
    build_root = root / "out" / "pyinstaller"
    if shutil.which("pyinstaller") is None:
        raise RuntimeError("pyinstaller nao encontrado no PATH.")

    run_pyinstaller(
        root / "tools" / "desktop_runtime" / "launcher.py",
        "aurion_desktop",
        installer_dir / "bin",
        build_root / "aurion_desktop",
        build_root / "specs",
    )
    run_pyinstaller(
        root / "tools" / "desktop_runtime" / "setup_app.py",
        "aurion_setup",
        installer_dir,
        build_root / "aurion_setup",
        build_root / "specs",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
