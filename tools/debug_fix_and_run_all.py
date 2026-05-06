from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from datetime import datetime
import json

def now_tag() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")

def write_text(p: Path, s: str):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s, encoding="utf-8", errors="ignore")

def run_capture(cmd: str, cwd: Path, env: dict, timeout: int = 25) -> dict:
    """
    Roda um comando e captura stdout/stderr.
    """
    try:
        cp = subprocess.run(
            cmd,
            cwd=str(cwd),
            env=env,
            shell=True,
            text=True,
            capture_output=True,
            timeout=timeout,
        )
        return {
            "ok": cp.returncode == 0,
            "returncode": cp.returncode,
            "stdout": cp.stdout or "",
            "stderr": cp.stderr or "",
            "cmd": cmd,
        }
    except subprocess.TimeoutExpired as e:
        return {
            "ok": False,
            "returncode": 124,
            "stdout": (e.stdout or "") if hasattr(e, "stdout") else "",
            "stderr": (e.stderr or "") if hasattr(e, "stderr") else "",
            "cmd": cmd,
            "timeout": timeout,
        }

def check_port_listening(port: int) -> bool:
    # netstat no Windows
    cmd = f'netstat -ano | findstr :{port}'
    cp = subprocess.run(cmd, shell=True, text=True, capture_output=True)
    out = (cp.stdout or "") + (cp.stderr or "")
    return "LISTENING" in out.upper()

def patch_frontend_launch(app_path: Path) -> dict:
    """
    Garante que o launch esteja com server_name e server_port fixos e sem concurrency_count.
    """
    if not app_path.exists():
        return {"ok": False, "error": f"Não encontrei {app_path}"}

    txt = app_path.read_text(encoding="utf-8", errors="ignore")
    changed = False

    # Remove demo.queue(concurrency_count=...)
    txt2 = re.sub(r"demo\.queue\(\s*concurrency_count\s*=\s*\d+\s*\)", "demo.queue()", txt)
    if txt2 != txt:
        txt = txt2
        changed = True

    # Se existir demo.queue().launch(...) vamos garantir args
    # Substitui a chamada launch inteira se encontrarmos no final do arquivo
    launch_pat = re.compile(r"demo\.queue\(\)\.launch\((.*?)\)", re.DOTALL)
    m = launch_pat.search(txt)
    if m:
        inside = m.group(1)
        # Remove server_name/server_port duplicados e concurrency_count
        inside = re.sub(r"server_name\s*=\s*(['\"]).*?\1\s*,?", "", inside)
        inside = re.sub(r"server_port\s*=\s*\d+\s*,?", "", inside)
        inside = re.sub(r"max_threads\s*=\s*\d+\s*,?", "", inside)
        inside = re.sub(r"inbrowser\s*=\s*(True|False)\s*,?", "", inside)
        inside = inside.strip().strip(",")
        # monta args garantidos
        new_inside = 'server_name="127.0.0.1", server_port=7860, show_api=False, max_threads=16, inbrowser=True'
        if inside:
            new_inside = new_inside + ", " + inside
        txt_new = launch_pat.sub(f"demo.queue().launch({new_inside})", txt, count=1)
        if txt_new != txt:
            txt = txt_new
            changed = True
    else:
        # Se não achou launch, não inventa (reporta)
        return {"ok": True, "changed": changed, "note": "Não encontrei demo.queue().launch(...) para ajustar."}

    if changed:
        bak = app_path.with_suffix(app_path.suffix + f".bak_{now_tag()}")
        bak.write_text(txt2 if 'txt2' in locals() else txt, encoding="utf-8", errors="ignore")
        app_path.write_text(txt, encoding="utf-8", errors="ignore")
        return {"ok": True, "changed": True, "backup": str(bak)}
    return {"ok": True, "changed": False}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--blender", required=True)
    ap.add_argument("--orch-port", type=int, default=7005)
    ap.add_argument("--vesta-port", type=int, default=7011)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    blender = Path(args.blender)

    if not root.exists():
        raise SystemExit(f"[ERR] root não existe: {root}")
    if not (root / "aurion_env_activate.cmd").exists():
        raise SystemExit("[ERR] Não encontrei aurion_env_activate.cmd no root.")
    if not blender.exists():
        raise SystemExit(f"[ERR] Blender não encontrado: {blender}")

    report_dir = root / "tools" / "reports" / "run_all_debug" / now_tag()
    report_dir.mkdir(parents=True, exist_ok=True)

    # Ambiente do processo atual (você já está com aurion-intel ativo)
    env = os.environ.copy()
    env["BLENDER_EXE"] = str(blender)
    env["AURION_ORCH_URL"] = f"http://127.0.0.1:{args.orch_port}"

    # 1) Patch launch frontend (preventivo)
    frontend_app = root / "apps" / "frontend" / "app.py"
    patch_r = patch_frontend_launch(frontend_app)
    write_text(report_dir / "patch_frontend.json", json.dumps(patch_r, indent=2, ensure_ascii=False))

    # 2) Diagnóstico rápido por "import check" (falha comum)
    checks = {
        "import_fastapi": r'python -c "import fastapi; print(fastapi.__version__)"',
        "import_uvicorn": r'python -c "import uvicorn; print(uvicorn.__version__)"',
        "import_gradio": r'python -c "import gradio as gr; print(gr.__version__)"',
    }
    check_results = {}
    for k, cmd in checks.items():
        r = run_capture(cmd, cwd=root, env=env, timeout=25)
        check_results[k] = r
        write_text(report_dir / f"{k}.stdout.txt", r["stdout"])
        write_text(report_dir / f"{k}.stderr.txt", r["stderr"])
    write_text(report_dir / "imports.json", json.dumps(check_results, indent=2, ensure_ascii=False))

    # Se gradio import falhar, parar aqui e sugerir pip install
    if not check_results["import_gradio"]["ok"]:
        print("\n[ERR] Import gradio falhou. Veja o relatório:")
        print(report_dir)
        print("\nSugestão imediata:")
        print(r'  python -m pip install -r apps\frontend\requirements.txt')
        sys.exit(3)

    # 3) Start services (sem abrir janela), cada um por alguns segundos pra ver se sobe
    # Orchestrator
    orch_cmd = f'python -m uvicorn apps.backend_orchestrator.app:app --host 127.0.0.1 --port {args.orch_port}'
    vesta_cmd = f'python -m uvicorn engines.vesta.app:app --host 127.0.0.1 --port {args.vesta_port}'
    front_cmd = r'python apps\frontend\app.py'

    procs = []

    def spawn(name: str, cmd: str) -> subprocess.Popen:
        p = subprocess.Popen(
            cmd, cwd=str(root), env=env,
            shell=True, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT
        )
        procs.append((name, p))
        return p

    if args.dry_run:
        print("[DRY_RUN] Não vou iniciar serviços.")
        print("Report dir:", report_dir)
        return

    print("[RUN] Starting Orchestrator...")
    spawn("orchestrator", orch_cmd)
    time.sleep(2)

    print("[RUN] Starting Vesta...")
    spawn("vesta", vesta_cmd)
    time.sleep(2)

    print("[RUN] Starting Frontend...")
    spawn("frontend", front_cmd)
    time.sleep(4)

    # Captura logs iniciais e verifica listening
    logs = {}
    for name, p in procs:
        out = ""
        try:
            # lê sem bloquear muito
            t0 = time.time()
            while time.time() - t0 < 2:
                if p.stdout is None:
                    break
                line = p.stdout.readline()
                if not line:
                    break
                out += line
        except Exception:
            pass
        logs[name] = out
        write_text(report_dir / f"{name}.log.txt", out)

    status = {
        "ports": {
            str(args.orch_port): check_port_listening(args.orch_port),
            str(args.vesta_port): check_port_listening(args.vesta_port),
            "7860": check_port_listening(7860),
        }
    }
    write_text(report_dir / "status.json", json.dumps(status, indent=2, ensure_ascii=False))

    # Se algum processo já morreu, anota
    died = {}
    for name, p in procs:
        rc = p.poll()
        died[name] = rc
    write_text(report_dir / "exit_codes.json", json.dumps(died, indent=2, ensure_ascii=False))

    # encerra tudo
    for _, p in procs:
        try:
            p.terminate()
        except Exception:
            pass

    print("\n====================================================")
    print("Relatório salvo em:")
    print(report_dir)
    print("Ports listening:", status["ports"])
    print("Exit codes:", died)
    print("====================================================\n")

    # Sugestão conforme portas
    if status["ports"].get("7860") or status["ports"].get(str(args.orch_port)) or status["ports"].get(str(args.vesta_port)):
        print("Pelo menos um serviço chegou a abrir porta. Agora use o supervisor/janelas normalmente.")
    else:
        print("Nenhuma porta abriu. Abra os logs em tools/reports/run_all_debug e cole aqui:")
        print(f"  {report_dir / 'orchestrator.log.txt'}")
        print(f"  {report_dir / 'vesta.log.txt'}")
        print(f"  {report_dir / 'frontend.log.txt'}")

if __name__ == "__main__":
    main()