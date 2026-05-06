# aurion_vesta_revitlike.py
"""
VESTA REVIT-LIKE – Gera API, Jobs, Frontend Gradio e estrutura de families
Gera:
 - engines/vesta/app.py (FastAPI)
 - engines/vesta/families.py
 - engines/vesta/jobs.py
 - tools/blender/aurion_blender_parametric.py
 - apps/frontend/app.py (Gradio com painéis)
 - smoke_tests/test_vesta.py
 - Shared registry.json
 - Pasta engines/vesta/specs com templates YAML de families
"""

import os
import sys
from pathlib import Path
import json

ROOT = Path(__file__).parent.resolve()
ENG_VESTA = ROOT / "engines" / "vesta"
TOOLS_BLEND = ROOT / "tools" / "blender"
APPS_FRONT = ROOT / "apps" / "frontend"
SMOKE = ROOT / "smoke_tests"
SHARED = ROOT / "shared"

def ensure_dir(p: Path):
    p.mkdir(parents=True, exist_ok=True)

def write(p: Path, content: str):
    ensure_dir(p.parent)
    p.write_text(content, encoding="utf-8")

def write_json(p: Path, obj: dict):
    write(p, json.dumps(obj, indent=2, ensure_ascii=False))

# 1) Vesta API – main
app_py = r'''
from fastapi import FastAPI
from .families import router as families_router
from .jobs import router as jobs_router

app = FastAPI(title="Vesta BIM Engine (Revit-like)", version="2.0")
app.include_router(families_router, prefix="/families", tags=["families"])
app.include_router(jobs_router, prefix="/jobs", tags=["jobs"])
'''

# 2) CRUD families
families_py = r'''
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from pathlib import Path
import yaml

router = APIRouter()
SPEC_DIR = Path("engines/vesta/specs")
SPEC_DIR.mkdir(parents=True, exist_ok=True)

class FamilySpec(BaseModel):
    id: str
    family: str
    params: dict
    sinapi_code: str = None

def load_yaml(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))

@router.get("/")
def list_families():
    return [{"id": f.stem, **load_yaml(f)} for f in SPEC_DIR.glob("*.yaml")]

@router.get("/{id}")
def get_family(id: str):
    p = SPEC_DIR / f"{id}.yaml"
    if not p.exists(): raise HTTPException(404, "Not found")
    return load_yaml(p)

@router.post("/")
def create_family(spec: FamilySpec):
    p = SPEC_DIR / f"{spec.id}.yaml"
    if p.exists(): raise HTTPException(400, "Already exists")
    p.write_text(yaml.safe_dump(spec.dict(), sort_keys=False), encoding="utf-8")
    return {"ok": True, "id": spec.id}

@router.put("/{id}")
def update_family(id: str, spec: FamilySpec):
    p = SPEC_DIR / f"{id}.yaml"
    if not p.exists(): raise HTTPException(404, "Not found")
    p.write_text(yaml.safe_dump(spec.dict(), sort_keys=False), encoding="utf-8")
    return {"ok": True}

@router.delete("/{id}")
def delete_family(id: str):
    p = SPEC_DIR / f"{id}.yaml"
    if p.exists(): p.unlink()
    return {"ok": True}
'''

# 3) Async jobs
jobs_py = r'''
from fastapi import APIRouter, HTTPException
from uuid import uuid4
from pathlib import Path
import threading, subprocess, os, json

router = APIRouter()
OUT_ROOT = Path("out/vesta")
OUT_ROOT.mkdir(parents=True, exist_ok=True)
jobs = {}

@router.post("/submit")
def submit(spec: dict):
    job_id = str(uuid4())
    job_dir = OUT_ROOT / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    jobs[job_id] = {"status": "queued", "spec": spec, "preview": None}

    # Save spec for worker
    path = job_dir / "spec.json"
    path.write_text(json.dumps(spec, indent=2), encoding="utf-8")

    def worker():
        jobs[job_id]["status"] = "running"
        blender = os.environ.get("BLENDER_EXE")
        cmd = [blender, "-b", "--python", str(Path("tools/blender/aurion_blender_parametric.py"))]
        p = subprocess.run(cmd, env=os.environ)
        if p.returncode == 0:
            jobs[job_id]["status"] = "done"
            jobs[job_id]["preview"] = str(job_dir / "preview.glb")
        else:
            jobs[job_id]["status"] = "error"

    threading.Thread(target=worker).start()
    return {"job_id": job_id}

@router.get("/{id}")
def get_job(id: str):
    if id not in jobs: raise HTTPException(404, "Job not found")
    return jobs[id]
'''

# 4) Blender parametric script
blender_script = r'''
import bpy, json, os
from pathlib import Path

spec_path = os.environ.get("AURION_SPEC_PATH")
out_glb = os.environ.get("AURION_OUT_GLB")

spec = {}
if spec_path and Path(spec_path).exists():
    spec = json.loads(Path(spec_path).read_text(encoding="utf-8"))
params = spec.get("params", {})

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def make_door():
    w = params.get("width_mm", 900)/1000
    h = params.get("height_mm", 2100)/1000
    bpy.ops.mesh.primitive_cube_add(location=(0,0,h/2))
    ob = bpy.context.active_object
    ob.scale = (w/2, 0.05, h/2)

reset()
make_door()
Path(out_glb).parent.mkdir(parents=True, exist_ok=True)
bpy.ops.export_scene.gltf(filepath=out_glb, export_format="GLB")
print("exported", out_glb)
'''

# 5) Frontend Gradio
frontend_app = r'''
import gradio as gr, requests

VESTA_URL = "{{AURION_ORCH_URL}}"

def list_fams():
    return requests.get(VESTA_URL + "/families").json()

def submit(family, width, height, sinapi):
    params = {"width_mm": width, "height_mm": height}
    payload = {"id": family, "family": family, "params": params, "sinapi_code": sinapi}
    r = requests.post(VESTA_URL + "/jobs/submit", json=payload)
    if "job_id" in r.json():
        job = r.json()["job_id"]
        return f"Job enviado: {job}"
    return r.text

with gr.Blocks() as app:
    gr.Markdown("# Vesta BIM Revit-like")
    fams = gr.Dropdown(list_fams(), label="Família")
    width = gr.Number(label="Largura (mm)", value=900)
    height = gr.Number(label="Altura (mm)", value=2100)
    sinapi = gr.Text(label="Código SINAPI")
    btn = gr.Button("Enviar Job")
    out = gr.Textbox()
    btn.click(submit, [fams, width, height, sinapi], out)

app.launch()
'''

# 6) Smoke test
smoke_test = r'''
import requests
BASE="{{AURION_ORCH_URL}}"
print("List families:", requests.get(BASE+"/families").json())
'''

# Write all
ensure_dir(ENG_VESTA)
write(ENG_VESTA / "app.py", app_py)
write(ENG_VESTA / "families.py", families_py)
write(ENG_VESTA / "jobs.py", jobs_py)

ensure_dir(TOOLS_BLEND)
write(TOOLS_BLEND / "aurion_blender_parametric.py", blender_script)

ensure_dir(APPS_FRONT)
write(APPS_FRONT / "app.py", frontend_app)

ensure_dir(SMOKE)
write(SMOKE / "test_vesta.py", smoke_test)

ensure_dir(SHARED)
write_json(SHARED / "registry.json", {"version":"aurion.registry@1","entries":[]})

print("✔ Vesta Revit-like gerado com sucesso!")
print("Execute:\n 1) '" + str(ENG_VESTA / "app.py") + "' via uvicorn;\n 2) Se desejar frontend:\n     python apps/frontend/app.py\n")