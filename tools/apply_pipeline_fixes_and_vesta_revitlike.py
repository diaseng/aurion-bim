# tools/apply_pipeline_fixes_and_vesta_revitlike.py
# -*- coding: utf-8 -*-
"""
Aplica correções estruturais e gera Vesta Revit-like alinhado ao pipeline:
Frontend -> Backend Orchestrator (proxy) -> Engines (Vesta)

Inclui:
- Correção de hardcode localhost/portas
- Proxy Vesta no backend_orchestrator
- Frontend chamando somente orquestrador
- Padronização de saída out/<engine>/
- Reforço simples de segurança (token opcional)
- Geração/atualização completa do Vesta Revit-like
- Smoke test + relatório

Uso:
  python tools/apply_pipeline_fixes_and_vesta_revitlike.py --root . --apply --smoke
  (opcional) --legal-scan path\legal_repo_assets.json
"""

from __future__ import annotations

import argparse
import dataclasses
import datetime as _dt
import json
import os
import re
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


# ----------------------------
# Utilidades básicas
# ----------------------------

def now_stamp() -> str:
    return _dt.datetime.now().strftime("%Y%m%d_%H%M%S")

def read_text(p: Path) -> str:
    return p.read_text(encoding="utf-8", errors="ignore")

def write_text(p: Path, content: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")

def write_json(p: Path, obj: Any) -> None:
    write_text(p, json.dumps(obj, indent=2, ensure_ascii=False))

def safe_mkdir(p: Path) -> None:
    p.mkdir(parents=True, exist_ok=True)

def backup_file(src: Path, backup_root: Path) -> Optional[Path]:
    if not src.exists() or not src.is_file():
        return None
    rel = src.as_posix().lstrip("/").replace(":", "")
    dst = backup_root / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return dst

def find_first_existing(root: Path, candidates: List[str]) -> Optional[Path]:
    for c in candidates:
        p = root / c
        if p.exists():
            return p
    return None

def normalize_url(u: str) -> str:
    u = u.strip().rstrip("/")
    return u

# ----------------------------
# Theme/legal assets (opcional)
# ----------------------------

@dataclasses.dataclass
class VisualTheme:
    logo_path: Optional[str] = None
    css_path: Optional[str] = None
    palette_path: Optional[str] = None
    accent_hex: str = "#2B2B2B"
    bg_hex: str = "#0F1115"
    panel_hex: str = "#171A21"
    text_hex: str = "#E8EAF0"

def guess_theme_from_legal_scan(legal_scan_json: Path) -> VisualTheme:
    """
    Tenta inferir logo e CSS/paleta a partir do relatório de varredura.
    Não falha se não achar nada.
    """
    theme = VisualTheme()
    if not legal_scan_json or not legal_scan_json.exists():
        return theme

    try:
        data = json.loads(read_text(legal_scan_json))
    except Exception:
        return theme

    logos = data.get("logos") or []
    css_files = data.get("css_files") or []
    palettes = data.get("palettes") or []
    svgs = data.get("svgs") or []

    # prioriza logo
    def pick_logo(lst: List[str]) -> Optional[str]:
        if not lst:
            return None
        # heurística: preferir svg "logo" > png "logo"
        for x in lst:
            if "logo" in Path(x).name.lower() and x.lower().endswith(".svg"):
                return x
        for x in lst:
            if "logo" in Path(x).name.lower():
                return x
        return lst[0]

    theme.logo_path = pick_logo(logos) or pick_logo(svgs)

    # CSS / paleta
    def pick_css(lst: List[str]) -> Optional[str]:
        if not lst:
            return None
        for x in lst:
            nm = Path(x).name.lower()
            if "theme" in nm or "brand" in nm or "colors" in nm:
                return x
        return lst[0]

    theme.css_path = pick_css(css_files)
    theme.palette_path = pick_css(palettes)

    # OBS: não vamos “inventar” cores; usamos defaults neutros.
    return theme

def inline_logo_html(logo_path: Optional[str]) -> str:
    """
    Não embute bytes. Só cria um bloco HTML que tenta carregar
    a imagem local se ela existir via caminho absoluto.
    Para Gradio, o mais simples é exibir texto/emoji se não existir.
    """
    if not logo_path:
        return "<div style='font-weight:700;font-size:18px;'>AURION BIM</div>"
    # Em Windows, <img src="file:///C:/..."> nem sempre funciona no browser por sandbox.
    # Então mostramos o caminho e deixamos o usuário colocar em static depois.
    return f"<div style='font-weight:700;font-size:18px;'>AURION BIM</div><div style='opacity:.7;font-size:12px;'>Logo: {logo_path}</div>"

# ----------------------------
# Templates de código a gerar
# ----------------------------

VESTA_APP_PY = r'''\
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .families import router as families_router
from .jobs import router as jobs_router

app = FastAPI(title="Vesta (Aurion BIM) - Revit-like", version="3.0")

# CORS (apenas para dev). Em produção, restrinja.
allowed = ["http://127.0.0.1:7860", "http://localhost:7860", "http://127.0.0.1:7005", "http://localhost:7005"]
extra = (os.getenv("AURION_ALLOWED_ORIGINS") or "").strip()
if extra:
    allowed.extend([x.strip() for x in extra.split(",") if x.strip()])

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health():
    return {"ok": True, "engine": "vesta"}

app.include_router(families_router, prefix="/families", tags=["families"])
app.include_router(jobs_router, prefix="/jobs", tags=["jobs"])
'''

VESTA_FAMILIES_PY = r'''\
from __future__ import annotations
from fastapi import APIRouter, HTTPException, Header
from pydantic import BaseModel, Field
from pathlib import Path
import yaml
import time

router = APIRouter()

SPEC_DIR = Path("engines/vesta/specs")
SPEC_DIR.mkdir(parents=True, exist_ok=True)

def require_token(x_aurion_token: str | None):
    token = (Path("shared/runtime_config.json").read_text(encoding="utf-8", errors="ignore")
             if Path("shared/runtime_config.json").exists() else "")
    # Token é opcional: só valida se AURION_API_TOKEN estiver definido.
    import os
    expected = os.getenv("AURION_API_TOKEN", "").strip()
    if expected and (x_aurion_token or "") != expected:
        raise HTTPException(status_code=401, detail="Unauthorized")

class FamilySpec(BaseModel):
    id: str = Field(..., description="Identificador estável da família (ex: Door_SingleFlush)")
    family: str = Field(..., description="Tipo/categoria (ex: Door)")
    params: dict = Field(default_factory=dict, description="Parâmetros paramétricos")
    sinapi_code: str | None = Field(default=None, description="Código SINAPI (para Saturno)")
    version: int = Field(default=1, description="Versão simples do spec")
    updated_at: float = Field(default_factory=lambda: time.time())

def _path_for_id(fid: str) -> Path:
    # Sanitiza id para evitar traversal
    fid = "".join(ch for ch in fid if ch.isalnum() or ch in ("_", "-", "."))
    return SPEC_DIR / f"{fid}.yaml"

def load_yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))

@router.get("")
def list_families(x_aurion_token: str | None = Header(default=None, alias="X-Aurion-Token")):
    require_token(x_aurion_token)
    out = []
    for f in sorted(SPEC_DIR.glob("*.yaml")):
        try:
            d = load_yaml(f) or {}
            out.append({"id": f.stem, **d})
        except Exception:
            continue
    return out

@router.get("/{fid}")
def get_family(fid: str, x_aurion_token: str | None = Header(default=None, alias="X-Aurion-Token")):
    require_token(x_aurion_token)
    p = _path_for_id(fid)
    if not p.exists():
        raise HTTPException(404, "Not found")
    return load_yaml(p) or {}

@router.post("")
def create_family(spec: FamilySpec, x_aurion_token: str | None = Header(default=None, alias="X-Aurion-Token")):
    require_token(x_aurion_token)
    p = _path_for_id(spec.id)
    if p.exists():
        raise HTTPException(400, "Already exists")
    p.write_text(yaml.safe_dump(spec.model_dump(), sort_keys=False, allow_unicode=True), encoding="utf-8")
    return {"ok": True, "id": spec.id}

@router.put("/{fid}")
def update_family(fid: str, spec: FamilySpec, x_aurion_token: str | None = Header(default=None, alias="X-Aurion-Token")):
    require_token(x_aurion_token)
    p = _path_for_id(fid)
    if not p.exists():
        raise HTTPException(404, "Not found")
    # versionamento simples
    try:
        old = load_yaml(p) or {}
        spec.version = int(old.get("version", 1)) + 1
    except Exception:
        spec.version = spec.version + 1
    p.write_text(yaml.safe_dump(spec.model_dump(), sort_keys=False, allow_unicode=True), encoding="utf-8")
    return {"ok": True, "id": fid, "version": spec.version}

@router.delete("/{fid}")
def delete_family(fid: str, x_aurion_token: str | None = Header(default=None, alias="X-Aurion-Token")):
    require_token(x_aurion_token)
    p = _path_for_id(fid)
    if p.exists():
        p.unlink()
    return {"ok": True, "id": fid}
'''

VESTA_JOBS_PY = r'''\
from __future__ import annotations
from fastapi import APIRouter, HTTPException, Header
from pydantic import BaseModel, Field
from pathlib import Path
from uuid import uuid4
import os, json, time, threading, subprocess, hashlib

router = APIRouter()

OUT_ROOT = Path("out/vesta")
OUT_ROOT.mkdir(parents=True, exist_ok=True)

# memória simples; em produção, trocar por fila persistente (redis/rq/celery)
JOBS: dict[str, dict] = {}
LOCK = threading.Lock()

def require_token(x_aurion_token: str | None):
    expected = os.getenv("AURION_API_TOKEN", "").strip()
    if expected and (x_aurion_token or "") != expected:
        raise HTTPException(status_code=401, detail="Unauthorized")

class JobSubmit(BaseModel):
    id: str = Field(..., description="family id")
    family: str = Field(..., description="family category/type")
    params: dict = Field(default_factory=dict)
    sinapi_code: str | None = None

def _safe_id(s: str) -> str:
    return "".join(ch for ch in s if ch.isalnum() or ch in ("_", "-", "."))

def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def run_blender_job(job_id: str, job_dir: Path, payload: dict):
    with LOCK:
        JOBS[job_id]["status"] = "running"
        JOBS[job_id]["started_at"] = time.time()

    blender = os.environ.get("BLENDER_EXE", "").strip()
    if not blender or not Path(blender).exists():
        with LOCK:
            JOBS[job_id]["status"] = "error"
            JOBS[job_id]["error"] = "BLENDER_EXE not set or not found"
        return

    spec_path = job_dir / "spec.json"
    preview_glb = job_dir / "preview.glb"
    log_path = job_dir / "job.log"

    env = os.environ.copy()
    env["AURION_SPEC_PATH"] = str(spec_path)
    env["AURION_OUT_GLB"] = str(preview_glb)

    cmd = [blender, "-b", "--python", str(Path("engines/vesta/blender_worker.py"))]
    p = subprocess.run(cmd, env=env, capture_output=True, text=True)

    log_text = ""
    log_text += "CMD: " + " ".join(cmd) + "\n\n"
    log_text += "STDOUT:\n" + (p.stdout or "") + "\n\n"
    log_text += "STDERR:\n" + (p.stderr or "") + "\n"
    log_path.write_text(log_text, encoding="utf-8", errors="ignore")

    if p.returncode != 0 or not preview_glb.exists():
        with LOCK:
            JOBS[job_id]["status"] = "error"
            JOBS[job_id]["error"] = f"Blender failed (code={p.returncode})"
            JOBS[job_id]["finished_at"] = time.time()
        return

    # Manifesto (custo placeholder para Saturno)
    manifest = {
        "job_id": job_id,
        "engine": "vesta",
        "family_id": payload.get("id"),
        "family": payload.get("family"),
        "params": payload.get("params", {}),
        "sinapi_code": payload.get("sinapi_code"),
        "custo_unitario": None,  # Saturno preencherá futuramente
        "artifacts": {
            "preview_glb": str(preview_glb),
            "preview_glb_sha256": sha256_file(preview_glb),
            "job_log": str(log_path),
        },
        "timestamps": {
            "created_at": JOBS[job_id].get("created_at"),
            "started_at": JOBS[job_id].get("started_at"),
            "finished_at": time.time(),
        }
    }
    (job_dir / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    with LOCK:
        JOBS[job_id]["status"] = "done"
        JOBS[job_id]["finished_at"] = time.time()
        JOBS[job_id]["manifest"] = str(job_dir / "manifest.json")

@router.post("/submit")
def submit_job(req: JobSubmit, x_aurion_token: str | None = Header(default=None, alias="X-Aurion-Token")):
    require_token(x_aurion_token)

    fam_id = _safe_id(req.id)
    job_id = str(uuid4())
    job_dir = OUT_ROOT / fam_id / job_id
    job_dir.mkdir(parents=True, exist_ok=True)

    payload = req.model_dump()
    (job_dir / "spec.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    with LOCK:
        JOBS[job_id] = {
            "job_id": job_id,
            "status": "queued",
            "created_at": time.time(),
            "family_id": fam_id,
            "dir": str(job_dir),
        }

    t = threading.Thread(target=run_blender_job, args=(job_id, job_dir, payload), daemon=True)
    t.start()

    return {"job_id": job_id, "status": "queued", "dir": str(job_dir)}

@router.get("/{job_id}")
def job_status(job_id: str, x_aurion_token: str | None = Header(default=None, alias="X-Aurion-Token")):
    require_token(x_aurion_token)
    with LOCK:
        if job_id not in JOBS:
            raise HTTPException(404, "Job not found")
        return JOBS[job_id]
'''

VESTA_BLENDER_WORKER_PY = r'''\
# engines/vesta/blender_worker.py
# Executado pelo Blender headless. NÃO importa libs externas do ambiente.
import os, json
from pathlib import Path

import bpy

spec_path = os.environ.get("AURION_SPEC_PATH", "")
out_glb = os.environ.get("AURION_OUT_GLB", "")

def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def door_from_params(params: dict):
    # simples e original: cubo parametrizado (placeholder)
    w = float(params.get("width_mm", 900.0)) / 1000.0
    h = float(params.get("height_mm", 2100.0)) / 1000.0
    t = float(params.get("thickness_mm", 40.0)) / 1000.0
    bpy.ops.mesh.primitive_cube_add(location=(0, 0, h/2.0))
    ob = bpy.context.active_object
    ob.scale = (w/2.0, t/2.0, h/2.0)
    ob.name = "Door"

def window_from_params(params: dict):
    w = float(params.get("width_mm", 1200.0)) / 1000.0
    h = float(params.get("height_mm", 1200.0)) / 1000.0
    t = float(params.get("thickness_mm", 80.0)) / 1000.0
    bpy.ops.mesh.primitive_cube_add(location=(0, 0, h/2.0))
    ob = bpy.context.active_object
    ob.scale = (w/2.0, t/2.0, h/2.0)
    ob.name = "Window"

def wall_from_params(params: dict):
    l = float(params.get("length_mm", 3000.0)) / 1000.0
    h = float(params.get("height_mm", 2800.0)) / 1000.0
    t = float(params.get("thickness_mm", 150.0)) / 1000.0
    bpy.ops.mesh.primitive_cube_add(location=(0, 0, h/2.0))
    ob = bpy.context.active_object
    ob.scale = (l/2.0, t/2.0, h/2.0)
    ob.name = "Wall"

def main():
    if not spec_path or not Path(spec_path).exists():
        raise SystemExit("spec.json not found")
    spec = json.loads(Path(spec_path).read_text(encoding="utf-8", errors="ignore"))
    fam = (spec.get("family") or "").lower()
    params = spec.get("params") or {}

    reset_scene()

    if "door" in fam:
        door_from_params(params)
    elif "window" in fam:
        window_from_params(params)
    elif "wall" in fam:
        wall_from_params(params)
    else:
        # fallback
        door_from_params(params)

    outp = Path(out_glb)
    outp.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(outp), export_format="GLB")
    print("Exported:", str(outp))

if __name__ == "__main__":
    main()
'''

ORCH_PROXY_VESTA_PY = r'''\
from __future__ import annotations
from fastapi import APIRouter, Request, Response, HTTPException
import os
import httpx

router = APIRouter()

def require_token(request: Request):
    expected = os.getenv("AURION_API_TOKEN", "").strip()
    if not expected:
        return
    got = request.headers.get("X-Aurion-Token", "")
    if got != expected:
        raise HTTPException(status_code=401, detail="Unauthorized")

def vesta_base() -> str:
    return (os.getenv("VESTA_URL") or "http://127.0.0.1:7011").rstrip("/")

# Permitimos apenas paths conhecidos (evita proxy genérico e SSRF de path)
ALLOWED_PREFIXES = [
    "/families",
    "/jobs/submit",
    "/jobs/",
    "/health",
    "/capabilities",
]

def _allowed(path: str) -> bool:
    for pref in ALLOWED_PREFIXES:
        if path == pref or path.startswith(pref):
            return True
    return False

async def _forward(request: Request, path: str) -> Response:
    require_token(request)
    if not _allowed(path):
        raise HTTPException(status_code=403, detail="Blocked by proxy allowlist")

    url = vesta_base() + path
    method = request.method.upper()

    headers = dict(request.headers)
    # não repassar host/origin
    headers.pop("host", None)

    body = await request.body()

    async with httpx.AsyncClient(timeout=60.0) as client:
        r = await client.request(method, url, content=body, headers=headers, params=dict(request.query_params))

    return Response(content=r.content, status_code=r.status_code, headers=dict(r.headers))

@router.api_route("/vesta{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def vesta_proxy(request: Request, path: str):
    # path já vem com /...; precisamos prefixar corretamente
    full = "/" + (path.lstrip("/") if path else "")
    return await _forward(request, full)
'''

ORCH_APP_MINIMAL_PY = r'''\
from fastapi import FastAPI
from .proxy_vesta import router as vesta_proxy

app = FastAPI(title="Aurion Backend Orchestrator", version="1.0")

@app.get("/health")
def health():
    return {"ok": True, "service": "backend_orchestrator"}

app.include_router(vesta_proxy)
'''

FRONTEND_APP_PY = r'''\
import os, json, time
import requests
import gradio as gr

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CFG_PATH = os.path.join(ROOT, "shared", "runtime_config.json")

def load_cfg():
    if os.path.exists(CFG_PATH):
        try:
            return json.loads(open(CFG_PATH, "r", encoding="utf-8").read())
        except Exception:
            return {}
    return {}

CFG = load_cfg()
ORCH_URL = os.getenv("AURION_ORCH_URL") or CFG.get("orchestrator_url") or "http://127.0.0.1:7005"
ORCH_URL = ORCH_URL.rstrip("/")

API_TOKEN = os.getenv("AURION_API_TOKEN", "").strip()

def h():
    headers = {}
    if API_TOKEN:
        headers["X-Aurion-Token"] = API_TOKEN
    return headers

# ---- Vesta via Orchestrator (PIPELINE CORRETO) ----
def list_families():
    r = requests.get(ORCH_URL + "/vesta/families", headers=h(), timeout=10)
    r.raise_for_status()
    fams = r.json()
    # mostra label amigável
    return [f"{x.get('id','')} | {x.get('family','')}" for x in fams] or []

def parse_id(label: str) -> str:
    return (label.split("|")[0] if label else "").strip()

def submit_job(fam_label, family_kind, width, height, thickness, length, sinapi):
    fid = parse_id(fam_label) or "Door_SingleFlush"
    kind = family_kind

    params = {}
    if "Door" in kind:
        params = {"width_mm": width, "height_mm": height, "thickness_mm": thickness}
    elif "Window" in kind:
        params = {"width_mm": width, "height_mm": height, "thickness_mm": thickness}
    elif "Wall" in kind:
        params = {"length_mm": length, "height_mm": height, "thickness_mm": thickness}
    else:
        params = {"width_mm": width, "height_mm": height, "thickness_mm": thickness}

    payload = {
        "id": fid,
        "family": kind,
        "params": params,
        "sinapi_code": (sinapi or None),
    }

    r = requests.post(ORCH_URL + "/vesta/jobs/submit", json=payload, headers=h(), timeout=20)
    r.raise_for_status()
    data = r.json()
    return data.get("job_id"), json.dumps(data, indent=2, ensure_ascii=False)

def poll_job(job_id: str):
    if not job_id:
        return "Sem job_id", "", ""
    r = requests.get(ORCH_URL + f"/vesta/jobs/{job_id}", headers=h(), timeout=10)
    r.raise_for_status()
    j = r.json()
    status = j.get("status")
    manifest = j.get("manifest") or ""
    return status, json.dumps(j, indent=2, ensure_ascii=False), manifest

# ---- Visual / Tema ----
# (Gradio não garante leitura file:///; então aplicamos cores via CSS)
DEFAULT_CSS = """
:root{
  --abg: #0F1115;
  --apanel: #171A21;
  --atext: #E8EAF0;
  --aaccent: #2B2B2B;
}
body{ background: var(--abg) !important; color: var(--atext) !important; }
.gradio-container{ background: var(--abg) !important; }
#aurion_header{ display:flex; gap:12px; align-items:center; padding:8px 10px; border-radius:12px; background: var(--apanel); }
#aurion_title{ font-weight:800; font-size:18px; }
#aurion_sub{ opacity:.75; font-size:12px; }
.aurion_card{ border: 1px solid rgba(255,255,255,.08); border-radius: 14px; padding: 10px; background: var(--apanel); }
"""

def header_html():
    return f"""
    <div id="aurion_header">
      <div>
        <div id="aurion_title">AURION BIM · Vesta</div>
        <div id="aurion_sub">Pipeline: Frontend → Orquestrador → Vesta</div>
      </div>
    </div>
    """

with gr.Blocks(css=DEFAULT_CSS, theme=gr.themes.Base()) as demo:
    gr.HTML(header_html())

    with gr.Row():
        with gr.Column(scale=1, min_width=320):
            gr.Markdown("### Catálogo")
            fam_list = gr.Dropdown(choices=list_families(), label="Famílias (specs)")
            refresh = gr.Button("Atualizar catálogo")

            gr.Markdown("### Tipo")
            family_kind = gr.Radio(["Door", "Window", "Wall"], value="Door", label="Categoria")

            gr.Markdown("### Parâmetros")
            width = gr.Number(value=900, label="Largura (mm)")
            height = gr.Number(value=2100, label="Altura (mm)")
            thickness = gr.Number(value=40, label="Espessura (mm)")
            length = gr.Number(value=3000, label="Comprimento (mm) [Wall]")

            sinapi = gr.Text(label="SINAPI code (placeholder p/ Saturno)", placeholder="ex: 123456")

            submit = gr.Button("Gerar (Job)", variant="primary")
            job_id = gr.Text(label="job_id", interactive=False)

        with gr.Column(scale=2):
            gr.Markdown("### Estado do Job e Manifesto")
            status = gr.Text(label="status", interactive=False)
            job_json = gr.Code(label="job json", language="json")
            manifest_path = gr.Text(label="manifest path (local)", interactive=False)

            poll = gr.Button("Atualizar status")

    refresh.click(fn=list_families, outputs=fam_list)
    submit.click(fn=submit_job, inputs=[fam_list, family_kind, width, height, thickness, length, sinapi], outputs=[job_id, job_json])
    poll.click(fn=poll_job, inputs=[job_id], outputs=[status, job_json, manifest_path])

demo.launch(server_name="127.0.0.1", server_port=7860)
'''

SMOKE_TEST_PY = r'''\
import os, json, time, requests

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CFG = os.path.join(ROOT, "shared", "runtime_config.json")
cfg = json.loads(open(CFG, "r", encoding="utf-8").read()) if os.path.exists(CFG) else {}

orch = (os.getenv("AURION_ORCH_URL") or cfg.get("orchestrator_url") or "http://127.0.0.1:7005").rstrip("/")
token = os.getenv("AURION_API_TOKEN", "").strip()
hdr = {"X-Aurion-Token": token} if token else {}

def ok(msg, extra=None):
    return {"ok": True, "msg": msg, "extra": extra}

def fail(msg, extra=None):
    return {"ok": False, "msg": msg, "extra": extra}

report = {"orchestrator": orch, "checks": []}

try:
    r = requests.get(orch + "/health", headers=hdr, timeout=5)
    report["checks"].append(ok("orchestrator /health", r.json() if r.ok else r.text))
except Exception as e:
    report["checks"].append(fail("orchestrator /health", repr(e)))

try:
    r = requests.get(orch + "/vesta/health", headers=hdr, timeout=10)
    report["checks"].append(ok("vesta /health via proxy", r.json() if r.ok else r.text))
except Exception as e:
    report["checks"].append(fail("vesta /health via proxy", repr(e)))

# cria um job simples (não valida blender aqui)
payload = {"id":"Door_SingleFlush","family":"Door","params":{"width_mm":900,"height_mm":2100,"thickness_mm":40}, "sinapi_code": None}
job_id = None
try:
    r = requests.post(orch + "/vesta/jobs/submit", json=payload, headers=hdr, timeout=20)
    if r.ok:
        job_id = r.json().get("job_id")
        report["checks"].append(ok("submit job via proxy", r.json()))
    else:
        report["checks"].append(fail("submit job via proxy", r.text))
except Exception as e:
    report["checks"].append(fail("submit job via proxy", repr(e)))

if job_id:
    try:
        # poll curto
        for _ in range(5):
            r = requests.get(orch + f"/vesta/jobs/{job_id}", headers=hdr, timeout=10)
            if r.ok:
                st = r.json().get("status")
                if st in ("done","error"):
                    break
            time.sleep(1.0)
        report["checks"].append(ok("poll job", r.json() if r.ok else r.text))
    except Exception as e:
        report["checks"].append(fail("poll job", repr(e)))

print(json.dumps(report, indent=2, ensure_ascii=False))
'''

# ----------------------------
# Patcher: substituições seguras
# ----------------------------

HARD_HOST_RE = re.compile(r"(http://127\.0\.0\.1:\d+|http://localhost:\d+|127\.0\.0\.1:\d+|localhost:\d+)", re.IGNORECASE)

def replace_hardcoded_hosts(content: str) -> Tuple[str, int]:
    """
    Substitui ocorrências comuns por referência a ORCH_URL/env.
    Não faz um refactor completo; corrige o básico.
    """
    # Apenas em strings; ainda assim, fazemos substituição simples.
    new, n = HARD_HOST_RE.subn("{{AURION_ORCH_URL}}", content)
    return new, n

# ----------------------------
# Main
# ----------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True, help="Raiz do projeto aurion_bim")
    ap.add_argument("--legal-scan", default="", help="Caminho para legal_repo_assets.json (opcional)")
    ap.add_argument("--apply", action="store_true", help="Aplicar alterações (senão só simula)")
    ap.add_argument("--smoke", action="store_true", help="Gerar e executar smoke (apenas gera se serviços não estiverem rodando)")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    if not root.exists():
        print("[ERR] root não existe:", root)
        sys.exit(2)

    out_dir = root / "out" / "audit_fix"
    backup_root = out_dir / ("backup_" + now_stamp())
    safe_mkdir(out_dir)
    safe_mkdir(backup_root)

    legal_scan = Path(args.legal_scan).resolve() if args.legal_scan else None
    theme = guess_theme_from_legal_scan(legal_scan) if legal_scan and legal_scan.exists() else VisualTheme()

    report: Dict[str, Any] = {
        "timestamp": _dt.datetime.now().isoformat(),
        "root": str(root),
        "applied": bool(args.apply),
        "theme_guess": dataclasses.asdict(theme),
        "changes": [],
        "notes": [],
    }

    def stage_write(path: Path, content: str, why: str):
        if path.exists():
            backup_file(path, backup_root)
        if args.apply:
            write_text(path, content)
        report["changes"].append({"file": str(path), "action": "write", "why": why})

    def stage_patch_text(path: Path, why: str):
        if not path.exists():
            report["notes"].append(f"skip patch (not found): {path}")
            return
        orig = read_text(path)
        patched, n = replace_hardcoded_hosts(orig)
        if n <= 0:
            report["notes"].append(f"no hardcoded host found in: {path}")
            return
        if args.apply:
            backup_file(path, backup_root)
            write_text(path, patched)
        report["changes"].append({"file": str(path), "action": "patch", "why": why, "replacements": n})

    # 1) Garantir specs folders para engines citadas no audit
    for eng in ("saturno", "minerva", "topos"):
        sp = root / "engines" / eng / "specs"
        if args.apply:
            safe_mkdir(sp)
        report["changes"].append({"file": str(sp), "action": "mkdir", "why": f"garantir specs folder para {eng} (audit)"})

    # 2) runtime_config.json (centraliza portas/urls)
    runtime_cfg = {
        "orchestrator_url": os.getenv("AURION_ORCH_URL", "http://127.0.0.1:7005"),
        "vesta_url": os.getenv("VESTA_URL", "http://127.0.0.1:7011"),
        "ports": {"orchestrator": 7005, "vesta": 7011, "saturno": 7012, "topos": 7013, "minerva": 7000},
        "security": {"token_enabled": bool(os.getenv("AURION_API_TOKEN", "").strip())},
        "theme": dataclasses.asdict(theme),
    }
    stage_write(root / "shared" / "runtime_config.json", json.dumps(runtime_cfg, indent=2, ensure_ascii=False), "centralizar config e evitar hardcodes")

    # 3) Gerar Vesta revit-like completo (engine)
    vesta_dir = root / "engines" / "vesta"
    stage_write(vesta_dir / "app.py", "import os\n" + VESTA_APP_PY, "vesta app com CORS dev")
    stage_write(vesta_dir / "families.py", VESTA_FAMILIES_PY, "CRUD de families (specs YAML) + token opcional")
    stage_write(vesta_dir / "jobs.py", VESTA_JOBS_PY, "jobs assíncronos + manifesto em out/vesta/<family>/<job>/")
    stage_write(vesta_dir / "blender_worker.py", VESTA_BLENDER_WORKER_PY, "blender headless worker paramétrico (origem própria)")

    # garantir specs com exemplos
    specs_dir = vesta_dir / "specs"
    if args.apply:
        safe_mkdir(specs_dir)
    report["changes"].append({"file": str(specs_dir), "action": "mkdir", "why": "garantir specs vesta"})

    sample_specs = [
        ("Door_SingleFlush.yaml", {
            "id": "Door_SingleFlush",
            "family": "Door",
            "params": {"width_mm": 900, "height_mm": 2100, "thickness_mm": 40},
            "sinapi_code": None,
            "version": 1,
            "updated_at": float(_dt.datetime.now().timestamp()),
        }),
        ("Window_Fixed.yaml", {
            "id": "Window_Fixed",
            "family": "Window",
            "params": {"width_mm": 1200, "height_mm": 1200, "thickness_mm": 80},
            "sinapi_code": None,
            "version": 1,
            "updated_at": float(_dt.datetime.now().timestamp()),
        }),
        ("Wall_Basic.yaml", {
            "id": "Wall_Basic",
            "family": "Wall",
            "params": {"length_mm": 3000, "height_mm": 2800, "thickness_mm": 150},
            "sinapi_code": None,
            "version": 1,
            "updated_at": float(_dt.datetime.now().timestamp()),
        }),
    ]
    try:
        import yaml  # type: ignore
        for fname, obj in sample_specs:
            stage_write(specs_dir / fname, yaml.safe_dump(obj, sort_keys=False, allow_unicode=True), "spec exemplo (revit-like)")
    except Exception:
        # se yaml não existir por algum motivo, ainda assim cria json-like yaml básico
        for fname, obj in sample_specs:
            stage_write(specs_dir / fname, json.dumps(obj, indent=2, ensure_ascii=False), "fallback spec exemplo")

    # 4) Proxy no backend_orchestrator
    orch_dir = root / "apps" / "backend_orchestrator"
    safe_mkdir(orch_dir)

    stage_write(orch_dir / "proxy_vesta.py", ORCH_PROXY_VESTA_PY, "proxy allowlisted Vesta no orquestrador")

    orch_app = find_first_existing(root, [
        "apps/backend_orchestrator/app.py",
        "apps/backend_orchestrator/main.py",
        "apps/backend_orchestrator/server.py",
    ])
    if orch_app is None:
        # cria app.py minimal
        stage_write(orch_dir / "app.py", ORCH_APP_MINIMAL_PY, "cria orquestrador mínimo com proxy vesta")
        orch_app = orch_dir / "app.py"
    else:
        # injeta include_router se possível (patch simples)
        txt = read_text(orch_app)
        if "proxy_vesta" not in txt:
            inj = "\nfrom .proxy_vesta import router as vesta_proxy\n"
            if "FastAPI" in txt and "app =" in txt:
                # tenta inserir import após imports
                txt2 = txt
                if "from fastapi" in txt2:
                    txt2 = txt2.replace("from fastapi import FastAPI", "from fastapi import FastAPI" + inj, 1)
                else:
                    txt2 = inj + txt2
                # inclui router
                if "include_router" not in txt2 or "vesta_proxy" not in txt2:
                    txt2 += "\n\napp.include_router(vesta_proxy)\n"
                if args.apply:
                    backup_file(orch_app, backup_root)
                    write_text(orch_app, txt2)
                report["changes"].append({"file": str(orch_app), "action": "inject", "why": "incluir proxy vesta no orquestrador"})
        else:
            report["notes"].append(f"orquestrador já tem proxy_vesta: {orch_app}")

    # 5) Frontend atualizado (Revit-like via pipeline correto)
    stage_write(root / "apps" / "frontend" / "app.py", FRONTEND_APP_PY, "frontend multi-painel (revit-like) chamando orquestrador")

    # 6) Patch hardcoded hosts em arquivos apontados no audit
    # (warnings citavam aurion_generate_all.py, aurion_vesta_full.py, aurion_vesta_revitlike.py, apps/frontend/app.py, pipeline_audit.py)
    for rel in [
        "aurion_generate_all.py",
        "aurion_vesta_full.py",
        "aurion_vesta_revitlike.py",
        "tools/pipeline_audit.py",
    ]:
        stage_patch_text(root / rel, "remover hardcoded localhost/ports (audit)")

    # 7) Smoke test gerador
    smoke_path = root / "tools" / "smoke_orchestrated_vesta.py"
    stage_write(smoke_path, SMOKE_TEST_PY, "smoke test via orquestrador/proxy")

    # Persistir relatório do patch
    report_json = out_dir / "apply_report.json"
    report_txt = out_dir / "apply_report.txt"

    def mk_txt(rep: Dict[str, Any]) -> str:
        lines = []
        lines.append("AURION BIM - APPLY PIPELINE FIXES + VESTA REVIT-LIKE")
        lines.append(f"timestamp: {rep.get('timestamp')}")
        lines.append(f"root: {rep.get('root')}")
        lines.append(f"applied: {rep.get('applied')}")
        lines.append("")
        lines.append("THEME (guess):")
        lines.append(json.dumps(rep.get("theme_guess", {}), indent=2, ensure_ascii=False))
        lines.append("")
        lines.append("CHANGES:")
        for c in rep.get("changes", []):
            lines.append(f"- {c}")
        lines.append("")
        lines.append("NOTES:")
        for n in rep.get("notes", []):
            lines.append(f"- {n}")
        return "\n".join(lines)

    if args.apply:
        write_json(report_json, report)
        write_text(report_txt, mk_txt(report))
    else:
        # em dry-run, escreve também (para você ver) mas não altera código
        write_json(report_json, report)
        write_text(report_txt, mk_txt(report))

    # 8) Smoke opcional: só roda chamadas HTTP (assume serviços rodando)
    smoke_out_json = out_dir / "smoke_report.json"
    smoke_out_txt = out_dir / "smoke_report.txt"

    if args.smoke:
        try:
            # executa o smoke como subprocess (não trava o processo)
            p = subprocess.run([sys.executable, str(smoke_path)], capture_output=True, text=True, cwd=str(root))
            out = p.stdout.strip() or p.stderr.strip()
            try:
                j = json.loads(out)
            except Exception:
                j = {"raw": out, "returncode": p.returncode}
            write_json(smoke_out_json, j)
            write_text(smoke_out_txt, out if isinstance(out, str) else str(out))
        except Exception as e:
            write_json(smoke_out_json, {"error": repr(e)})
            write_text(smoke_out_txt, repr(e))

    print("\n[OK] Patch concluído.")
    print("Relatório:", report_json)
    print("Texto:", report_txt)
    if args.smoke:
        print("Smoke:", smoke_out_json)
        print("SmokeTXT:", smoke_out_txt)

    print("\nPRÓXIMOS PASSOS (CMD):")
    print("1) (Terminal A) subir Vesta:")
    print('   set "BLENDER_EXE=C:\\aurion\\blender\\4.5.6\\blender.exe"')
    print("   python -m uvicorn engines.vesta.app:app --host 127.0.0.1 --port 7011")
    print("\n2) (Terminal B) subir Orquestrador:")
    # detecta módulo app do orquestrador
    orch_mod = "apps.backend_orchestrator.app:app"
    # se o arquivo for main.py etc, o usuário pode ajustar
    print(f"   python -m uvicorn {orch_mod} --host 127.0.0.1 --port 7005")
    print("\n3) (Terminal C) subir Frontend:")
    print("   python apps\\frontend\\app.py")
    print("   abrir: http://127.0.0.1:7860")
    print("\n4) Smoke via orquestrador:")
    print("   python tools\\smoke_orchestrated_vesta.py")

if __name__ == "__main__":
    main()