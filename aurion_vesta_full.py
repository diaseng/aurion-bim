# aurion_vesta_full.py
"""
Script para criar/atualizar o módulo Vesta completo e integrá-lo ao frontend.
- Gera diretórios e requisitos.
- Cria API FastAPI com contratos /health, /capabilities e /jobs/submit.
- Adiciona specs de portas, janelas e paredes com parâmetros.
- Cria scripts de geração Blender (GLB) e IFC.
- Cria página Gradio no frontend para enviar specs e mostrar prévia GLB.
- Prepara campo sinapi_code para futura consulta ao Saturno.
"""

from __future__ import annotations
import json, os, shutil, subprocess, sys, time
from pathlib import Path
from typing import Dict, Any

ROOT = Path(__file__).resolve().parent
ENG_VESTA = ROOT / "engines" / "vesta"
APPS_FRONT = ROOT / "apps" / "frontend"
TOOLS_BLEND = ROOT / "tools" / "blender"
OUT_VESTA = ROOT / "out" / "vesta"
SHARED = ROOT / "shared"

def ensure_dir(p: Path): p.mkdir(parents=True, exist_ok=True)
def write(p: Path, s: str): ensure_dir(p.parent); p.write_text(s, encoding="utf-8")
def write_json(p: Path, obj: Any): write(p, json.dumps(obj, ensure_ascii=False, indent=2))

def gen_engine_vesta():
    ensure_dir(ENG_VESTA)
    # requirements
    req = "fastapi\nuvicorn[standard]\npydantic\nrequests\npyyaml\nifcopenshell\n"
    write(ENG_VESTA / "requirements.txt", req)
    # app.py com contratos básicos e submit de jobs
    app_py = f'''
from __future__ import annotations
import os, json, uuid, subprocess, sys, time
from pathlib import Path
from typing import Dict, Any
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "out" / "vesta"
BLENDER = os.environ.get("BLENDER_EXE", "")
BLENDER_PY = ROOT / "tools" / "blender" / "aurion_blender_parametric.py"
IFC_WORKER = ROOT / "tools" / "blender" / "aurion_ifc_worker.py"

app = FastAPI(title="Vesta Engine", version="1.0")

class Submit(BaseModel):
    family_id: str
    params: Dict[str, Any]
    sinapi_code: str | None = None

@app.get("/health")
def health():
    return {{"ok": True, "service": "vesta", "ts": time.time()}}

@app.get("/capabilities")
def capabilities():
    return {{"service": "vesta", "families": list_available_families()}}

def list_available_families():
    specs_dir = ROOT / "engines" / "vesta" / "specs"
    fams = []
    for f in specs_dir.rglob("*"):
        if f.suffix.lower() in (".yaml", ".yml"):
            fams.append(f.stem)
    return fams

@app.post("/jobs/submit")
async def submit_job(req: Submit):
    job_id = str(uuid.uuid4())
    out_job = OUT_DIR / req.family_id / job_id
    out_job.mkdir(parents=True, exist_ok=True)
    # salvando spec JSON com params e sinapi code
    spec_json = {{
        "family": req.family_id,
        "id": req.family_id,
        "params": req.params,
        "sinapi_code": req.sinapi_code
    }}
    spec_path = out_job / "_spec.json"
    spec_path.write_text(json.dumps(spec_json, indent=2), encoding="utf-8")
    # executar Blender paramétrico
    env = os.environ.copy()
    env["AURION_SPEC_PATH"] = str(spec_path)
    env["AURION_OUT_GLB"] = str(out_job / "preview.glb")
    # placeholder: você pode substituir este comando por ifcopenshell worker para gerar IFC
    proc = subprocess.run([BLENDER, "-b", "--python", str(BLENDER_PY)], env=env, capture_output=True, text=True)
    (out_job / "blender.log.txt").write_text(proc.stdout + proc.stderr, encoding="utf-8")
    if proc.returncode != 0:
        raise HTTPException(status_code=500, detail="Erro ao executar Blender; veja blender.log.txt")
    return {{"ok": True, "job_id": job_id, "preview_glb": str(out_job / "preview.glb")}}
'''
    write(ENG_VESTA / "app.py", app_py)

    # specs de exemplo (YAML) — porta, janela, parede, com sinapi_code
    specs_dir = ENG_VESTA / "specs"
    ensure_dir(specs_dir)
    write(specs_dir / "Door_Single.yaml",
'''family: Door_Single
id: Door_Single
params:
  width_mm: 900
  height_mm: 2100
  leaf_thickness_mm: 35
  frame_thickness_mm: 90
sinapi_code: 12345.67
ifc:
  entity: IfcDoor
  type_entity: IfcDoorType
  psets:
    Pset_DoorCommon:
      IsExternal: true
      FireRating: "EI30"
''')
    write(specs_dir / "Window_Simple.yaml",
'''family: Window_Simple
id: Window_Simple
params:
  width_mm: 1200
  height_mm: 1300
  thickness_mm: 100
sinapi_code: 23456.78
ifc:
  entity: IfcWindow
  type_entity: IfcWindowType
  psets:
    Pset_WindowCommon:
      GlazingType: "SinglePanel"
''')
    write(specs_dir / "Wall_Generic.yaml",
'''family: Wall_Generic
id: Wall_Generic
params:
  length_mm: 4000
  height_mm: 2800
  thickness_mm: 150
sinapi_code: 34567.89
ifc:
  entity: IfcWall
  type_entity: IfcWallType
  psets:
    Pset_WallCommon:
      IsExternal: false
''')

def gen_blender_scripts():
    ensure_dir(TOOLS_BLEND)
    # Script paramétrico para Blender (gera GLB com porta, janela ou parede genérica)
    parametric = r"""
import bpy, json, os, math
from pathlib import Path

spec = os.environ.get("AURION_SPEC_PATH", "")
out_glb = os.environ.get("AURION_OUT_GLB", "")
params = {}
if spec and Path(spec).exists():
    params = json.loads(Path(spec).read_text(encoding="utf-8")).get("params", {{}})

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def create_door():
    w = params.get("width_mm", 900)/1000
    h = params.get("height_mm", 2100)/1000
    leaf_t = params.get("leaf_thickness_mm", 35)/1000
    frame_t = params.get("frame_thickness_mm", 90)/1000
    # door leaf
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0,0,h/2))
    leaf = bpy.context.active_object
    leaf.scale = (w/2, leaf_t/2, h/2)
    # frame
    sw = frame_t; st = frame_t
    # left
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-(w/2 - sw/2), 0, h/2))
    left = bpy.context.active_object; left.scale = (sw/2, st/2, h/2)
    # right
    bpy.ops.mesh.primitive_cube_add(size=1, location=((w/2 - sw/2), 0, h/2))
    right = bpy.context.active_object; right.scale = (sw/2, st/2, h/2)
    # top
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, h - sw/2))
    top = bpy.context.active_object; top.scale = (w/2, st/2, sw/2)

def create_window():
    w = params.get("width_mm", 1200)/1000
    h = params.get("height_mm", 1300)/1000
    t = params.get("thickness_mm", 100)/1000
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0,0,h/2))
    win = bpy.context.active_object
    win.scale = (w/2, t/2, h/2)

def create_wall():
    l = params.get("length_mm", 4000)/1000
    h = params.get("height_mm", 2800)/1000
    t = params.get("thickness_mm", 150)/1000
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0,0,h/2))
    wall = bpy.context.active_object
    wall.scale = (l/2, t/2, h/2)

reset()
# detectar tipo pela presença de campos
if "leaf_thickness_mm" in params:
    create_door()
elif "thickness_mm" in params and "height_mm" in params and "length_mm" in params:
    create_wall()
else:
    create_window()

# exportar
Path(out_glb).parent.mkdir(parents=True, exist_ok=True)
bpy.ops.export_scene.gltf(filepath=out_glb, export_format='GLB')
print("Exportado:", out_glb)
"""
    write(TOOLS_BLEND / "aurion_blender_parametric.py", parametric)

    # Worker IFC mínimo usando ifcopenshell (placeholder)
    ifc_worker = r"""
from __future__ import annotations
import json, sys
from pathlib import Path
from ifcopenshell import file as ifc_file
import ifcopenshell.api

def run(spec_json: str, out_ifc: str, out_json: str):
    spec = json.loads(Path(spec_json).read_text(encoding="utf-8"))
    fam = spec.get("family") or spec.get("id")
    f = ifc_file(schema="IFC4")
    project = ifcopenshell.api.run("root.create_entity", f, ifc_class="IfcProject", name=fam)
    site = ifcopenshell.api.run("root.create_entity", f, ifc_class="IfcSite")
    building = ifcopenshell.api.run("root.create_entity", f, ifc_class="IfcBuilding")
    storey = ifcopenshell.api.run("root.create_entity", f, ifc_class="IfcBuildingStorey", name=fam)
    ifcopenshell.api.run("aggregate.assign_object", f, relating_object=project, product=site)
    ifcopenshell.api.run("aggregate.assign_object", f, relating_object=site, product=building)
    ifcopenshell.api.run("aggregate.assign_object", f, relating_object=building, product=storey)
    elem = ifcopenshell.api.run("root.create_entity", f, ifc_class=spec.get("ifc", {{}}).get("entity", "IfcBuildingElementProxy"), name=fam)
    ifcopenshell.api.run("spatial.assign_container", f, relating_structure=storey, product=elem)
    Path(out_ifc).parent.mkdir(parents=True, exist_ok=True)
    f.write(out_ifc)
    Path(out_json).parent.mkdir(parents=True, exist_ok=True)
    Path(out_json).write_text(json.dumps({{"note": "IFCJSON placeholder"}}, indent=2), encoding="utf-8")

if __name__ == "__main__":
    args = sys.argv[1:]
    spec, ifc_path, json_path = args[1], args[3], args[5]
    run(spec, ifc_path, json_path)
"""
    write(TOOLS_BLEND / "aurion_ifc_worker.py", ifc_worker)

def gen_frontend():
    ensure_dir(APPS_FRONT)
    write(APPS_FRONT / "requirements.txt", "gradio\nrequests\n")
    frontend_app = f'''
import os, requests, gradio as gr

# Endpoint do Vesta (ajuste se rodar em outra porta)
VESTA_URL = "{{AURION_ORCH_URL}}"

def list_families():
    try:
        r = requests.get(VESTA_URL + "/capabilities")
        return r.json().get("families", [])
    except Exception as e:
        return ["erro: " + str(e)]

def submit(family, width, height, length, thickness, sinapi):
    params = {{}}
    if "Door" in family:
        params = {{"width_mm": width, "height_mm": height, "leaf_thickness_mm": thickness, "frame_thickness_mm": thickness}}
    elif "Wall" in family:
        params = {{"length_mm": length, "height_mm": height, "thickness_mm": thickness}}
    else:
        params = {{"width_mm": width, "height_mm": height, "thickness_mm": thickness}}
    payload = {{"family_id": family, "params": params, "sinapi_code": sinapi}}
    try:
        r = requests.post(VESTA_URL + "/jobs/submit", json=payload)
        data = r.json()
        glb = data.get("preview_glb")
        return "Sucesso: " + glb
    except Exception as e:
        return "Erro: " + str(e)

with gr.Blocks(title="Vesta (Aurion BIM)") as demo:
    gr.Markdown("# Vesta – Geração de Famílias")
    fams = gr.Dropdown(choices=list_families(), label="Família")
    width = gr.Number(label="Largura (mm)", value=900)
    height = gr.Number(label="Altura (mm)", value=2100)
    length = gr.Number(label="Comprimento (mm)", value=4000)
    thickness = gr.Number(label="Espessura (mm)", value=90)
    sinapi = gr.Text(label="Código SINAPI (opcional)", value="")
    btn = gr.Button("Gerar")
    out = gr.Textbox(lines=2)

    btn.click(fn=submit, inputs=[fams, width, height, length, thickness, sinapi], outputs=out)

if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=7860)
'''
    write(APPS_FRONT / "app.py", frontend_app)

def gen_registry():
    ensure_dir(SHARED)
    if not (SHARED / "registry.json").exists():
        write_json(SHARED / "registry.json", {"version": "aurion.registry@1", "entries": []})

def main():
    gen_engine_vesta()
    gen_blender_scripts()
    gen_frontend()
    gen_registry()
    print("Módulo Vesta completo gerado. Execute o servidor com:")
    print("1) Ativar ambiente: call tools\\intel\\open_intel_openvino_env.cmd")
    print("2) Definir BLENDER_EXE e executar o Vesta:")
    print('     set "BLENDER_EXE=C:\\aurion\\blender\\4.5.6\\blender.exe"')
    print("     python -m uvicorn engines.vesta.app:app --host 0.0.0.0 --port 7011")
    print("3) Em outro terminal, iniciar o frontend:")
    print("     python apps\\frontend\\app.py")
    print("Depois acesse {{AURION_ORCH_URL}}")

if __name__ == "__main__":
    main()
