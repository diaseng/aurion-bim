from __future__ import annotations

import argparse
import os
import subprocess
import time
from pathlib import Path

def ensure_opencl_temp(env_prefix: Path) -> dict:
    """
    Mitiga warnings:
      - 'Não foi possível encontrar ... OpenCL\\vendors\\temp.txt'
    Criando a pasta e um temp.txt vazio.
    """
    vendors_dir = env_prefix / "Library" / "etc" / "OpenCL" / "vendors"
    temp_txt = vendors_dir / "temp.txt"
    try:
        vendors_dir.mkdir(parents=True, exist_ok=True)
        if not temp_txt.exists():
            temp_txt.write_text("", encoding="utf-8")
        return {"ok": True, "path": str(temp_txt)}
    except Exception as e:
        return {"ok": False, "error": str(e), "path": str(temp_txt)}

def start_window(title: str, cmdline: str, cwd: Path):
    # Abre uma janela cmd separada mantendo a janela viva (/k)
    full = f'start "{title}" cmd /k "{cmdline}"'
    subprocess.Popen(full, cwd=str(cwd), shell=True)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--blender", required=True)
    ap.add_argument("--orch-port", type=int, default=7005)
    ap.add_argument("--vesta-port", type=int, default=7011)
    ap.add_argument("--delay", type=float, default=1.5, help="Delay entre start das janelas")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    blender = Path(args.blender)

    if not root.exists():
        raise SystemExit(f"[ERR] root não existe: {root}")
    if not (root / "aurion_env_activate.cmd").exists():
        raise SystemExit(f"[ERR] aurion_env_activate.cmd não encontrado em: {root}")
    if not blender.exists():
        raise SystemExit(f"[ERR] blender.exe não encontrado: {blender}")

    # tenta inferir o prefixo do env pelo padrão que você usa
    # (Miniforge3\envs\aurion-intel)
    userprofile = Path(os.environ.get("USERPROFILE") or Path.home())
    env_prefix = userprofile / "Miniforge3" / "envs" / "aurion-intel"
    if env_prefix.exists():
        r = ensure_opencl_temp(env_prefix)
        print("[OPENCL_FIX]", r)
    else:
        print("[OPENCL_FIX] env_prefix não encontrado, pulando:", env_prefix)

    orch_url = f"http://127.0.0.1:{args.orch_port}"

    # Comandos internos (cada janela ativa env de novo, mas com delay reduz colisões)
    orch_cmd = (
        f'cd /d "{root}" && '
        f'call aurion_env_activate.cmd && '
        f'python -m uvicorn apps.backend_orchestrator.app:app --host 127.0.0.1 --port {args.orch_port}'
    )
    vesta_cmd = (
        f'cd /d "{root}" && '
        f'call aurion_env_activate.cmd && '
        f'set "BLENDER_EXE={blender}" && '
        f'python -m uvicorn engines.vesta.app:app --host 127.0.0.1 --port {args.vesta_port}'
    )
    front_cmd = (
        f'cd /d "{root}" && '
        f'call aurion_env_activate.cmd && '
        f'set "AURION_ORCH_URL={orch_url}" && '
        f'python apps\\frontend\\app.py'
    )

    print("[START] Orchestrator...")
    start_window("Aurion Orchestrator", orch_cmd, root)
    time.sleep(args.delay)

    print("[START] Vesta...")
    start_window("Aurion Vesta", vesta_cmd, root)
    time.sleep(args.delay)

    print("[START] Frontend...")
    start_window("Aurion Frontend", front_cmd, root)

    print("\nOK.")
    print("Frontend:", "http://127.0.0.1:7860")
    print("Orchestrator:", orch_url)
    print("Vesta:", f"http://127.0.0.1:{args.vesta_port}")

if __name__ == "__main__":
    main()
