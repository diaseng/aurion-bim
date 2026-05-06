from __future__ import annotations
import argparse, os, subprocess, sys, time, json
from pathlib import Path
from datetime import datetime

def tag():
    return datetime.now().strftime("%Y%m%d_%H%M%S")

def write(p: Path, s: str):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s, encoding="utf-8", errors="ignore")

def run_capture(cmd: str, cwd: Path, env: dict, timeout: int = 40) -> dict:
    try:
        cp = subprocess.run(cmd, cwd=str(cwd), env=env, shell=True,
                            text=True, capture_output=True, timeout=timeout)
        return {"cmd": cmd, "returncode": cp.returncode, "stdout": cp.stdout or "", "stderr": cp.stderr or "", "ok": cp.returncode == 0}
    except subprocess.TimeoutExpired as e:
        return {"cmd": cmd, "returncode": 124, "stdout": (e.stdout or "") if hasattr(e, "stdout") else "", "stderr": (e.stderr or "") if hasattr(e, "stderr") else "", "ok": False, "timeout": timeout}

def netstat_listen(port: int) -> bool:
    cp = subprocess.run(f'netstat -ano | findstr :{port}', shell=True, text=True, capture_output=True)
    out = (cp.stdout or "") + (cp.stderr or "")
    return "LISTENING" in out.upper()

def start_probe(name: str, cmd: str, cwd: Path, env: dict, seconds: int = 6) -> dict:
    """
    Sobe o processo por alguns segundos e captura output SEM bloquear.
    """
    p = subprocess.Popen(cmd, cwd=str(cwd), env=env, shell=True, text=True,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    out = ""
    t_end = time.time() + seconds
    try:
        while time.time() < t_end:
            rc = p.poll()
            if p.stdout is not None:
                chunk = p.stdout.read(1)  # 1 char, evita travar em newline
                if chunk:
                    out += chunk
            if rc is not None:
                break
        rc = p.poll()
        return {"name": name, "cmd": cmd, "exit_code": rc, "output": out}
    finally:
        try:
            p.terminate()
        except Exception:
            pass

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--blender", required=True)
    ap.add_argument("--orch-port", type=int, default=7005)
    ap.add_argument("--vesta-port", type=int, default=7011)
    args = ap.parse_args()

    root = Path(args.root).resolve()
    blender = Path(args.blender)

    if not root.exists():
        raise SystemExit(f"[ERR] root não existe: {root}")
    if not (root / "aurion_env_activate.cmd").exists():
        raise SystemExit("[ERR] Não encontrei aurion_env_activate.cmd no root.")
    if not blender.exists():
        raise SystemExit(f"[ERR] blender.exe não encontrado: {blender}")

    report_dir = root / "tools" / "reports" / "run_all_debug" / tag()
    report_dir.mkdir(parents=True, exist_ok=True)

    env = os.environ.copy()
    env["BLENDER_EXE"] = str(blender)
    env["AURION_ORCH_URL"] = f"http://127.0.0.1:{args.orch_port}"

    # imports
    checks = {
        "import_fastapi_uvicorn": r'python -c "import fastapi,uvicorn; print(fastapi.__version__); print(uvicorn.__version__)"',
        "import_gradio": r'python -c "import gradio as gr; print(gr.__version__)"',
    }
    results = {"imports": {}, "probes": {}, "ports": {}}
    for k, cmd in checks.items():
        r = run_capture(cmd, cwd=root, env=env, timeout=40)
        results["imports"][k] = r
        write(report_dir / f"{k}.stdout.txt", r["stdout"])
        write(report_dir / f"{k}.stderr.txt", r["stderr"])

    # probes (sobem por poucos segundos)
    orch = start_probe("orchestrator", f"python -m uvicorn apps.backend_orchestrator.app:app --host 127.0.0.1 --port {args.orch_port}", root, env, seconds=6)
    vesta = start_probe("vesta", f"python -m uvicorn engines.vesta.app:app --host 127.0.0.1 --port {args.vesta_port}", root, env, seconds=6)
    front = start_probe("frontend", r"python apps\frontend\app.py", root, env, seconds=8)

    results["probes"]["orchestrator"] = orch
    results["probes"]["vesta"] = vesta
    results["probes"]["frontend"] = front

    write(report_dir / "orchestrator.log.txt", orch["output"])
    write(report_dir / "vesta.log.txt", vesta["output"])
    write(report_dir / "frontend.log.txt", front["output"])

    results["ports"][str(args.orch_port)] = netstat_listen(args.orch_port)
    results["ports"][str(args.vesta_port)] = netstat_listen(args.vesta_port)
    results["ports"]["7860"] = netstat_listen(7860)

    write(report_dir / "report.json", json.dumps(results, indent=2, ensure_ascii=False))

    print("\n====================================================")
    print("Relatório salvo em:")
    print(report_dir)
    print("Ports listening:", results["ports"])
    print("Exit codes:", {k: v.get("exit_code") for k, v in results["probes"].items()})
    print("====================================================\n")

    print("Cole aqui os 3 logs para eu corrigir na próxima mensagem:")
    print(report_dir / "orchestrator.log.txt")
    print(report_dir / "vesta.log.txt")
    print(report_dir / "frontend.log.txt")

if __name__ == "__main__":
    main()