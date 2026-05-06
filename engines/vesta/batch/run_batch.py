from __future__ import annotations

import json
import os
import subprocess
import time
import hashlib
from pathlib import Path

try:
    import yaml  # pyyaml
except Exception:
    yaml = None

OK, WARN, ERR = "[OK]", "[WARN]", "[ERR]"

ROOT = Path(os.environ.get("AURION_ROOT", Path(__file__).resolve().parents[3])).resolve()
SPECS_DIR = ROOT / "engines" / "vesta" / "specs"
OUT_DIR = ROOT / "out" / "vesta"
BLENDER_SCRIPT = ROOT / "tools" / "blender" / "aurion_blender_preview_export.py"

def die(msg: str, code: int = 2):
    print(f"{ERR} {msg}")
    raise SystemExit(code)

def load_spec(p: Path) -> dict:
    if p.suffix.lower() in (".yaml", ".yml"):
        if yaml is None:
            die("pyyaml não instalado. Rode: python -m pip install pyyaml")
        return yaml.safe_load(p.read_text(encoding="utf-8"))
    return json.loads(p.read_text(encoding="utf-8"))

def safe_name(s: str) -> str:
    out = []
    for c in s.strip():
        out.append(c if c.isalnum() or c in "-_" else "_")
    return "".join(out) or "family"

def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def run_blender(blender: str, out_glb: Path, spec_obj: dict, tmp_json: Path) -> tuple[int, str]:
    tmp_json.write_text(json.dumps(spec_obj, ensure_ascii=False, indent=2), encoding="utf-8")
    env = dict(os.environ)
    env["AURION_OUT_GLB"] = str(out_glb)
    env["AURION_SPEC_PATH"] = str(tmp_json)
    cmd = [blender, "-b", "--python", str(BLENDER_SCRIPT)]
    p = subprocess.run(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return p.returncode, (p.stdout or "")
    
def main():
    blender = os.environ.get("BLENDER_EXE", "").strip()
    if not blender:
        die('BLENDER_EXE nao definido. Ex: set "BLENDER_EXE=blender"')
    if not Path(blender).exists():
        die(f"Blender não encontrado: {blender}")

    if not BLENDER_SCRIPT.exists():
        die(f"Script Blender ausente: {BLENDER_SCRIPT}")
    if not SPECS_DIR.exists():
        die(f"Specs dir ausente: {SPECS_DIR}")

    specs = sorted([p for p in SPECS_DIR.rglob("*") if p.suffix.lower() in (".yaml", ".yml", ".json")])
    if not specs:
        die(f"Nenhum spec encontrado em: {SPECS_DIR}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    batch_report = {
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "root": str(ROOT),
        "specs_dir": str(SPECS_DIR),
        "out_dir": str(OUT_DIR),
        "blender_exe": blender,
        "total": len(specs),
        "ok": 0,
        "failed": 0,
        "results": [],
    }

    print(f"{OK} Specs: {len(specs)}")

    for sp in specs:
        t0 = time.time()
        try:
            spec = load_spec(sp)
            fam = (spec.get("family") or sp.stem)
            fam_id = safe_name(str(fam))

            fam_out = OUT_DIR / fam_id
            fam_out.mkdir(parents=True, exist_ok=True)

            out_glb = fam_out / "preview.glb"
            job_log = fam_out / "job.log.txt"
            manifest = fam_out / "manifest.json"

            tmp_json = fam_out / "_spec_tmp.json"
            rc, out = run_blender(blender, out_glb, spec, tmp_json)

            job_log.write_text(out, encoding="utf-8", errors="replace")

            if rc != 0:
                raise RuntimeError(f"Blender exit={rc}. Veja {job_log}")

            if not out_glb.exists():
                raise RuntimeError(f"GLB não gerado: {out_glb}")

            item = {
                "spec": str(sp),
                "family": str(fam),
                "family_id": fam_id,
                "outputs": {"glb": str(out_glb)},
                "hashes": {"glb_sha256": sha256_file(out_glb)},
                "duration_s": round(time.time() - t0, 3),
                "status": "ok",
            }
            manifest.write_text(json.dumps(item, ensure_ascii=False, indent=2), encoding="utf-8")

            batch_report["ok"] += 1
            batch_report["results"].append(item)
            print(f"{OK} {fam_id} -> {out_glb}")

        except Exception as e:
            batch_report["failed"] += 1
            batch_report["results"].append({
                "spec": str(sp),
                "status": "failed",
                "error": str(e),
                "duration_s": round(time.time() - t0, 3),
            })
            print(f"{WARN} {sp.name}: {e}")

    (OUT_DIR / "BATCH_REPORT.json").write_text(json.dumps(batch_report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"{OK} Done. Output: {OUT_DIR}")
    print(f"{OK} Report: {OUT_DIR / 'BATCH_REPORT.json'}")

if __name__ == "__main__":
    main()
