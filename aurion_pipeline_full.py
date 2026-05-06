# aurion_pipeline_full.py
# Aurion BIM — executor completo (Vesta + Saturno + Minerva esquelético)
# Gera GLB, IFC e IFCJSON a partir de specs, valida IDS, escreve manifestos e actualiza o registry.

from __future__ import annotations
import argparse, json, os, shutil, subprocess, sys, time
from pathlib import Path
from typing import Dict, Tuple

try:
    import yaml
except ImportError:
    yaml = None

ROOT = Path(os.environ.get("AURION_ROOT", Path(__file__).resolve().parent)).resolve()
BLENDER_EXE = Path(os.environ.get("BLENDER_EXE", shutil.which("blender") or "blender"))
SPEC_DIR = ROOT / "engines" / "vesta" / "specs"
OUT_DIR = ROOT / "out" / "vesta"
REGISTRY_PATH = ROOT / "shared" / "registry.json"
BLENDER_SCRIPT = ROOT / "tools" / "blender" / "aurion_blender_preview_export.py"
WORKER_IFC = ROOT / "engines" / "vesta" / "vesta_ifc_worker.py"
IFC_CONVERT = shutil.which("IfcConvert")
IFC_TESTER = shutil.which("ifctester")

def ler_spec(p: Path) -> Dict:
    if p.suffix.lower() in (".yml", ".yaml"):
        assert yaml, "pyyaml não está instalado"
        return yaml.safe_load(p.read_text(encoding="utf-8"))
    return json.loads(p.read_text(encoding="utf-8"))

def executar_blender(spec_json: Path, out_glb: Path) -> Tuple[int, str]:
    env = os.environ.copy()
    env["AURION_SPEC_PATH"] = str(spec_json)
    env["AURION_OUT_GLB"] = str(out_glb)
    cmd = [str(BLENDER_EXE), "-b", "--python", str(BLENDER_SCRIPT)]
    p = subprocess.run(cmd, env=env, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr

def gerar_ifc(spec_json: Path, out_ifc: Path, out_ifcjson: Path) -> Tuple[int, str]:
    cmd = [sys.executable, str(WORKER_IFC),
           "--spec", str(spec_json),
           "--out-ifc", str(out_ifc),
           "--out-ifcjson", str(out_ifcjson)]
    p = subprocess.run(cmd, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr

def ifc_para_glb(ifc_path: Path, glb_out: Path) -> Tuple[int, str]:
    if not IFC_CONVERT:
        return (1, "IfcConvert não está instalado")
    cmd = [IFC_CONVERT, str(ifc_path), str(glb_out), "--center-model", "-j", "0"]
    p = subprocess.run(cmd, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr

def validar_ids(ids_path: Path, ifc_path: Path, html_out: Path, json_out: Path) -> Tuple[int, str]:
    if not IFC_TESTER:
        return (1, "ifctester não está instalado")
    cmd = [IFC_TESTER, "validate", str(ifc_path), str(ids_path),
           "--report", str(html_out), "--report-json", str(json_out)]
    p = subprocess.run(cmd, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr

def sha256_de_arquivo(p: Path) -> str:
    import hashlib
    h = hashlib.sha256()
    with p.open("rb") as f:
        for parte in iter(lambda: f.read(8192), b""):
            h.update(parte)
    return h.hexdigest()

def actualizar_registro(entry: Dict) -> None:
    registry = {"version": "aurion.registry@1", "entries": []}
    if REGISTRY_PATH.exists():
        try:
            registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    registry["entries"] = [e for e in registry.get("entries", []) if e.get("id") != entry["id"]]
    registry["entries"].append(entry)
    REGISTRY_PATH.write_text(json.dumps(registry, indent=2, ensure_ascii=False), encoding="utf-8")

def processar_spec(spec_path: Path) -> Dict:
    spec = ler_spec(spec_path)
    family = spec.get("family") or spec_path.stem
    sid = spec.get("id") or spec_path.stem.replace(" ", "_")
    fam_dir = OUT_DIR / sid
    fam_dir.mkdir(parents=True, exist_ok=True)

    tmp_json = fam_dir / "_spec.json"
    tmp_json.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
    glb_out = fam_dir / "preview.glb"
    ifc_out = fam_dir / f"{sid}.ifc"
    ifcjson_out = fam_dir / f"{sid}.ifc.json"
    log_blender = fam_dir / "blender.log.txt"
    log_ifc = fam_dir / "ifc_worker.log.txt"
    manifest = fam_dir / "manifest.json"

    rc_b, log_b = executar_blender(tmp_json, glb_out)
    log_blender.write_text(log_b, encoding="utf-8")
    if rc_b != 0:
        return {"spec": str(spec_path), "status": "erro-blender", "erro": log_b}

    rc_ifc, log_ifc_txt = gerar_ifc(tmp_json, ifc_out, ifcjson_out)
    log_ifc.write_text(log_ifc_txt, encoding="utf-8")
    if rc_ifc != 0:
        return {"spec": str(spec_path), "status": "erro-ifc", "erro": log_ifc_txt}

    glb_ifc = None
    if IFC_CONVERT:
        glb_model = fam_dir / "model.glb"
        rc_c, _ = ifc_para_glb(ifc_out, glb_model)
        if rc_c == 0 and glb_model.exists():
            glb_ifc = glb_model

    qa = spec.get("qa") or {}
    ids_reports = {}
    if IFC_TESTER and isinstance(qa, dict) and "ids" in qa:
        ids_file = Path(ROOT / "qa" / "ids" / qa["ids"][0])
        html_r = fam_dir / "ids_report.html"
        json_r = fam_dir / "ids_report.json"
        rc_t, _ = validar_ids(ids_file, ifc_out, html_r, json_r)
        if rc_t == 0:
            ids_reports = {"ids": str(ids_file), "html": str(html_r), "json": str(json_r)}

    manifesto = {
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "family": family,
        "id": sid,
        "spec": str(spec_path),
        "artifacts": {
            "glb_preview": str(glb_out),
            "ifc": str(ifc_out),
            "ifcjson": str(ifcjson_out),
            "glb_model": str(glb_ifc) if glb_ifc else None,
            "ids_reports": ids_reports or None,
        },
        "hashes": {
            "glb_preview": sha256_de_arquivo(glb_out),
            "ifc": sha256_de_arquivo(ifc_out),
            "ifcjson": sha256_de_arquivo(ifcjson_out),
            "glb_model": sha256_de_arquivo(glb_ifc) if glb_ifc else None,
        },
    }
    manifest.write_text(json.dumps(manifesto, indent=2, ensure_ascii=False), encoding="utf-8")
    actualizar_registro({"id": sid, "kind": "vesta-family", "manifest": str(manifest)})
    return {"spec": str(spec_path), "status": "ok", "manifest": str(manifest)}

def main():
    specs = sorted([p for p in SPEC_DIR.rglob("*") if p.suffix.lower() in (".yaml", ".yml", ".json")])
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    resultados = []
    for sp in specs:
        print("Processando", sp.name)
        resultados.append(processar_spec(sp))
    relatorio = {"resultados": resultados, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    (OUT_DIR / "BATCH_REPORT.json").write_text(json.dumps(relatorio, indent=2, ensure_ascii=False), encoding="utf-8")
    print("Batch concluído; veja out/vesta/BATCH_REPORT.json")

if __name__ == "__main__":
    main()
