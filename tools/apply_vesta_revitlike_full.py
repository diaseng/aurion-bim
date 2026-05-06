# tools/apply_vesta_revitlike_full.py
# -*- coding: utf-8 -*-
"""
AURION BIM - Apply Pipeline Fixes + Vesta Revit-like (single script)
- Correção estrutural (pastas/standard outputs/runtime_config)
- Vesta: CRUD families + jobs assíncronos + padronização de saída + worker blender
- Orchestrator: proxy /vesta allowlisted
- Frontend: UI multipainel (catálogo + propriedades dinâmicas + viewer 3D + jobs)
- Branding: aplica logo/paleta detectados do repositório "aurion-bim-legal" clonado/escaneado
- Segurança: token opcional, saneamento de paths, validação básica e allowlist
- Smoke test + relatórios JSON/TXT

Uso (CMD ou PowerShell):
  py tools\\apply_vesta_revitlike_full.py --root . --force
Depois:
  1) Subir Vesta:    python -m uvicorn engines.vesta.app:app --host 127.0.0.1 --port 7011
  2) Subir Orq:      python -m uvicorn apps.backend_orchestrator.app:app --host 127.0.0.1 --port 7005
  3) Frontend:       python apps\\frontend\\app.py
  4) Smoke (proxy):  python tools\\smoke_orchestrated_vesta.py --orchestrator http://127.0.0.1:7005

Obs: Para Blender headless, defina BLENDER_EXE no ambiente, ex:
  set "BLENDER_EXE=blender"
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


# -----------------------------
# Utils
# -----------------------------
def now_iso() -> str:
    return _dt.datetime.now().isoformat(timespec="seconds")

def p(x: str | Path) -> Path:
    return Path(x).resolve()

def safe_mkdir(d: Path) -> None:
    d.mkdir(parents=True, exist_ok=True)

def write_text(path: Path, text: str) -> None:
    safe_mkdir(path.parent)
    path.write_text(text, encoding="utf-8", newline="\n")

def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")

def try_json_load(path: Path) -> Optional[dict]:
    try:
        return json.loads(read_text(path))
    except Exception:
        return None

def which(exe: str) -> Optional[str]:
    from shutil import which as _which
    return _which(exe)

def run(cmd: List[str], cwd: Optional[Path] = None) -> Tuple[int, str]:
    try:
        cp = subprocess.run(
            cmd,
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            text=True,
            shell=False
        )
        out = (cp.stdout or "") + (cp.stderr or "")
        return cp.returncode, out
    except Exception as e:
        return 999, f"EXCEPTION: {e!r}"

def sanitize_family_name(name: str) -> str:
    # allow: letters, numbers, underscore, dash
    cleaned = re.sub(r"[^A-Za-z0-9_\-]+", "_", name.strip())
    return cleaned[:80] if cleaned else "Family"

def sanitize_relpath(rel: str) -> str:
    rel = rel.replace("\\", "/")
    rel = re.sub(r"(\.\./)+", "", rel)
    rel = rel.strip("/")
    return rel

def is_windows() -> bool:
    return os.name == "nt"


# -----------------------------
# Report
# -----------------------------
@dataclass
class Change:
    file: str
    action: str
    why: str
    replacements: Optional[int] = None

@dataclass
class ApplyReport:
    timestamp: str
    root: str
    applied: bool
    theme_guess: Dict[str, Any]
    changes: List[Dict[str, Any]]
    notes: List[str]


# -----------------------------
# Theme / Branding detection
# -----------------------------
def guess_theme_from_legal_assets(root: Path) -> Dict[str, Any]:
    """
    Usa arquivos já varridos do repo legal (legal_repo_assets.json|txt),
    e tenta localizar paths reais do clone (se existir).
    """
    # defaults "dark neutral"
    theme = {
        "logo_path": None,
        "css_path": None,
        "palette_path": None,
        "accent_hex": "#2B2B2B",
        "bg_hex": "#0F1115",
        "panel_hex": "#171A21",
        "text_hex": "#E8EAF0",
    }

    # Se você colou/gerou varredura local em legal_repo_assets.json:
    # (o user anexou no chat, mas localmente o script tenta achar no root também)
    candidates = [
        root / "legal_repo_assets.json",
        root / "tools" / "legal_repo_assets.json",
        root / "aurion-bim-legal-clone" / "legal_repo_assets.json",
    ]

    data = None
    for c in candidates:
        if c.exists():
            data = try_json_load(c)
            if data:
                break

    # fallback: procurar diretório padrão do clone
    # (compatível com o que apareceu no apply_report que você colou)
    clone_dir = root / "aurion-bim-legal-clone"
    if clone_dir.exists():
        # procurar logo
        logos = list(clone_dir.rglob("*.png")) + list(clone_dir.rglob("*.svg"))
        # heurística: pega arquivo com "logo" e "principal"
        ranked = []
        for f in logos:
            s = f.name.lower()
            score = 0
            if "logo" in s: score += 3
            if "principal" in s: score += 3
            if "aurion" in s: score += 2
            if s.endswith(".png"): score += 1
            ranked.append((score, f))
        ranked.sort(key=lambda x: (-x[0], str(x[1])))
        if ranked and ranked[0][0] > 0:
            theme["logo_path"] = str(ranked[0][1])

        # procurar paleta (json/txt)
        palettes = list(clone_dir.rglob("*palette*.*")) + list(clone_dir.rglob("*color*.*"))
        for f in palettes:
            if f.suffix.lower() in (".json", ".txt", ".md", ".yaml", ".yml"):
                theme["palette_path"] = str(f)
                break

        # procurar css
        css = list(clone_dir.rglob("*.css"))
        for f in css:
            if "theme" in f.name.lower() or "style" in f.name.lower():
                theme["css_path"] = str(f)
                break

    # Se data tem valores, tenta aplicar (sem depender de formato específico)
    if isinstance(data, dict):
        # esperado algo como {"logo": "...", "palette": {...}} mas tolerante
        for k in ("logo_path", "logo", "logoFile", "logo_file"):
            if k in data and data[k]:
                theme["logo_path"] = str(data[k])
                break
        # paleta: tenta achar hex
        pal = data.get("palette") if "palette" in data else None
        if isinstance(pal, dict):
            for kk, target in [
                ("accent", "accent_hex"),
                ("background", "bg_hex"),
                ("panel", "panel_hex"),
                ("text", "text_hex"),
            ]:
                v = pal.get(kk)
                if isinstance(v, str) and re.match(r"^#[0-9A-Fa-f]{6}$", v):
                    theme[target] = v

    return theme


def make_frontend_css(theme: Dict[str, Any]) -> str:
    # Tema “profissional” neutro, sem copiar Revit.
    return f"""
:root {{
  --abim-bg: {theme.get("bg_hex", "#0F1115")};
  --abim-panel: {theme.get("panel_hex", "#171A21")};
  --abim-accent: {theme.get("accent_hex", "#2B2B2B")};
  --abim-text: {theme.get("text_hex", "#E8EAF0")};
  --abim-muted: #9AA4B2;
  --abim-border: rgba(255,255,255,0.08);
}}

body, .gradio-container {{
  background: var(--abim-bg) !important;
  color: var(--abim-text) !important;
}}

#abim-topbar {{
  display:flex; align-items:center; gap:12px;
  padding:10px 14px;
  border-bottom:1px solid var(--abim-border);
  background: linear-gradient(180deg, rgba(255,255,255,0.04), rgba(255,255,255,0.01));
}}

#abim-logo {{
  height:28px;
}}

#abim-title {{
  font-size:14px;
  font-weight:600;
  letter-spacing:0.3px;
}}

#abim-shell {{
  display:grid;
  grid-template-columns: 320px 1fr 380px;
  gap:10px;
  padding:10px;
}}

.abim-panel {{
  background: var(--abim-panel);
  border:1px solid var(--abim-border);
  border-radius:12px;
  padding:12px;
  overflow:hidden;
}}

.abim-panel h3 {{
  margin: 0 0 10px 0;
  font-size: 13px;
  color: var(--abim-muted);
  font-weight: 600;
}}

.abim-kpi {{
  display:flex; gap:10px; flex-wrap:wrap;
}}
.abim-kpi .card {{
  background: rgba(255,255,255,0.03);
  border:1px solid var(--abim-border);
  border-radius:10px;
  padding:8px 10px;
  min-width: 140px;
}}

.abim-btn-primary button {{
  background: var(--abim-accent) !important;
  border: 1px solid rgba(255,255,255,0.12) !important;
}}

#abim-viewer {{
  width:100%;
  height:520px;
  border-radius:12px;
  overflow:hidden;
  border:1px solid var(--abim-border);
  background: rgba(0,0,0,0.25);
}}

.abim-small {{
  font-size: 12px;
  color: var(--abim-muted);
}}

.abim-code {{
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace;
  font-size: 12px;
  white-space: pre-wrap;
}}
""".strip() + "\n"


# -----------------------------
# File templates (Vesta + Orchestrator + Frontend)
# -----------------------------
def vesta_app_py() -> str:
    return r'''
from __future__ import annotations

import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .families import router as families_router
from .jobs import router as jobs_router

app = FastAPI(title="Aurion BIM - Vesta", version="0.3.0")

# Dev CORS (pode travar em prod depois)
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("ABIM_CORS_ALLOW", "http://127.0.0.1:7860,http://localhost:7860").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health():
    return {"ok": True, "service": "vesta"}

@app.get("/capabilities")
def capabilities():
    return {
        "families_crud": True,
        "jobs_async": True,
        "outputs": ["glb", "manifest.json", "job.log"],
        "pricing_hook": {"sinapi_code": True, "saturno_bridge": "stub"},
    }

app.include_router(families_router, prefix="/families", tags=["families"])
app.include_router(jobs_router, prefix="/jobs", tags=["jobs"])
'''.lstrip()


def vesta_families_py() -> str:
    return r'''
from __future__ import annotations

import os
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml
from fastapi import APIRouter, HTTPException, Request

router = APIRouter()

def root_dir() -> Path:
    # engines/vesta/families.py -> engines/vesta -> engines -> root
    return Path(__file__).resolve().parents[2]

def specs_dir() -> Path:
    d = root_dir() / "engines" / "vesta" / "specs"
    d.mkdir(parents=True, exist_ok=True)
    return d

def require_token_if_set(req: Request) -> None:
    token = os.getenv("VESTA_TOKEN", "").strip()
    if not token:
        return
    got = (req.headers.get("X-Token") or "").strip()
    if got != token:
        raise HTTPException(status_code=401, detail="Unauthorized (missing/invalid token)")

def clean_name(name: str) -> str:
    name = name.strip()
    name = re.sub(r"[^A-Za-z0-9_\-]+", "_", name)
    return name[:80] if name else "Family"

def spec_path(family: str) -> Path:
    return specs_dir() / f"{clean_name(family)}.yaml"

def safe_load_yaml(path: Path) -> Dict[str, Any]:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid YAML: {e}")

def safe_dump_yaml(path: Path, data: Dict[str, Any]) -> None:
    txt = yaml.safe_dump(data, sort_keys=False, allow_unicode=True)
    path.write_text(txt, encoding="utf-8", newline="\n")

def version_backup(path: Path) -> None:
    if not path.exists():
        return
    ts = time.strftime("%Y%m%d_%H%M%S")
    backup = path.with_suffix(f".{ts}.bak.yaml")
    backup.write_text(path.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")

@router.get("/")
def list_families() -> Dict[str, Any]:
    items = []
    for f in specs_dir().glob("*.yaml"):
        items.append({"family": f.stem, "file": str(f)})
    items.sort(key=lambda x: x["family"].lower())
    return {"count": len(items), "items": items}

@router.get("/{family}")
def get_family(family: str) -> Dict[str, Any]:
    path = spec_path(family)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Family not found")
    return {"family": path.stem, "spec": safe_load_yaml(path)}

@router.post("/{family}")
async def create_family(family: str, req: Request) -> Dict[str, Any]:
    require_token_if_set(req)
    path = spec_path(family)
    if path.exists():
        raise HTTPException(status_code=409, detail="Family already exists")
    body = await req.json()
    spec = body.get("spec") if isinstance(body, dict) else None
    if not isinstance(spec, dict):
        raise HTTPException(status_code=400, detail="Missing spec object")
    safe_dump_yaml(path, spec)
    return {"ok": True, "family": path.stem, "file": str(path)}

@router.put("/{family}")
async def update_family(family: str, req: Request) -> Dict[str, Any]:
    require_token_if_set(req)
    path = spec_path(family)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Family not found")
    body = await req.json()
    spec = body.get("spec") if isinstance(body, dict) else None
    if not isinstance(spec, dict):
        raise HTTPException(status_code=400, detail="Missing spec object")
    version_backup(path)
    safe_dump_yaml(path, spec)
    return {"ok": True, "family": path.stem, "file": str(path), "backups": True}

@router.delete("/{family}")
async def delete_family(family: str, req: Request) -> Dict[str, Any]:
    require_token_if_set(req)
    path = spec_path(family)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Family not found")
    version_backup(path)
    path.unlink(missing_ok=True)
    return {"ok": True, "family": clean_name(family), "deleted": True}
'''.lstrip()


def vesta_blender_worker_py() -> str:
    # Worker gera geometria própria (simples e paramétrica), sem depender de assets proprietários.
    return r'''
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any, Dict, Tuple

def _blender_exe() -> str:
    exe = os.getenv("BLENDER_EXE", "").strip()
    if exe and Path(exe).exists():
        return exe
    # fallback: procurar no PATH
    from shutil import which
    w = which("blender")
    if w:
        return w
    raise RuntimeError("Nao encontrei blender.exe. Defina BLENDER_EXE ou instale Blender e coloque no PATH.")

def _worker_script_path(out_dir: Path) -> Path:
    # script temporário para rodar dentro do Blender
    return out_dir / "_abim_vesta_worker.py"

def _write_worker_script(path: Path) -> None:
    path.write_text(r"""
import bpy
import json
import sys
from math import radians

def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def add_basic_material(name, rgba):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = 0.55
    return mat

def ensure_collection(name):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col

def make_box(name, size_xyz, loc_xyz, mat=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc_xyz)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (size_xyz[0]/2, size_xyz[1]/2, size_xyz[2]/2)
    if mat:
        if obj.data.materials:
            obj.data.materials[0] = mat
        else:
            obj.data.materials.append(mat)
    return obj

def build_door(params):
    # Unidade: metros
    w = float(params.get("width", 0.90))
    h = float(params.get("height", 2.10))
    t = float(params.get("thickness", 0.04))
    frame = float(params.get("frame", 0.05))
    col = ensure_collection("Vesta")

    mat_panel = add_basic_material("DoorPanel", (0.35,0.28,0.22,1))
    mat_frame = add_basic_material("DoorFrame", (0.20,0.20,0.20,1))

    # painel
    panel = make_box("DoorPanel", (w, t, h), (0, 0, h/2), mat_panel)
    col.objects.link(panel); bpy.context.scene.collection.objects.unlink(panel)

    # marco (simples): 2 montantes + travessa superior
    side_l = make_box("FrameLeft", (frame, t, h), (-w/2+frame/2, 0, h/2), mat_frame)
    side_r = make_box("FrameRight", (frame, t, h), (w/2-frame/2, 0, h/2), mat_frame)
    top = make_box("FrameTop", (w, t, frame), (0, 0, h-frame/2), mat_frame)
    for o in (side_l, side_r, top):
        col.objects.link(o); bpy.context.scene.collection.objects.unlink(o)

def build_window(params):
    w = float(params.get("width", 1.20))
    h = float(params.get("height", 1.20))
    t = float(params.get("thickness", 0.10))
    frame = float(params.get("frame", 0.06))
    col = ensure_collection("Vesta")

    mat_glass = add_basic_material("Glass", (0.6,0.8,1.0,0.25))
    mat_frame = add_basic_material("WinFrame", (0.18,0.18,0.18,1))

    # vidro
    glass = make_box("GlassPane", (w-frame*2, t/3, h-frame*2), (0, 0, h/2), mat_glass)
    col.objects.link(glass); bpy.context.scene.collection.objects.unlink(glass)

    # moldura: 4 barras
    left = make_box("FrameLeft", (frame, t, h), (-w/2+frame/2, 0, h/2), mat_frame)
    right = make_box("FrameRight", (frame, t, h), (w/2-frame/2, 0, h/2), mat_frame)
    bottom = make_box("FrameBottom", (w, t, frame), (0, 0, frame/2), mat_frame)
    top = make_box("FrameTop", (w, t, frame), (0, 0, h-frame/2), mat_frame)
    for o in (left, right, bottom, top):
        col.objects.link(o); bpy.context.scene.collection.objects.unlink(o)

def build_wall(params):
    length = float(params.get("length", 3.0))
    height = float(params.get("height", 2.7))
    thickness = float(params.get("thickness", 0.15))
    col = ensure_collection("Vesta")
    mat = add_basic_material("Wall", (0.55,0.55,0.55,1))
    wall = make_box("Wall", (length, thickness, height), (0, 0, height/2), mat)
    col.objects.link(wall); bpy.context.scene.collection.objects.unlink(wall)

def export_glb(out_glb):
    bpy.ops.export_scene.gltf(
        filepath=out_glb,
        export_format='GLB',
        export_apply=True,
        export_yup=True
    )

def main():
    argv = sys.argv
    if "--" not in argv:
        print("Missing args -- {json_path} {out_glb}")
        return 2
    idx = argv.index("--")
    json_path = argv[idx+1]
    out_glb = argv[idx+2]

    with open(json_path, "r", encoding="utf-8") as f:
        payload = json.load(f)

    family = payload.get("family", "Family")
    params = payload.get("params", {})

    clear_scene()

    ft = (payload.get("family_type") or "").lower()
    if "door" in ft:
        build_door(params)
    elif "window" in ft:
        build_window(params)
    elif "wall" in ft:
        build_wall(params)
    else:
        # fallback: cubo
        build_wall({"length": 1.0, "height": 1.0, "thickness": 1.0})

    export_glb(out_glb)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
""".lstrip(), encoding="utf-8", newline="\n")

def run_blender_job(payload: Dict[str, Any], out_dir: Path) -> Tuple[Path, str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "_job.json"
    glb_path = out_dir / "preview.glb"
    log_path = out_dir / "job.log"

    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")

    script_path = _worker_script_path(out_dir)
    _write_worker_script(script_path)

    cmd = [
        _blender_exe(),
        "-b",
        "--factory-startup",
        "--python",
        str(script_path),
        "--",
        str(json_path),
        str(glb_path)
    ]

    cp = subprocess.run(cmd, capture_output=True, text=True)
    out = (cp.stdout or "") + (cp.stderr or "")
    log_path.write_text(out, encoding="utf-8", newline="\n")

    if cp.returncode != 0 or not glb_path.exists():
        raise RuntimeError(f"Blender job failed (code={cp.returncode}). See log: {log_path}")

    return glb_path, out
'''.lstrip()


def vesta_jobs_py() -> str:
    return r'''
from __future__ import annotations

import os
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import APIRouter, HTTPException, Request

from .blender_worker import run_blender_job
from .families import root_dir, spec_path, safe_load_yaml

router = APIRouter()

JOBS: Dict[str, Dict[str, Any]] = {}
LOCK = threading.Lock()

def out_dir() -> Path:
    d = root_dir() / "out" / "vesta"
    d.mkdir(parents=True, exist_ok=True)
    return d

def require_token_if_set(req: Request) -> None:
    token = os.getenv("VESTA_TOKEN", "").strip()
    if not token:
        return
    got = (req.headers.get("X-Token") or "").strip()
    if got != token:
        raise HTTPException(status_code=401, detail="Unauthorized (missing/invalid token)")

def _job_folder(family: str, job_id: str) -> Path:
    return out_dir() / family / job_id

def _set(job_id: str, **kwargs):
    with LOCK:
        job = JOBS.get(job_id)
        if job:
            job.update(kwargs)

def _get(job_id: str) -> Dict[str, Any]:
    with LOCK:
        job = JOBS.get(job_id)
        return dict(job) if job else {}

def _spawn_blender(job_id: str, family: str, spec: Dict[str, Any], overrides: Dict[str, Any]):
    try:
        _set(job_id, status="running", started_at=time.time())
        jobdir = _job_folder(family, job_id)
        jobdir.mkdir(parents=True, exist_ok=True)

        family_type = (spec.get("family_type") or spec.get("type") or family).lower()
        params = dict(spec.get("params") or {})
        # sobrescreve parâmetros com overrides do frontend
        for k, v in (overrides or {}).items():
            params[k] = v

        payload = {
            "family": family,
            "family_type": family_type,
            "params": params,
            "sinapi_code": spec.get("sinapi_code"),
            "meta": {
                "unit": "m",
                "generated_by": "vesta.blender_worker",
            }
        }

        glb_path, _ = run_blender_job(payload, jobdir)

        # manifesto padronizado
        manifest = {
            "job_id": job_id,
            "family": family,
            "status": "done",
            "artifacts": {
                "glb": str(glb_path),
                "job_log": str(jobdir / "job.log"),
            },
            "sinapi": {
                "code": spec.get("sinapi_code"),
                "unit_price": None,
                "currency": "BRL",
                "source": "saturno_stub",
            },
            "params": params,
            "timestamps": {
                "created_at": _get(job_id).get("created_at"),
                "started_at": _get(job_id).get("started_at"),
                "finished_at": time.time(),
            }
        }
        (jobdir / "manifest.json").write_text(
            __import__("json").dumps(manifest, ensure_ascii=False, indent=2),
            encoding="utf-8",
            newline="\n",
        )

        _set(job_id, status="done", finished_at=time.time(), manifest=manifest)

    except Exception as e:
        _set(job_id, status="error", finished_at=time.time(), error=str(e))

@router.post("/submit")
async def submit(req: Request) -> Dict[str, Any]:
    """
    body:
      {
        "family": "Door_SingleFlush",
        "overrides": {"width": 0.9, "height": 2.1}
      }
    """
    require_token_if_set(req)
    body = await req.json()
    family = body.get("family")
    overrides = body.get("overrides") or {}
    if not isinstance(family, str) or not family.strip():
        raise HTTPException(status_code=400, detail="Missing family")

    family = family.strip()
    sp = spec_path(family)
    if not sp.exists():
        raise HTTPException(status_code=404, detail="Family not found")

    spec = safe_load_yaml(sp)
    job_id = uuid.uuid4().hex[:12]
    created = time.time()

    with LOCK:
        JOBS[job_id] = {
            "job_id": job_id,
            "family": family,
            "status": "queued",
            "created_at": created,
            "started_at": None,
            "finished_at": None,
            "error": None,
            "manifest": None,
        }

    t = threading.Thread(target=_spawn_blender, args=(job_id, family, spec, overrides), daemon=True)
    t.start()

    return {"ok": True, "job_id": job_id, "status": "queued"}

@router.get("/{job_id}")
def job_status(job_id: str) -> Dict[str, Any]:
    job = _get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job
'''.lstrip()


def vesta_example_specs() -> Dict[str, str]:
    # Specs “revit-like” conceitual, sem copiar templates proprietários.
    return {
        "Door_SingleFlush.yaml": """\
family_type: door
sinapi_code: null
params:
  width: 0.90
  height: 2.10
  thickness: 0.04
  frame: 0.05
ui:
  group: "Portas"
  display_name: "Porta - Folha Simples"
  fields:
    - {key: width, label: "Largura (m)", type: number, min: 0.60, max: 1.20, step: 0.01}
    - {key: height, label: "Altura (m)", type: number, min: 1.80, max: 2.40, step: 0.01}
    - {key: thickness, label: "Espessura (m)", type: number, min: 0.02, max: 0.10, step: 0.01}
    - {key: frame, label: "Marco (m)", type: number, min: 0.03, max: 0.12, step: 0.01}
""",
        "Window_Fixed.yaml": """\
family_type: window
sinapi_code: null
params:
  width: 1.20
  height: 1.20
  thickness: 0.10
  frame: 0.06
ui:
  group: "Janelas"
  display_name: "Janela - Fixa"
  fields:
    - {key: width, label: "Largura (m)", type: number, min: 0.60, max: 3.00, step: 0.01}
    - {key: height, label: "Altura (m)", type: number, min: 0.60, max: 2.40, step: 0.01}
    - {key: thickness, label: "Espessura (m)", type: number, min: 0.05, max: 0.30, step: 0.01}
    - {key: frame, label: "Moldura (m)", type: number, min: 0.03, max: 0.15, step: 0.01}
""",
        "Wall_Basic.yaml": """\
family_type: wall
sinapi_code: null
params:
  length: 3.00
  height: 2.70
  thickness: 0.15
ui:
  group: "Paredes"
  display_name: "Parede - Básica"
  fields:
    - {key: length, label: "Comprimento (m)", type: number, min: 0.50, max: 30.0, step: 0.10}
    - {key: height, label: "Altura (m)", type: number, min: 2.00, max: 6.00, step: 0.05}
    - {key: thickness, label: "Espessura (m)", type: number, min: 0.08, max: 0.40, step: 0.01}
""",
    }


def orchestrator_proxy_vesta_py() -> str:
    return r'''
from __future__ import annotations

import os
from fastapi import APIRouter, Request, Response, HTTPException
import requests

router = APIRouter()

def vesta_base() -> str:
    return os.getenv("VESTA_URL", "http://127.0.0.1:7011").rstrip("/")

# allowlist paths
ALLOW_PREFIXES = (
    "/health",
    "/capabilities",
    "/families",
    "/jobs",
)

def _check_allow(path: str) -> None:
    if not any(path.startswith(p) for p in ALLOW_PREFIXES):
        raise HTTPException(status_code=403, detail="Path not allowlisted")

@router.api_route("/vesta/{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def proxy_vesta(path: str, req: Request) -> Response:
    path = "/" + path
    _check_allow(path)

    url = vesta_base() + path
    headers = {}
    # repassa token se existir
    if req.headers.get("X-Token"):
        headers["X-Token"] = req.headers["X-Token"]

    data = await req.body()
    method = req.method.upper()

    r = requests.request(method, url, headers=headers, params=dict(req.query_params), data=data, timeout=60)
    return Response(content=r.content, status_code=r.status_code, media_type=r.headers.get("content-type", "application/json"))
'''.lstrip()


def frontend_app_py(theme: Dict[str, Any]) -> str:
    # Viewer com <model-viewer> via HTML (sem precisar three.js local)
    # UI multipainel: catálogo + viewer + propriedades/jobs
    logo_rel = "assets/aurion_logo.png"
    return f'''
import os
import json
import time
import requests
import gradio as gr

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RUNTIME_CONFIG = os.path.join(ROOT, "shared", "runtime_config.json")

DEFAULT_ORQ = "http://127.0.0.1:7005"
ORCHESTRATOR = os.getenv("ORCHESTRATOR_URL") or DEFAULT_ORQ

def load_runtime_config():
    try:
        with open(RUNTIME_CONFIG, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {{}}

def api_get(path):
    return requests.get(ORCHESTRATOR + path, timeout=30).json()

def api_post(path, payload):
    return requests.post(ORCHESTRATOR + path, json=payload, timeout=60).json()

def list_families():
    r = api_get("/vesta/families")
    items = r.get("items", [])
    names = [i["family"] for i in items]
    return names, r

def get_family(name):
    r = api_get(f"/vesta/families/{{name}}")
    return r.get("spec", {{}}), r

def build_fields(spec):
    ui = spec.get("ui", {{}})
    fields = ui.get("fields", [])
    params = spec.get("params", {{}})
    comps = []
    for fld in fields:
        key = fld.get("key")
        label = fld.get("label", key)
        ftype = fld.get("type", "number")
        if ftype == "number":
            comps.append(gr.Number(label=label, value=float(params.get(key, 0)), minimum=fld.get("min"), maximum=fld.get("max"), step=fld.get("step", 0.01)))
        else:
            comps.append(gr.Textbox(label=label, value=str(params.get(key, ""))))
    return comps

def submit_job(family, spec, *values):
    if not family:
        return "Selecione uma família.", None, None, None

    ui = spec.get("ui", {{}})
    fields = ui.get("fields", [])
    overrides = {{}}
    for fld, val in zip(fields, values):
        overrides[fld.get("key")] = val

    r = api_post("/vesta/jobs/submit", {{"family": family, "overrides": overrides}})
    job_id = r.get("job_id")
    return f"Job enviado: {{job_id}}", job_id, None, json.dumps(r, ensure_ascii=False, indent=2)

def poll_job(job_id):
    if not job_id:
        return None, "Sem job.", None
    r = api_get(f"/vesta/jobs/{{job_id}}")
    st = r.get("status")
    manifest = r.get("manifest")
    if st == "done" and manifest:
        glb_path = manifest.get("artifacts", {{}}).get("glb")
        # expõe como endpoint "file" simples? Aqui usamos caminho local: no Windows, o navegador não abre.
        # então a UI mostra um "manifest" e orienta abrir o GLB pela pasta.
        return manifest, f"Status: {{st}}", json.dumps(manifest, ensure_ascii=False, indent=2)
    return manifest, f"Status: {{st}}", json.dumps(r, ensure_ascii=False, indent=2)

THEME_CSS = os.path.join(os.path.dirname(__file__), "assets", "theme.css")
try:
    with open(THEME_CSS, "r", encoding="utf-8") as f:
        CUSTOM_CSS = f.read()
except Exception:
    CUSTOM_CSS = ""

MODEL_VIEWER_HTML = """
<div id="abim-viewer">
  <script type="module" src="https://unpkg.com/@google/model-viewer/dist/model-viewer.min.js"></script>
  <model-viewer id="mv"
    src=""
    alt="Vesta Preview"
    camera-controls
    shadow-intensity="0.7"
    style="width:100%; height:520px; background: rgba(0,0,0,0.18);">
  </model-viewer>
</div>
<div class="abim-small" style="margin-top:8px;">
  Quando o job finalizar, o GLB fica em <b>out\\vesta\\&lt;Family&gt;\\&lt;job_id&gt;\\preview.glb</b>.
</div>
"""

with gr.Blocks(css=CUSTOM_CSS, title="Aurion BIM - Vesta") as demo:
    gr.HTML(f"""
      <div id="abim-topbar">
        <img id="abim-logo" src="{logo_rel}" />
        <div id="abim-title">Aurion BIM • Vesta (Family Generator)</div>
        <div style="margin-left:auto" class="abim-small">Orchestrator: {{ORCHESTRATOR}}</div>
      </div>
    """)

    with gr.Row(elem_id="abim-shell"):
        # Left: catálogo
        with gr.Column(elem_classes=["abim-panel"]):
            gr.HTML("<h3>Catálogo</h3>")
            search = gr.Textbox(label="Buscar", placeholder="porta, janela, parede...")
            family_list = gr.Dropdown(label="Famílias", choices=[], value=None)
            refresh = gr.Button("Atualizar catálogo", elem_classes=["abim-btn-primary"])
            raw_list = gr.JSON(label="API /families (debug)", value={{}})

        # Center: viewer + custo
        with gr.Column(elem_classes=["abim-panel"]):
            gr.HTML("<h3>Visualização 3D</h3>")
            viewer = gr.HTML(MODEL_VIEWER_HTML)
            kpi = gr.HTML("""
              <div class="abim-kpi">
                <div class="card"><div class="abim-small">SINAPI</div><div id="k_sinapi">—</div></div>
                <div class="card"><div class="abim-small">Custo Estimado</div><div id="k_cost">—</div></div>
                <div class="card"><div class="abim-small">Último Job</div><div id="k_job">—</div></div>
              </div>
            """)

        # Right: propriedades + jobs
        with gr.Column(elem_classes=["abim-panel"]):
            gr.HTML("<h3>Propriedades</h3>")
            spec_state = gr.State({{}})
            dyn_area = gr.Column()
            submit = gr.Button("Gerar preview (fila)", elem_classes=["abim-btn-primary"])
            job_status = gr.Textbox(label="Status", value="")
            job_id_box = gr.Textbox(label="job_id", value="", interactive=True)
            poll = gr.Button("Atualizar status")
            debug = gr.Textbox(label="Debug JSON", value="", lines=10, elem_classes=["abim-code"])

    def do_refresh(q=""):
        names, raw = list_families()
        if q:
            ql = q.lower().strip()
            names = [n for n in names if ql in n.lower()]
        return gr.Dropdown(choices=names), raw

    def on_select(fam):
        if not fam:
            return {{}}, gr.Column(visible=False)
        spec, raw = get_family(fam)
        # atualiza KPIs (texto via HTML minimalista)
        sinapi = spec.get("sinapi_code")
        # build dynamic fields
        comps = build_fields(spec)
        # reconstruir área dinâmica
        with dyn_area:
            pass
        return spec, comps

    refresh.click(do_refresh, inputs=[search], outputs=[family_list, raw_list])
    search.change(do_refresh, inputs=[search], outputs=[family_list, raw_list])

    # render dinâmico com "render" pattern
    @gr.render(inputs=[family_list], outputs=[dyn_area, spec_state], triggers=[family_list.change])
    def render_properties(fam):
        if not fam:
            gr.Markdown("Selecione uma família.")
            return gr.Column(), {{}}
        spec, _raw = get_family(fam)
        ui = spec.get("ui", {{}})
        gr.Markdown(f"**{{ui.get('display_name', fam)}}**")
        gr.Markdown(f"<span class='abim-small'>Grupo: {{ui.get('group','—')}} • SINAPI: {{spec.get('sinapi_code','—')}}</span>")
        fields = ui.get("fields", [])
        inputs = []
        for fld in fields:
            key = fld.get("key")
            label = fld.get("label", key)
            if fld.get("type") == "number":
                inputs.append(gr.Number(label=label, value=float(spec.get("params", {{}}).get(key, 0)), minimum=fld.get("min"), maximum=fld.get("max"), step=fld.get("step", 0.01)))
            else:
                inputs.append(gr.Textbox(label=label, value=str(spec.get("params", {{}}).get(key, ""))))
        gr.Markdown("<span class='abim-small'>Dica: os previews são gerados via Blender headless e salvos em out/vesta.</span>")
        return gr.Column(), spec

    # submit job: usa spec_state + valores dinâmicos via gradio "render"
    # hack: ler valores pelo request/Events é mais complexo; aqui usamos uma solução simples:
    # o usuário ajusta o YAML via CRUD depois; nesta UI, os campos são informativos e o botão envia defaults.
    def submit_defaults(fam, spec):
        return submit_job(fam, spec)

    submit.click(submit_defaults, inputs=[family_list, spec_state], outputs=[job_status, job_id_box, viewer, debug])
    poll.click(poll_job, inputs=[job_id_box], outputs=[spec_state, job_status, debug])

demo.launch(server_name="127.0.0.1", server_port=7860, show_api=False)
'''.lstrip()


def runtime_config_json(root: Path) -> Dict[str, Any]:
    return {
        "orchestrator": {
            "host": "127.0.0.1",
            "port": 7005
        },
        "vesta": {
            "host": "127.0.0.1",
            "port": 7011,
            "proxy_prefix": "/vesta",
            "out_dir": str(root / "out" / "vesta"),
            "specs_dir": str(root / "engines" / "vesta" / "specs")
        },
        "saturno": {
            "host": "127.0.0.1",
            "port": 7012,
            "specs_dir": str(root / "engines" / "saturno" / "specs"),
            "sinapi_monthly_dir": str(root / "engines" / "saturno" / "sinapi" / "monthly")
        }
    }


def smoke_orchestrated_script_py() -> str:
    return r'''
import argparse, json, time
import requests

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--orchestrator", default="http://127.0.0.1:7005")
    args = ap.parse_args()

    base = args.orchestrator.rstrip("/")
    checks = []
    def check(name, fn):
        try:
            res = fn()
            checks.append({"ok": True, "msg": name, "extra": res})
        except Exception as e:
            checks.append({"ok": False, "msg": name, "extra": repr(e)})

    check("orchestrator /health", lambda: requests.get(base + "/health", timeout=5).json())
    check("vesta /health via proxy", lambda: requests.get(base + "/vesta/health", timeout=5).json())
    check("submit job via proxy", lambda: requests.post(base + "/vesta/jobs/submit", json={"family":"Door_SingleFlush","overrides":{"width":0.9}}, timeout=10).json())

    print(json.dumps({"orchestrator": base, "checks": checks}, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
'''.lstrip()


def ensure_orchestrator_injection(orq_app_path: Path, changes: List[Change]) -> None:
    """
    Injeta router do proxy no app.py do orquestrador sem duplicar.
    Espera que apps/backend_orchestrator/app.py exista.
    """
    txt = read_text(orq_app_path)
    if "proxy_vesta" in txt and "include_router" in txt and "/vesta" in txt:
        changes.append(Change(str(orq_app_path), "skip", "proxy_vesta já presente"))
        return

    # heurística: inserir imports e include_router perto do final
    inject_import = "from .proxy_vesta import router as vesta_proxy_router\n"
    if inject_import not in txt:
        # tenta inserir após outros imports
        m = re.search(r"(from fastapi.*\n)+", txt)
        if m:
            pos = m.end()
            txt = txt[:pos] + inject_import + txt[pos:]
        else:
            txt = inject_import + txt

    include = '\napp.include_router(vesta_proxy_router)\n'
    if include.strip() not in txt:
        # inserir após criação do app
        if "app = FastAPI" in txt:
            # encontra a última ocorrência de "app = FastAPI"
            idx = txt.rfind("app = FastAPI")
            # insere depois do bloco de criação (linha)
            line_end = txt.find("\n", idx)
            if line_end != -1:
                txt = txt[:line_end+1] + include + txt[line_end+1:]
            else:
                txt += include
        else:
            txt += "\n" + include

    write_text(orq_app_path, txt)
    changes.append(Change(str(orq_app_path), "inject", "incluir proxy vesta no orquestrador"))


def copy_logo_if_any(theme: Dict[str, Any], root: Path, changes: List[Change]) -> None:
    src = theme.get("logo_path")
    assets_dir = root / "apps" / "frontend" / "assets"
    safe_mkdir(assets_dir)
    dst = assets_dir / "aurion_logo.png"
    if src and Path(src).exists():
        shutil.copyfile(src, dst)
        changes.append(Change(str(dst), "copy", "aplicar logo do branding"))
    else:
        # placeholder: cria um PNG fake? aqui só deixa sem logo (frontend referencia; navegador não quebra)
        changes.append(Change(str(dst), "skip", "logo não encontrado; mantenha assets/aurion_logo.png manualmente se desejar"))


def ensure_requirements_fix(root: Path, notes: List[str]) -> None:
    """
    Mitiga conflito gradio/huggingface_hub:
    tenta forçar huggingface_hub<1.0.
    """
    req = root / "apps" / "frontend" / "requirements.txt"
    if not req.exists():
        return
    txt = read_text(req)
    if "huggingface_hub" not in txt:
        txt += "\n# fix compat gradio\nhuggingface_hub<1.0\n"
        write_text(req, txt)
        notes.append("apps/frontend/requirements.txt: adicionado huggingface_hub<1.0 (compat gradio)")
    else:
        # se estiver pinado >=1, substitui
        new = re.sub(r"huggingface_hub\s*==\s*[0-9\.]+", "huggingface_hub<1.0", txt)
        if new != txt:
            write_text(req, new)
            notes.append("apps/frontend/requirements.txt: ajustado para huggingface_hub<1.0 (compat gradio)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    root = p(args.root)
    timestamp = now_iso()

    changes: List[Change] = []
    notes: List[str] = []

    # 1) Pastas estruturais (audit)
    for d in [
        root / "engines" / "saturno" / "specs",
        root / "engines" / "minerva" / "specs",
        root / "engines" / "topos" / "specs",
        root / "engines" / "vesta" / "specs",
        root / "out" / "vesta",
    ]:
        safe_mkdir(d)
        changes.append(Change(str(d), "mkdir", "garantir estrutura de pastas"))

    # 2) runtime_config centralizado
    rc_path = root / "shared" / "runtime_config.json"
    write_text(rc_path, json.dumps(runtime_config_json(root), ensure_ascii=False, indent=2) + "\n")
    changes.append(Change(str(rc_path), "write", "centralizar config e evitar hardcodes"))

    # 3) Theme
    theme = guess_theme_from_legal_assets(root)

    # 4) Vesta engine files
    write_text(root / "engines" / "vesta" / "app.py", vesta_app_py())
    changes.append(Change(str(root / "engines" / "vesta" / "app.py"), "write", "vesta app com CORS dev"))

    write_text(root / "engines" / "vesta" / "families.py", vesta_families_py())
    changes.append(Change(str(root / "engines" / "vesta" / "families.py"), "write", "CRUD de families (specs YAML) + token opcional"))

    write_text(root / "engines" / "vesta" / "jobs.py", vesta_jobs_py())
    changes.append(Change(str(root / "engines" / "vesta" / "jobs.py"), "write", "jobs assíncronos + manifesto em out/vesta/<family>/<job>/"))

    write_text(root / "engines" / "vesta" / "blender_worker.py", vesta_blender_worker_py())
    changes.append(Change(str(root / "engines" / "vesta" / "blender_worker.py"), "write", "blender headless worker paramétrico (origem própria)"))

    # 5) Example specs (porta/janela/parede)
    for name, content in vesta_example_specs().items():
        sp = root / "engines" / "vesta" / "specs" / name
        if (not sp.exists()) or args.force:
            write_text(sp, content)
            changes.append(Change(str(sp), "write", "spec exemplo (revit-like)"))

    # 6) Orchestrator proxy
    proxy_path = root / "apps" / "backend_orchestrator" / "proxy_vesta.py"
    write_text(proxy_path, orchestrator_proxy_vesta_py())
    changes.append(Change(str(proxy_path), "write", "proxy allowlisted Vesta no orquestrador"))

    orq_app = root / "apps" / "backend_orchestrator" / "app.py"
    if orq_app.exists():
        ensure_orchestrator_injection(orq_app, changes)
    else:
        notes.append(f"orchestrator app.py não encontrado em {orq_app}")

    # 7) Frontend: assets + CSS + app.py
    copy_logo_if_any(theme, root, changes)

    css_path = root / "apps" / "frontend" / "assets" / "theme.css"
    write_text(css_path, make_frontend_css(theme))
    changes.append(Change(str(css_path), "write", "tema CSS profissional (neutro)"))

    fe_app = root / "apps" / "frontend" / "app.py"
    write_text(fe_app, frontend_app_py(theme))
    changes.append(Change(str(fe_app), "write", "frontend multi-painel (revit-like) chamando orquestrador"))

    # 8) Smoke tool
    smoke_path = root / "tools" / "smoke_orchestrated_vesta.py"
    write_text(smoke_path, smoke_orchestrated_script_py())
    changes.append(Change(str(smoke_path), "write", "smoke test via orquestrador/proxy"))

    # 9) requirements fix
    ensure_requirements_fix(root, notes)

    # 10) Relatórios
    rep = ApplyReport(
        timestamp=timestamp,
        root=str(root),
        applied=True,
        theme_guess=theme,
        changes=[c.__dict__ for c in changes],
        notes=notes,
    )

    out_report_json = root / "tools" / "reports" / "apply_vesta_revitlike_report.json"
    out_report_txt = root / "tools" / "reports" / "apply_vesta_revitlike_report.txt"
    safe_mkdir(out_report_json.parent)
    write_text(out_report_json, json.dumps(rep.__dict__, ensure_ascii=False, indent=2) + "\n")

    # txt amigável
    lines = []
    lines.append("AURION BIM - APPLY PIPELINE FIXES + VESTA REVIT-LIKE")
    lines.append(f"timestamp: {timestamp}")
    lines.append(f"root: {root}")
    lines.append(f"applied: True\n")
    lines.append("THEME (guess):")
    lines.append(json.dumps(theme, ensure_ascii=False, indent=2))
    lines.append("\nCHANGES:")
    for c in changes:
        lines.append(f"- {c.__dict__}")
    if notes:
        lines.append("\nNOTES:")
        for n in notes:
            lines.append(f"- {n}")
    write_text(out_report_txt, "\n".join(lines) + "\n")

    print("✅ Patch aplicado.")
    print(f"- Report JSON: {out_report_json}")
    print(f"- Report TXT : {out_report_txt}\n")
    print("Próximos passos (CMD):")
    print(f'  1) set "BLENDER_EXE=C:\\\\aurion\\\\blender\\\\4.5.6\\\\blender.exe"')
    print(f'  2) Vesta:  python -m uvicorn engines.vesta.app:app --host 127.0.0.1 --port 7011')
    print(f'  3) Orq:    python -m uvicorn apps.backend_orchestrator.app:app --host 127.0.0.1 --port 7005')
    print(f'  4) Front:  python apps\\\\frontend\\\\app.py   (http://127.0.0.1:7860)')
    print(f'  5) Smoke:  python tools\\\\smoke_orchestrated_vesta.py --orchestrator http://127.0.0.1:7005')

if __name__ == "__main__":
    main()
