# aurion_generate_all.py
# Gera/normaliza estrutura local do Aurion BIM (Orquestrador + Engines) e pipeline batch (Vesta/Saturno/Minerva)
# Windows-first. Idempotente. Sem dependência de git. Não baixa “assets” pesados por padrão.
#
# Baseado nos documentos do projeto:
# - Contratos e portas do core local: Minerva 7000, Vesta 7011, Saturno 7012, Topos 7013; endpoints /health /capabilities /jobs/*; Minerva /ifc/central e /registry
# - Specs YAML/JSON para Vesta (famílias) e Blender headless
# - Integração Saturno (SINAPI) e Minerva (RAG/treino com stack Intel)
#
# Uso (CMD):
#   py aurion_generate_all.py --root . --blender blender --force
#
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import textwrap
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

OK = "[OK]"
WARN = "[WARN]"
ERR = "[ERR]"

DEFAULT_PORTS = {
    "minerva": 7000,
    "vesta": 7011,
    "saturno": 7012,
    "topos": 7013,
}

# ===== helpers =====

def now_iso() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def die(msg: str, code: int = 2) -> None:
    print(f"{ERR} {msg}")
    raise SystemExit(code)

def ensure_dir(p: Path) -> None:
    p.mkdir(parents=True, exist_ok=True)

def write_text(p: Path, s: str) -> None:
    ensure_dir(p.parent)
    p.write_text(s, encoding="utf-8")

def write_json(p: Path, obj: Any) -> None:
    ensure_dir(p.parent)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")

def read_text(p: Path) -> str:
    return p.read_text(encoding="utf-8", errors="ignore")

def exists_file(p: Path) -> bool:
    return p.exists() and p.is_file()

def safe_id(name: str) -> str:
    s = (name or "").strip().lower()
    s = re.sub(r"[^a-z0-9_\-]+", "-", s)
    return s.strip("-_") or "module"

def run(cmd: List[str], cwd: Optional[Path] = None, check: bool = True) -> Tuple[int, str]:
    # Windows-friendly: avoid shell unless necessary
    try:
        p = subprocess.run(
            cmd,
            cwd=str(cwd) if cwd else None,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            check=False,
        )
        out = (p.stdout or "").strip()
        if check and p.returncode != 0:
            raise RuntimeError(out)
        return p.returncode, out
    except Exception as e:
        if check:
            raise
        return 1, f"{e}"

def which(exe: str) -> Optional[str]:
    return shutil.which(exe)

# ===== repo layout =====

@dataclass
class Layout:
    root: Path

    apps: Path
    engines: Path
    tools: Path
    out: Path
    docs: Path
    shared: Path
    registry: Path

    # apps
    backend_orchestrator: Path
    frontend: Path

    # engines
    vesta: Path
    saturno: Path
    minerva: Path
    topos: Path

    # vesta specifics
    vesta_specs: Path
    vesta_batch: Path

    # saturno specifics
    saturno_sinapi: Path
    saturno_etl: Path
    saturno_monthly: Path

    # minerva specifics
    minerva_rag: Path
    minerva_models: Path
    minerva_training: Path

    # tools
    blender_dir: Path
    intel_dir: Path

def layout(root: Path) -> Layout:
    root = root.resolve()
    apps = root / "apps"
    engines = root / "engines"
    tools = root / "tools"
    out = root / "out"
    docs = root / "docs"
    shared = root / "shared"
    registry = shared / "registry.json"

    backend_orchestrator = apps / "backend_orchestrator"
    frontend = apps / "frontend"

    vesta = engines / "vesta"
    saturno = engines / "saturno"
    minerva = engines / "minerva"
    topos = engines / "topos"

    vesta_specs = vesta / "specs"
    vesta_batch = vesta / "batch"

    saturno_sinapi = saturno / "sinapi"
    saturno_etl = saturno / "etl"
    saturno_monthly = saturno_sinapi / "monthly"

    minerva_rag = minerva / "rag"
    minerva_models = minerva / "models"
    minerva_training = minerva / "training"

    blender_dir = tools / "blender"
    intel_dir = tools / "intel"

    return Layout(
        root=root,
        apps=apps,
        engines=engines,
        tools=tools,
        out=out,
        docs=docs,
        shared=shared,
        registry=registry,
        backend_orchestrator=backend_orchestrator,
        frontend=frontend,
        vesta=vesta,
        saturno=saturno,
        minerva=minerva,
        topos=topos,
        vesta_specs=vesta_specs,
        vesta_batch=vesta_batch,
        saturno_sinapi=saturno_sinapi,
        saturno_etl=saturno_etl,
        saturno_monthly=saturno_monthly,
        minerva_rag=minerva_rag,
        minerva_models=minerva_models,
        minerva_training=minerva_training,
        blender_dir=blender_dir,
        intel_dir=intel_dir,
    )

# ===== templates =====

ENGINE_REQS = """\
fastapi>=0.110
uvicorn[standard]>=0.27
pydantic>=2
requests>=2.31
"""

BACKEND_REQS = """\
fastapi==0.110.0
uvicorn[standard]==0.27.1
requests==2.31.0
"""

FRONTEND_REQS = """\
gradio==4.44.1
requests==2.31.0
"""

# Minimal FastAPI engine app.py with contracts: /health /capabilities /jobs/submit /jobs/{id}
ENGINE_APP_PY = """\
from __future__ import annotations
import time, uuid
from typing import Any, Dict, Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="{title}")

class SubmitJob(BaseModel):
    kind: str = Field(..., description="job kind")
    payload: Dict[str, Any] = Field(default_factory=dict)

JOBS: Dict[str, Dict[str, Any]] = {{}}

@app.get("/health")
def health():
    return {{"ok": True, "service": "{service_id}", "ts": time.time()}}

@app.get("/capabilities")
def capabilities():
    return {{
        "ok": True,
        "service": "{service_id}",
        "job_kinds": {job_kinds},
        "contracts": {{
            "health": "/health",
            "capabilities": "/capabilities",
            "jobs_submit": "/jobs/submit",
            "jobs_get": "/jobs/{{job_id}}",
        }}
    }}

@app.post("/jobs/submit")
def jobs_submit(req: SubmitJob):
    job_id = str(uuid.uuid4())
    JOBS[job_id] = {{
        "job_id": job_id,
        "kind": req.kind,
        "status": "done",
        "submitted_at": time.time(),
        "result": {{
            "echo": req.payload,
            "note": "stub result (replace with real pipeline)",
        }}
    }}
    return {{"ok": True, "job_id": job_id}}

@app.get("/jobs/{job_id}")
def jobs_get(job_id: str):
    item = JOBS.get(job_id)
    if not item:
        raise HTTPException(status_code=404, detail="job not found")
    return {{"ok": True, "job": item}}
"""

# Minerva FastAPI: /health /capabilities /registry /ifc/central
MINERVA_APP_PY = """\
from __future__ import annotations
import json, time, uuid
from pathlib import Path
from typing import Any, Dict
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[2]  # .../engines/minerva/app.py -> root
REGISTRY_PATH = ROOT / "shared" / "registry.json"

app = FastAPI(title="Aurion BIM - Minerva (local)")

ARTIFACTS: Dict[str, Dict[str, Any]] = {{}}

class CentralReq(BaseModel):
    include_topos: bool = True
    include_vesta: bool = True
    include_saturno: bool = True
    notes: str = ""
    payload: Dict[str, Any] = Field(default_factory=dict)

@app.get("/health")
def health():
    return {{"ok": True, "service": "minerva", "ts": time.time()}}

@app.get("/capabilities")
def capabilities():
    return {{
        "ok": True,
        "service": "minerva",
        "contracts": {{
            "health": "/health",
            "capabilities": "/capabilities",
            "registry": "/registry",
            "ifc_central": "/ifc/central",
            "artifact_get": "/artifact/{{artifact_id}}",
        }},
        "note": "MVP orchestration placeholder",
    }}

@app.get("/registry")
def registry_get():
    if not REGISTRY_PATH.exists():
        raise HTTPException(status_code=404, detail=f"registry not found: {REGISTRY_PATH}")
    return json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))

@app.post("/ifc/central")
def ifc_central(req: CentralReq):
    # Orquestração MVP (stub): cria um artifact e "simula" jobs vesta/saturno/topos.
    artifact_id = str(uuid.uuid4())
    artifact = {{
        "artifact_id": artifact_id,
        "created_at": time.time(),
        "include_topos": req.include_topos,
        "include_vesta": req.include_vesta,
        "include_saturno": req.include_saturno,
        "notes": req.notes,
        "payload": req.payload,
        "jobs": {{
            "topos": {{"status": "stub"}},
            "vesta": {{"status": "stub"}},
            "saturno": {{"status": "stub"}},
        }},
        "outputs": {{
            "ifc": None,
            "glb": None,
            "report": None,
        }}
    }}
    ARTIFACTS[artifact_id] = artifact
    return {{
        "ok": True,
        "artifact_id": artifact_id,
        "next": {{"artifact_get": f"/artifact/{{artifact_id}}"}},
        "artifact": artifact,
    }}

@app.get("/artifact/{artifact_id}")
def artifact_get(artifact_id: str):
    item = ARTIFACTS.get(artifact_id)
    if not item:
        raise HTTPException(status_code=404, detail="artifact not found or expired")
    return {{"ok": True, "artifact": item}}
"""

# Vesta family spec examples (YAML) aligned with your doc
VESTA_SAMPLE_YAML = """\
schema: aurion.vesta.family-spec@1
discipline: ARQ
family: Door_SingleFlush
ifc:
  entity: IfcDoor
  type_entity: IfcDoorType
  psets:
    Pset_DoorCommon:
      IsExternal: true
      FireRating: "EI30"
params:
  width_mm: 800
  height_mm: 2100
  leaf_thickness_mm: 35
  frame_thickness_mm: 90
geometry:
  generator: geometry_nodes
  node_group: "GN_DoorParametric"
lod:
  target_faces_max: 5000
export:
  ifc_spf: false
  ifcjson: false
  glb: true
qa:
  ids:
    - "ids/ARQ_doors_min.ids"
"""

# Blender headless script: create cube and export GLB (preview)
BLENDER_PREVIEW_PY = r"""\
import bpy
import os

out_path = os.environ.get("AURION_OUT_GLB", "")
if not out_path:
    raise SystemExit("Missing env AURION_OUT_GLB")

# clean
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# cube
bpy.ops.mesh.primitive_cube_add(size=2, enter_editmode=False, align='WORLD', location=(0,0,0))

# export GLB
os.makedirs(os.path.dirname(out_path), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=out_path, export_format='GLB')
print("Exported:", out_path)
"""

# Batch runner: reads specs and produces out/vesta/<family>/preview.glb by calling Blender
VESTA_BATCH_RUNNER_PY = r"""\
from __future__ import annotations
import os, sys, json, subprocess
from pathlib import Path

try:
    import yaml  # pyyaml
except Exception:
    yaml = None

OK, WARN, ERR = "[OK]", "[WARN]", "[ERR]"

def die(msg: str, code: int = 2):
    print(f"{ERR} {msg}")
    raise SystemExit(code)

def load_spec(p: Path) -> dict:
    if p.suffix.lower() in (".yaml", ".yml"):
        if yaml is None:
            die("pyyaml not installed. Install: pip install pyyaml")
        return yaml.safe_load(p.read_text(encoding="utf-8"))
    return json.loads(p.read_text(encoding="utf-8"))

def main():
    root = Path(__file__).resolve().parents[3]  # engines/vesta/batch/run_batch.py -> root
    specs_dir = root / "engines" / "vesta" / "specs"
    out_dir = root / "out" / "vesta"
    blender = os.environ.get("BLENDER_EXE", "")
    blender_py = root / "tools" / "blender" / "aurion_blender_preview_export.py"

    if not blender:
        die("BLENDER_EXE not set (e.g. set BLENDER_EXE=C:\\aurion\\blender\\4.5.6\\blender.exe)")
    if not Path(blender).exists():
        die(f"blender.exe not found: {blender}")
    if not blender_py.exists():
        die(f"missing blender script: {blender_py}")
    if not specs_dir.exists():
        die(f"missing specs dir: {specs_dir}")

    specs = sorted([p for p in specs_dir.rglob("*") if p.suffix.lower() in (".yaml",".yml",".json")])
    if not specs:
        die(f"no specs found in: {specs_dir}")

    print(f"{OK} Specs: {len(specs)}")
    for sp in specs:
        spec = load_spec(sp)
        fam = (spec.get("family") or sp.stem).strip()
        fam_id = "".join([c if c.isalnum() or c in "-_" else "_" for c in fam])
        fam_out = out_dir / fam_id
        fam_out.mkdir(parents=True, exist_ok=True)

        out_glb = fam_out / "preview.glb"
        env = dict(os.environ)
        env["AURION_OUT_GLB"] = str(out_glb)

        cmd = [blender, "-b", "--python", str(blender_py)]
        print(f"{OK} Blender -> {out_glb}")
        p = subprocess.run(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        print(p.stdout.strip())
        if p.returncode != 0:
            print(f"{WARN} Blender failed for {sp} (code={p.returncode})")

    print(f"{OK} Done. Output: {out_dir}")

if __name__ == "__main__":
    main()
"""

# Saturno ETL skeleton (monthly updates)
SATURNO_ETL_README = """\
# Saturno (SINAPI) - ETL mensal

Objetivo:
- Ingerir planilhas SINAPI (XLSX), normalizar e versionar por mês
- Gerar SQLite e exports JSON-safe para consumo do Backend/Minerva
- Permitir atualização mensal (novo "snapshot") e rebuild de índices

Diretórios:
- sinapi/monthly/YYYY-MM/         -> entrada bruta (planilhas/pdf/refs)
- sinapi/processed/YYYY-MM/       -> saída normalizada (parquet/json/sqlite)
- sinapi/diffs/YYYY-MM__prev/     -> diffs e relatórios (opcional)
- etl/                            -> scripts de extração/normalização

Requisitos:
- openpyxl, pandas, numpy
- (futuro) validação com regras e integrações com Minerva RAG

Próximo passo:
- plugar extração real conforme layout das planilhas SINAPI que você usa localmente.
"""

SATURNO_ETL_SCRIPT = r"""\
from __future__ import annotations
import argparse, json
from pathlib import Path
from datetime import datetime

# Dependências esperadas no env aurion-intel:
# pandas, openpyxl, numpy

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True, help="Root do repo aurion_bim")
    ap.add_argument("--month", required=True, help="YYYY-MM (ex: 2026-01)")
    ap.add_argument("--sinapi-in", default="", help="Opcional: caminho para pasta de entrada (override)")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    month = args.month.strip()

    sinapi_month = root / "engines" / "saturno" / "sinapi" / "monthly" / month
    processed = root / "engines" / "saturno" / "sinapi" / "processed" / month
    reports = root / "out" / "saturno" / month
    processed.mkdir(parents=True, exist_ok=True)
    reports.mkdir(parents=True, exist_ok=True)

    if args.sinapi_in:
        sinapi_month = Path(args.sinapi_in).resolve()

    # Aqui é propositalmente “só o esqueleto”:
    # você vai apontar para os XLSX reais e implementar os extractors por aba/layout.
    report = {
        "ts": datetime.now().isoformat(),
        "month": month,
        "sinapi_in": str(sinapi_month),
        "processed_out": str(processed),
        "status": "stub",
        "notes": [
            "Implementar extractors de XLSX (openpyxl/pandas) por layout SINAPI.",
            "Gerar SQLite + JSON-safe exports.",
            "Versionar por mês e registrar contagens.",
        ],
    }

    (reports / "etl_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("OK:", reports / "etl_report.json")

if __name__ == "__main__":
    main()
"""

# Minerva training/RAG skeleton (Intel stack oriented)
MINERVA_TRAINING_README = """\
# Minerva - RAG + Treino (skeleton)

Diretriz:
- Minerva é motor técnico (RAG modular) e NÃO "chatbot genérico"
- Treino profundo deve ser controlado (LoRA/QLoRA) e reprodutível
- Integração obrigatória com stack Intel (Windows): OpenVINO, IPEX, oneAPI quando aplicável

Ferramentas (open-source) previstas:
- PyTorch, Hugging Face Transformers, PEFT (LoRA/QLoRA), bitsandbytes (4/8-bit)
- Datasets (HF), ONNX, OpenVINO
- FAISS (RAG local) e/ou SQLite vetorial (fase inicial)

Pastas:
- rag/                -> índices, chunks, embeddings (FAISS/SQLite)
- models/             -> modelos exportados (ONNX/OpenVINO IR)
- training/           -> scripts de fine-tuning/LoRA e configs
"""

# CMD helper: one click to load oneAPI (if installed) + activate conda env (aurion-intel)
OPEN_INTEL_CMD = r"""@echo off
setlocal enabledelayedexpansion

REM Aurion BIM - one click Intel DevTools + env activation
REM 1) tenta carregar oneAPI setvars (se existir)
REM 2) ativa o conda env aurion-intel (se conda existir)
REM 3) deixa um CMD aberto já pronto

set "ROOT=%~dp0.."
for %%I in ("%ROOT%") do set "ROOT=%%~fI"

echo [INFO] ROOT=%ROOT%

set "SETVARS=C:\Program Files (x86)\Intel\oneAPI\setvars.bat"
if exist "%SETVARS%" (
  echo [OK] Calling oneAPI setvars...
  call "%SETVARS%" >nul 2>&1
) else (
  echo [WARN] oneAPI setvars.bat not found: %SETVARS%
)

REM conda activate (best effort)
set "CONDA_EXE=%UserProfile%\Miniforge3\Scripts\conda.exe"
if exist "%CONDA_EXE%" (
  call "%CONDA_EXE%" activate aurion-intel >nul 2>&1
  if errorlevel 1 (
    echo [WARN] Could not auto-activate env. Try manually:
    echo        "%CONDA_EXE%" activate aurion-intel
  ) else (
    echo [OK] Env active: aurion-intel
  )
) else (
  echo [WARN] conda.exe not found at: %CONDA_EXE%
)

echo.
echo [INFO] Sanity:
where python
python -c "import sys; print('python:', sys.version)"
python -c "import openvino; print('openvino:', openvino.__version__)" 2>nul
echo.
cmd
"""

# simple run scripts
RUN_ENGINE_CMD = r"""@echo off
setlocal
set "PORT=%1"
set "APP=%2"
if "%PORT%"=="" goto usage
if "%APP%"=="" goto usage
echo [INFO] Starting %APP% on port %PORT%
python -m uvicorn %APP% --host 127.0.0.1 --port %PORT%
exit /b 0
:usage
echo Usage: run_engine.cmd 7011 engines.vesta.app:app
exit /b 2
"""

# ===== generation =====

def ensure_base_dirs(L: Layout) -> None:
    for p in [L.apps, L.engines, L.tools, L.out, L.docs, L.shared]:
        ensure_dir(p)

def ensure_requirements_files(L: Layout) -> None:
    # Only create if missing to avoid overwriting your already working repo
    if not exists_file(L.backend_orchestrator / "requirements.txt"):
        write_text(L.backend_orchestrator / "requirements.txt", BACKEND_REQS)
    if not exists_file(L.frontend / "requirements.txt"):
        write_text(L.frontend / "requirements.txt", FRONTEND_REQS)
    # engines
    for eng in [L.vesta, L.saturno, L.topos]:
        if not exists_file(eng / "requirements.txt"):
            write_text(eng / "requirements.txt", ENGINE_REQS)
    if not exists_file(L.minerva / "requirements.txt"):
        write_text(L.minerva / "requirements.txt", ENGINE_REQS)

def ensure_engine_apps(L: Layout, force: bool) -> None:
    # Vesta
    vesta_app = L.vesta / "app.py"
    if force or not exists_file(vesta_app):
        write_text(
            vesta_app,
            ENGINE_APP_PY.format(
                title="Aurion BIM - Vesta",
                service_id="vesta",
                job_kinds=json.dumps(["revit_like_mvp", "family_batch", "noop"]),
            ),
        )
    # Saturno
    sat_app = L.saturno / "app.py"
    if force or not exists_file(sat_app):
        write_text(
            sat_app,
            ENGINE_APP_PY.format(
                title="Aurion BIM - Saturno",
                service_id="saturno",
                job_kinds=json.dumps(["sinapi_rules_mvp", "sinapi_etl_month", "noop"]),
            ),
        )
    # Topos
    top_app = L.topos / "app.py"
    if force or not exists_file(top_app):
        write_text(
            top_app,
            ENGINE_APP_PY.format(
                title="Aurion BIM - Topos",
                service_id="topos",
                job_kinds=json.dumps(["topos_mvp", "noop"]),
            ),
        )
    # Minerva
    min_app = L.minerva / "app.py"
    if force or not exists_file(min_app):
        write_text(min_app, MINERVA_APP_PY)

def ensure_registry(L: Layout, ports: Dict[str, int], force: bool) -> None:
    reg = {
        "version": "aurion.registry@1",
        "generated_at": now_iso(),
        "entries": [
            {
                "id": "engine-vesta",
                "kind": "engine",
                "base_url": f"http://127.0.0.1:{ports['vesta']}",
                "routes": {"health": "/health", "capabilities": "/capabilities", "jobs_submit": "/jobs/submit"},
            },
            {
                "id": "engine-saturno",
                "kind": "engine",
                "base_url": f"http://127.0.0.1:{ports['saturno']}",
                "routes": {"health": "/health", "capabilities": "/capabilities", "jobs_submit": "/jobs/submit"},
            },
            {
                "id": "engine-topos",
                "kind": "engine",
                "base_url": f"http://127.0.0.1:{ports['topos']}",
                "routes": {"health": "/health", "capabilities": "/capabilities", "jobs_submit": "/jobs/submit"},
            },
            {
                "id": "minerva",
                "kind": "orchestrator",
                "base_url": f"http://127.0.0.1:{ports['minerva']}",
                "routes": {"health": "/health", "capabilities": "/capabilities", "registry": "/registry", "ifc_central": "/ifc/central"},
            },
        ],
    }
    if force or not exists_file(L.registry):
        write_json(L.registry, reg)

def ensure_vesta_batch(L: Layout, force: bool) -> None:
    ensure_dir(L.vesta_specs / "ARQ")
    ensure_dir(L.vesta_batch)

    spec1 = L.vesta_specs / "ARQ" / "Door_SingleFlush.yaml"
    if force or not exists_file(spec1):
        write_text(spec1, VESTA_SAMPLE_YAML)

    # blender tooling scripts
    ensure_dir(L.blender_dir)
    blender_preview = L.blender_dir / "aurion_blender_preview_export.py"
    if force or not exists_file(blender_preview):
        write_text(blender_preview, BLENDER_PREVIEW_PY)

    batch_runner = L.vesta_batch / "run_batch.py"
    if force or not exists_file(batch_runner):
        write_text(batch_runner, VESTA_BATCH_RUNNER_PY)

    # docs for Vesta batch
    readme = L.vesta / "BATCH_README.md"
    if force or not exists_file(readme):
        write_text(
            readme,
            "# Vesta - Geração em lote\n\n"
            "Use `engines/vesta/batch/run_batch.py` para ler specs em `engines/vesta/specs/**` "
            "e gerar `out/vesta/<family>/preview.glb` via Blender headless.\n\n"
            "Requer `BLENDER_EXE` apontando para o blender.exe.\n"
        )

def ensure_saturno_etl(L: Layout, force: bool) -> None:
    ensure_dir(L.saturno_monthly)
    ensure_dir(L.saturno_sinapi / "processed")
    ensure_dir(L.saturno_sinapi / "diffs")
    ensure_dir(L.saturno_etl)

    if force or not exists_file(L.saturno / "ETL_README.md"):
        write_text(L.saturno / "ETL_README.md", SATURNO_ETL_README)

    etl_script = L.saturno_etl / "run_sinapi_month.py"
    if force or not exists_file(etl_script):
        write_text(etl_script, SATURNO_ETL_SCRIPT)

def ensure_minerva_skeleton(L: Layout, force: bool) -> None:
    ensure_dir(L.minerva_rag)
    ensure_dir(L.minerva_models)
    ensure_dir(L.minerva_training)

    if force or not exists_file(L.minerva / "TRAINING_README.md"):
        write_text(L.minerva / "TRAINING_README.md", MINERVA_TRAINING_README)

    # placeholder config
    cfg = L.minerva_training / "training_config.example.json"
    if force or not exists_file(cfg):
        write_json(cfg, {
            "schema": "aurion.minerva.training@1",
            "notes": "Exemplo. Use LoRA/QLoRA + RAG modular. Export para ONNX/OpenVINO quando aplicável.",
            "stack": ["pytorch", "transformers", "peft", "openvino", "ipex"],
            "data": {"datasets": [], "sinapi_snapshots": [], "bim_specs": []}
        })

def ensure_cmd_helpers(L: Layout, force: bool) -> None:
    ensure_dir(L.intel_dir)
    open_intel = L.intel_dir / "open_intel_openvino_env.cmd"
    if force or not exists_file(open_intel):
        write_text(open_intel, OPEN_INTEL_CMD)

    run_engine = L.tools / "run_engine.cmd"
    if force or not exists_file(run_engine):
        write_text(run_engine, RUN_ENGINE_CMD)

    # convenience scripts at repo root
    run_all = L.root / "run_all_local.cmd"
    if force or not exists_file(run_all):
        txt = f"""@echo off
setlocal

REM Aurion BIM - Run local stack
REM Requires: env active (aurion-intel), python deps installed.

call tools\\run_engine.cmd {DEFAULT_PORTS['vesta']} engines.vesta.app:app
"""
        # We won't chain multiple uvicorn in same cmd here; instead we generate separate commands for user clarity.
        write_text(run_all, txt)

def ensure_python_packages_hint(L: Layout, force: bool) -> None:
    # A tiny "sanity" script to print versions (useful for /out logging)
    p = L.tools / "sanity_check_env.py"
    if force or not exists_file(p):
        write_text(
            p,
            r"""import os, shutil, sys
print("Python:", sys.version)
print("Cores:", os.cpu_count())
try:
    import openvino
    print("OpenVINO:", openvino.__version__)
except Exception as e:
    print("OpenVINO: not available -", e)
print("VTune:", shutil.which("vtune") or "NOT FOUND")
print("Advisor:", shutil.which("advisor") or "NOT FOUND")
print("Blender:", os.environ.get("BLENDER_EXE","(not set)"))
""",
        )

def print_paths(L: Layout) -> None:
    def p(name: str, path: Path) -> str:
        return f"- {name}: {path}"
    print("\n" + "=" * 80)
    print("AURION BIM - PATHS (LOCAL)")
    print("=" * 80)
    print(p("ROOT", L.root))
    print(p("APPS", L.apps))
    print(p("  backend_orchestrator", L.backend_orchestrator))
    print(p("  frontend", L.frontend))
    print(p("ENGINES", L.engines))
    print(p("  vesta", L.vesta))
    print(p("    vesta_specs", L.vesta_specs))
    print(p("    vesta_batch", L.vesta_batch))
    print(p("  saturno", L.saturno))
    print(p("    sinapi_monthly", L.saturno_monthly))
    print(p("    etl", L.saturno_etl))
    print(p("  minerva", L.minerva))
    print(p("    rag", L.minerva_rag))
    print(p("    training", L.minerva_training))
    print(p("  topos", L.topos))
    print(p("SHARED", L.shared))
    print(p("  registry.json", L.registry))
    print(p("TOOLS", L.tools))
    print(p("  blender", L.blender_dir))
    print(p("  intel", L.intel_dir))
    print(p("OUT", L.out))
    print("=" * 80 + "\n")

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True, help=r"Root do projeto (ex: C:\...\aurion_bim)")
    ap.add_argument("--force", action="store_true", help="Sobrescreve arquivos gerados (não mexe em requirements existentes se já estão OK)")
    ap.add_argument("--blender", default="", help=r"Opcional: caminho blender.exe (ex: C:\aurion\blender\4.5.6\blender.exe)")
    ap.add_argument("--ports", default="", help="Opcional JSON: override portas, ex: {\"minerva\":7000,\"vesta\":7011,\"saturno\":7012,\"topos\":7013}")
    args = ap.parse_args()

    root = Path(args.root)
    if not root.exists():
        die(f"Root não existe: {root}")

    L = layout(root)
    force = bool(args.force)

    ports = dict(DEFAULT_PORTS)
    if args.ports.strip():
        try:
            ports.update(json.loads(args.ports))
        except Exception as e:
            die(f"--ports inválido: {e}")

    # Generate
    ensure_base_dirs(L)
    ensure_requirements_files(L)
    ensure_engine_apps(L, force=force)
    ensure_registry(L, ports=ports, force=force)
    ensure_vesta_batch(L, force=force)
    ensure_saturno_etl(L, force=force)
    ensure_minerva_skeleton(L, force=force)
    ensure_cmd_helpers(L, force=force)
    ensure_python_packages_hint(L, force=force)

    # Optional: write a local .env template (do not store tokens)
    env_template = L.root / ".env.example"
    if force or not exists_file(env_template):
        write_text(env_template, "HF_TOKEN=\nSINAPI_DIR=\nBLENDER_EXE=\n")

    # Optional: set blender env var helper
    if args.blender.strip():
        blender_path = Path(args.blender.strip())
        if blender_path.exists():
            # write a helper cmd to set BLENDER_EXE permanently for current terminal
            helper = L.tools / "blender" / "set_blender_env.cmd"
            write_text(helper, f'@echo off\r\nset "BLENDER_EXE={blender_path}"\r\necho BLENDER_EXE=%BLENDER_EXE%\r\n')
        else:
            print(f"{WARN} --blender fornecido mas não encontrado: {blender_path}")

    print(f"{OK} Geração/normalização concluída: {L.root}")
    print_paths(L)

    print("Próximos comandos (CMD) sugeridos:")
    print(f'  1) (Um clique) Intel+OpenVINO + ativa env:')
    print(f'     {L.tools / "intel" / "open_intel_openvino_env.cmd"}')
    print("")
    print("  2) Rodar sanity check:")
    print(f'     python {L.tools / "sanity_check_env.py"}')
    print("")
    print("  3) Rodar batch Vesta (gera GLB preview via Blender headless):")
    print(r'     set "BLENDER_EXE=C:\aurion\blender\4.5.6\blender.exe"')
    print(f'     python {L.vesta_batch / "run_batch.py"}')
    print("")
    print("  4) Rodar ETL Saturno (stub mensal):")
    print(f'     python {L.saturno_etl / "run_sinapi_month.py"} --root "{L.root}" --month 2026-01')
    print("")
    print("  5) Subir serviços (em terminais separados):")
    print(f'     python -m uvicorn engines.vesta.app:app --host 127.0.0.1 --port {ports["vesta"]}')
    print(f'     python -m uvicorn engines.saturno.app:app --host 127.0.0.1 --port {ports["saturno"]}')
    print(f'     python -m uvicorn engines.topos.app:app --host 127.0.0.1 --port {ports["topos"]}')
    print(f'     python -m uvicorn engines.minerva.app:app --host 127.0.0.1 --port {ports["minerva"]}')

if __name__ == "__main__":
    main()
