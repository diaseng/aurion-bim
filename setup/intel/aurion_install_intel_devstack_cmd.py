# -*- coding: utf-8 -*-
r"""
aurion_install_intel_devstack_cmd.py
- Encontra conda.exe (Miniforge/Anaconda/Conda-forge)
- Cria env "aurion-intel"
- Instala: openvino, mkl, tbb, intel-openmp (conda-forge)
- Gera aurion_env_activate.cmd chamando activate.bat (robusto no Windows)
"""
from __future__ import annotations
import argparse, json, os, subprocess, shutil
from pathlib import Path
from datetime import datetime

OK, ERR = "[OK]", "[ERR]"

def run(cmd, cwd=None, check=True):
    return subprocess.run(cmd, cwd=str(cwd) if cwd else None, text=True, capture_output=True, check=check)

def is_admin() -> bool:
    try:
        import ctypes
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False

def find_conda_candidates():
    cands = []
    env = os.environ.get("CONDA_EXE", "").strip()
    if env and Path(env).exists():
        cands.append(Path(env))
    commons = [
        r"C:\miniforge3\Scripts\conda.exe",
        r"C:\ProgramData\miniforge3\Scripts\conda.exe",
        r"C:\ProgramData\Anaconda3\Scripts\conda.exe",
        str(Path.home() / "miniforge3" / "Scripts" / "conda.exe"),
        str(Path.home() / "anaconda3" / "Scripts" / "conda.exe"),
    ]
    for p in commons:
        pp = Path(p)
        if pp.exists():
            cands.append(pp)
    w = shutil.which("conda")
    if w:
        pp = Path(w)
        if pp.suffix.lower() == ".exe" and pp.exists():
            cands.append(pp)
    out, seen = [], set()
    for p in cands:
        ps = str(p).lower()
        if ps not in seen:
            out.append(p); seen.add(ps)
    return out

def write_activate_cmd(root: Path, conda_exe: Path, env_name: str) -> Path:
    activate_bat = conda_exe.parent / "activate.bat"
    p = root / "aurion_env_activate.cmd"
    p.write_text(
f"""@echo off
setlocal
set ENV_NAME={env_name}
if exist "{activate_bat}" (
  call "{activate_bat}" %ENV_NAME%
  goto :ok
)
where conda >nul 2>nul
if %errorlevel%==0 (
  call conda activate %ENV_NAME%
  goto :ok
)
echo Nao encontrei activate.bat do conda.
echo - conda.exe: {conda_exe}
echo - activate.bat esperado: {activate_bat}
exit /b 1
:ok
echo Env active: %ENV_NAME%
python -c "import sys; print('python:', sys.version)"
python -c "import openvino as ov; print('openvino:', ov.get_version())"
cmd /k
""", encoding="utf-8")
    return p

def ensure_env(conda_exe: Path, env_name: str, pyver: str, force: bool):
    r = run([str(conda_exe), "env", "list"])
    if env_name.lower() in (r.stdout or "").lower() and force:
        run([str(conda_exe), "env", "remove", "-n", env_name, "-y"], check=False)
    run([str(conda_exe), "create", "-n", env_name, "-y", f"python={pyver}", "-c", "conda-forge"])

def install_pkgs(conda_exe: Path, env_name: str):
    pkgs = ["openvino=2024.6.*","mkl","mkl-include","tbb","intel-openmp","numexpr","pip"]
    run([str(conda_exe), "install", "-n", env_name, "-y", "-c", "conda-forge", *pkgs])

def write_report(root: Path, data: dict):
    (root / "AURION_INTEL_DEVSTACK_CMD_REPORT.json").write_text(json.dumps(data, indent=2), encoding="utf-8")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--env-name", default="aurion-intel")
    ap.add_argument("--python", default="3.11")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    root = Path(args.root).resolve(); root.mkdir(parents=True, exist_ok=True)
    data = {"ts": datetime.utcnow().isoformat()+"Z", "root": str(root), "admin": is_admin(), "summary": {}}

    cands = find_conda_candidates()
    data["summary"]["conda_candidates_found"] = [str(p) for p in cands]
    if not cands:
        raise SystemExit(f"{ERR} Nao encontrei conda.exe.")
    conda_exe = cands[0]
    data["summary"]["conda_exe"] = str(conda_exe)

    ensure_env(conda_exe, args.env_name, args.python, args.force)
    install_pkgs(conda_exe, args.env_name)
    act = write_activate_cmd(root, conda_exe, args.env_name)
    data["summary"]["activate_cmd"] = str(act)
    write_report(root, data)
    print(f"{OK} DevStack installed. Activate: {act}")

if __name__ == "__main__":
    main()
