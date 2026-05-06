from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from apps.licensing.dev_license import write_default_dev_license


COPY_ITEMS = [
    "apps",
    "aurion_core",
    "catalog",
    "config",
    "docs",
    "frontend",
    "libs",
    "scripts",
    "shared",
    "tools/desktop_runtime",
    "requirements.txt",
    "VERSION",
    "run_aurion.cmd",
    "run_aurion_full.cmd",
    "run_aurion_desktop.cmd",
    "update_aurion.cmd",
]


def _ignore_copy_names(_directory: str, names: list[str]) -> set[str]:
    ignored = {"__pycache__", ".pytest_cache", ".venv", ".git", ".vite", "node_modules"}
    return {name for name in names if name in ignored}


def resolve_source_root() -> Path:
    executable_path = Path(sys.executable).resolve()
    candidates = [
        executable_path.parent.parent,
        Path.cwd(),
    ]
    for candidate in candidates:
        if (candidate / "scripts" / "run_local_saas.ps1").exists():
            return candidate
    raise RuntimeError("Nao foi possivel localizar a raiz da fonte para instalacao.")


def resolve_install_dir() -> Path:
    configured = os.getenv("AURION_INSTALL_DIR", "").strip()
    if configured:
        return Path(configured).expanduser()
    return Path(os.getenv("LOCALAPPDATA", str(Path.home()))) / "AurionBIM"


def copy_item(source_root: Path, install_dir: Path, relative_path: str) -> None:
    source = source_root / relative_path
    target = install_dir / relative_path
    if not source.exists():
        return
    if source.is_dir():
        shutil.copytree(source, target, dirs_exist_ok=True, ignore=_ignore_copy_names)
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)


def create_shortcut(install_dir: Path) -> None:
    target = install_dir / "aurion_desktop.exe"
    if not target.exists():
        return
    desktop_dir = Path.home() / "Desktop"
    desktop_dir.mkdir(parents=True, exist_ok=True)
    shortcut_path = desktop_dir / "Aurion BIM.lnk"
    script = f"""
$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut('{shortcut_path}')
$shortcut.TargetPath = '{target}'
$shortcut.WorkingDirectory = '{install_dir}'
$shortcut.Save()
"""
    subprocess.run(["powershell.exe", "-ExecutionPolicy", "Bypass", "-Command", script], check=False)


def create_uninstall_script(install_dir: Path) -> None:
    target = install_dir / "uninstall_aurion.cmd"
    target.write_text(
        "@echo off\r\npowershell.exe -ExecutionPolicy Bypass -Command \"Remove-Item -LiteralPath '%~dp0' -Recurse -Force\"\r\n",
        encoding="utf-8",
    )


def ensure_venv(install_dir: Path, source_root: Path) -> None:
    venv_python = install_dir / ".venv" / "Scripts" / "python.exe"
    if not venv_python.exists():
        subprocess.run([sys.executable, "-m", "venv", str(install_dir / ".venv")], check=True)
    subprocess.run(
        [str(venv_python), "-m", "pip", "install", "-r", str(source_root / "requirements.txt")],
        check=True,
    )


def copy_desktop_binaries(source_root: Path, install_dir: Path) -> None:
    binaries = [
        source_root / "installer" / "bin" / "aurion_desktop.exe",
    ]
    for binary in binaries:
        if binary.exists():
            shutil.copy2(binary, install_dir / binary.name)


def main() -> int:
    source_root = resolve_source_root()
    install_dir = resolve_install_dir()
    install_dir.mkdir(parents=True, exist_ok=True)

    for relative_path in COPY_ITEMS:
        copy_item(source_root, install_dir, relative_path)

    copy_desktop_binaries(source_root, install_dir)
    (install_dir / "logs").mkdir(parents=True, exist_ok=True)
    (install_dir / "aurion_data").mkdir(parents=True, exist_ok=True)
    write_default_dev_license(install_dir / "config" / "dev_license.json")
    ensure_venv(install_dir, source_root)
    create_shortcut(install_dir)
    create_uninstall_script(install_dir)

    manifest = {
        "installed_at": utc_now_iso(),
        "install_dir": str(install_dir),
        "source_root": str(source_root),
        "product_name": "Aurion BIM Desktop",
        "version": (source_root / "VERSION").read_text(encoding="utf-8").splitlines()[0].strip() if (source_root / "VERSION").exists() else "v0.0.0",
        "desktop_binary": str(install_dir / "aurion_desktop.exe"),
        "venv_python": str(install_dir / ".venv" / "Scripts" / "python.exe"),
        "launchers": {
            "safe": str(install_dir / "run_aurion.cmd"),
            "full": str(install_dir / "run_aurion_full.cmd"),
            "desktop": str(install_dir / "run_aurion_desktop.cmd"),
        },
        "install_flow": ["install", "configure", "launch"],
        "first_run_cta": "create_first_project",
        "update_command": str(install_dir / "update_aurion.cmd"),
        "operator_guide": str(install_dir / "docs" / "manuals" / "local_installer_and_update_flow.md"),
        "desktop_status": str(install_dir / "logs" / "desktop" / "desktop_launcher.latest.json"),
        "modules_available": [
            "vesta",
            "vulcano",
            "jupiter",
            "netuno",
            "lares",
            "flora",
            "topos",
            "naiade",
            "apolo",
            "saturno",
            "mercurio",
            "minerva",
        ],
    }
    (install_dir / "install_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


def utc_now_iso() -> str:
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


if __name__ == "__main__":
    raise SystemExit(main())
