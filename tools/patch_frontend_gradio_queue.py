from __future__ import annotations

import argparse
import re
from pathlib import Path
from datetime import datetime
import shutil
import sys

DEFAULT_APP = Path("apps/frontend/app.py")
DEFAULT_REQ = Path("apps/frontend/requirements.txt")

def backup_file(p: Path) -> Path:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    bak = p.with_suffix(p.suffix + f".bak_{ts}")
    shutil.copy2(p, bak)
    return bak

def patch_frontend_app(app_path: Path, max_threads: int = 16) -> dict:
    """
    Remove:
        demo.queue(concurrency_count=8).launch(...)
    Replace with:
        demo.queue().launch(..., max_threads=16)
    Works even if spacing differs slightly.
    """
    if not app_path.exists():
        return {"ok": False, "error": f"Arquivo não encontrado: {app_path}"}

    original = app_path.read_text(encoding="utf-8", errors="ignore")

    # 1) Caso exato (o que você mostrou)
    target = 'demo.queue(concurrency_count=8).launch(server_name="127.0.0.1", server_port=7860, show_api=False)'
    repl = f'demo.queue().launch(server_name="127.0.0.1", server_port=7860, show_api=False, max_threads={max_threads})'

    updated = original
    changed = 0

    if target in updated:
        updated = updated.replace(target, repl)
        changed += 1
    else:
        # 2) Caso genérico: demo.queue(concurrency_count=QUALQUER).launch(...)
        # Captura a chamada launch inteira e remove concurrency_count.
        pattern = re.compile(
            r"demo\.queue\(\s*concurrency_count\s*=\s*\d+\s*\)\.launch\((.*?)\)",
            re.DOTALL
        )
        m = pattern.search(updated)
        if m:
            inside = m.group(1).strip()
            # injeta max_threads se não existir
            if "max_threads=" not in inside:
                inside2 = inside + f", max_threads={max_threads}"
            else:
                inside2 = inside
            updated = pattern.sub(f"demo.queue().launch({inside2})", updated, count=1)
            changed += 1

    if changed == 0:
        # 3) Caso: demo.queue().launch(...) já está ok
        if "demo.queue().launch(" in updated:
            return {"ok": True, "changed": False, "message": "Nenhuma alteração necessária (já está usando demo.queue().launch)."}
        return {"ok": False, "error": "Não encontrei a linha demo.queue(...).launch(...) para patch."}

    bak = backup_file(app_path)
    app_path.write_text(updated, encoding="utf-8")

    return {"ok": True, "changed": True, "backup": str(bak), "message": f"Patch aplicado com max_threads={max_threads}."}

def pin_hf_hub(req_path: Path, version: str = "0.23.5") -> dict:
    """
    Opcional: garante compatibilidade Gradio 4.44.1 com huggingface_hub que tem HfFolder.
    """
    if not req_path.exists():
        return {"ok": False, "error": f"requirements não encontrado: {req_path}"}

    original = req_path.read_text(encoding="utf-8", errors="ignore").splitlines()

    out = []
    saw = False
    changed = False
    for line in original:
        s = line.strip()
        if s.startswith("huggingface_hub") or s.startswith("huggingface-hub"):
            if not saw:
                out.append(f"huggingface_hub=={version}")
                saw = True
            changed = True
            continue
        out.append(line)

    if not saw:
        out.append(f"huggingface_hub=={version}")
        changed = True

    new_txt = "\n".join(out).rstrip() + "\n"
    old_txt = "\n".join(original).rstrip() + "\n"

    if new_txt != old_txt:
        bak = backup_file(req_path)
        req_path.write_text(new_txt, encoding="utf-8")
        return {"ok": True, "changed": True, "backup": str(bak), "message": f"Pin aplicado: huggingface_hub=={version}"}
    return {"ok": True, "changed": False, "message": "requirements já estava ok."}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True, help="Root do projeto aurion_bim")
    ap.add_argument("--max-threads", type=int, default=16)
    ap.add_argument("--pin-hfhub", action="store_true", help="Também ajusta apps/frontend/requirements.txt")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    if not root.exists():
        print(f"[ERR] Root não existe: {root}")
        sys.exit(2)

    app_path = root / DEFAULT_APP
    req_path = root / DEFAULT_REQ

    r1 = patch_frontend_app(app_path, max_threads=args.max_threads)
    print("[PATCH_FRONTEND]", r1)

    if args.pin_hfhub:
        r2 = pin_hf_hub(req_path, "0.23.5")
        print("[PIN_HFHUB]", r2)
        if r2.get("changed"):
            print("\nAgora rode:")
            print(rf'  python -m pip install -r "{req_path}"')

    if not r1.get("ok"):
        sys.exit(3)

if __name__ == "__main__":
    main()