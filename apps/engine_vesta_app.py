# apps/vesta/engine_vesta_app.py
from __future__ import annotations

import os
import json
import time
import uuid
import re
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

# Geração GLB sem Blender (robusto)
import trimesh

APP_NAME = "engine_vesta"


# -------------------------
# Paths / Storage
# -------------------------
def _resolve_data_dir() -> Path:
    raw = os.getenv("AURION_DATA_DIR", "")
    if raw.strip():
        return Path(raw).expanduser().resolve()
    return (Path.cwd() / "aurion_data").resolve()


AURION_DATA_DIR = _resolve_data_dir()
VESTA_DIR = (AURION_DATA_DIR / "vesta").resolve()
FAMILIES_FILE = (VESTA_DIR / "families.json").resolve()
JOBS_DIR = (VESTA_DIR / "jobs").resolve()
ARTIFACTS_DIR = (VESTA_DIR / "artifacts").resolve()

for p in (VESTA_DIR, JOBS_DIR, ARTIFACTS_DIR):
    p.mkdir(parents=True, exist_ok=True)


def now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()) + "Z"


def safe_name(s: str) -> str:
    """
    Sanitiza ids para virar nome de arquivo seguro.
    Mantém letras, números, _ . -
    """
    s = (s or "").strip()
    s = re.sub(r"\s+", "_", s)
    s = re.sub(r"[^A-Za-z0-9_.-]+", "_", s)
    s = s.strip("._-")
    return s or "item"


# -------------------------
# Families storage helpers
# -------------------------
def _load_families() -> Dict[str, Any]:
    if not FAMILIES_FILE.exists():
        return {"items": []}
    try:
        return json.loads(FAMILIES_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {"items": []}


def _save_families(data: Dict[str, Any]) -> None:
    FAMILIES_FILE.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _find_family(fid: str) -> Optional[Dict[str, Any]]:
    data = _load_families()
    items = data.get("items") or []
    for it in items:
        if isinstance(it, dict) and (it.get("id") == fid or it.get("name") == fid):
            return it
    return None


def _upsert_family(spec: Dict[str, Any]) -> Dict[str, Any]:
    data = _load_families()
    items = data.get("items") or []
    fid = spec.get("id") or spec.get("name")
    if not fid:
        raise ValueError("Missing id")

    out = []
    replaced = False
    for it in items:
        if isinstance(it, dict) and (it.get("id") == fid or it.get("name") == fid):
            out.append(spec)
            replaced = True
        else:
            out.append(it)

    if not replaced:
        out.append(spec)

    data["items"] = out
    _save_families(data)
    return spec


def _delete_family(fid: str) -> bool:
    data = _load_families()
    items = data.get("items") or []

    out = []
    removed = False
    for it in items:
        if isinstance(it, dict) and (it.get("id") == fid or it.get("name") == fid):
            removed = True
        else:
            out.append(it)

    data["items"] = out
    _save_families(data)
    return removed


# -------------------------
# Pydantic schemas
# -------------------------
class FamilySpec(BaseModel):
    id: str = Field(default="")
    family_type: str = Field(default="Door")
    name: str = Field(default="")
    params: Dict[str, Any] = Field(default_factory=dict)


class SubmitJobIn(BaseModel):
    family_id: str
    spec: FamilySpec


# -------------------------
# GLB generator (real)
# -------------------------
def _mesh_for_family(spec: Dict[str, Any]) -> trimesh.Trimesh:
    """
    Gera uma geometria simples, mas REAL e útil para preview:
    - Door: box com moldura (representação simplificada)
    - Window: box fino (vidro) + moldura simples
    - Wall/Generic: box
    """
    ftype = (spec.get("family_type") or "Generic").lower()
    params = spec.get("params") or {}

    w = float(params.get("width_m", 0.9))
    h = float(params.get("height_m", 2.1))
    t = float(params.get("thickness_m", 0.04))
    frame = float(params.get("frame_m", 0.06))

    # evita zero/negativo
    w = max(w, 0.01)
    h = max(h, 0.01)
    t = max(t, 0.001)
    frame = max(frame, 0.001)

    if ftype == "door":
        leaf = trimesh.creation.box(extents=(w, t, h))
        leaf.apply_translation((w * 0.5, t * 0.5, h * 0.5))

        pieces = [leaf]

        side_l = trimesh.creation.box(extents=(frame, t, h))
        side_l.apply_translation((frame * 0.5, t * 0.5, h * 0.5))
        side_r = side_l.copy()
        side_r.apply_translation((w - frame, 0, 0))
        pieces += [side_l, side_r]

        top = trimesh.creation.box(extents=(w, t, frame))
        top.apply_translation((w * 0.5, t * 0.5, h - frame * 0.5))
        pieces.append(top)

        return trimesh.util.concatenate(pieces)

    if ftype == "window":
        fz = h * 0.6

        glass = trimesh.creation.box(extents=(w, t * 0.5, fz))
        glass.apply_translation((w * 0.5, (t * 0.25), (h * 0.5)))

        pieces = [glass]

        side_l = trimesh.creation.box(extents=(frame, t, fz))
        side_l.apply_translation((frame * 0.5, t * 0.5, h * 0.5))
        side_r = side_l.copy()
        side_r.apply_translation((w - frame, 0, 0))

        top = trimesh.creation.box(extents=(w, t, frame))
        top.apply_translation((w * 0.5, t * 0.5, (h * 0.5 + fz * 0.5) - frame * 0.5))
        bot = top.copy()
        bot.apply_translation((0, 0, -(fz - frame)))

        pieces += [side_l, side_r, top, bot]
        return trimesh.util.concatenate(pieces)

    # wall/generic
    mesh = trimesh.creation.box(extents=(w, t, h))
    mesh.apply_translation((w * 0.5, t * 0.5, h * 0.5))
    return mesh


def _export_glb(mesh: trimesh.Trimesh, out_path: Path) -> int:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    glb_bytes = trimesh.Scene(mesh).export(file_type="glb")
    out_path.write_bytes(glb_bytes)
    return len(glb_bytes)


# -------------------------
# Jobs storage
# -------------------------
def _job_path(job_id: str) -> Path:
    return (JOBS_DIR / f"{job_id}.json").resolve()


def _write_job(job_id: str, data: Dict[str, Any]) -> None:
    _job_path(job_id).write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _read_job(job_id: str) -> Dict[str, Any]:
    p = _job_path(job_id)
    if not p.exists():
        raise HTTPException(status_code=404, detail="job not found")
    return json.loads(p.read_text(encoding="utf-8"))


# -------------------------
# FastAPI app
# -------------------------
app = FastAPI(title="Aurion Engine Vesta", version="1.1.0")


# Servir artifacts (GLB) via HTTP:
# http://127.0.0.1:7010/vesta/artifacts/<arquivo>.glb
app.mount(
    "/vesta/artifacts",
    StaticFiles(directory=str(ARTIFACTS_DIR)),
    name="vesta_artifacts",
)


@app.get("/")
async def root():
    return {"service": APP_NAME, "status": "ok", "ts": now_iso()}


@app.get("/health")
async def health():
    return {"status": "ok", "service": APP_NAME, "ts": now_iso()}


@app.get("/capabilities")
async def capabilities():
    return {
        "service": APP_NAME,
        "ts": now_iso(),
        "routes": [
            "/vesta/families (GET/POST)",
            "/vesta/families/{id} (GET/PUT/DELETE)",
            "/vesta/jobs/submit (POST)",
            "/vesta/jobs/{job_id} (GET)",
            "/vesta/artifacts/{filename} (GET static)",
        ],
        "data_dir": str(AURION_DATA_DIR),
        "artifacts_dir": str(ARTIFACTS_DIR),
    }


# ---- Families API (what your Gradio/Frontend uses)
@app.get("/vesta/families")
async def list_families():
    data = _load_families()
    items = data.get("items") or []
    return {"items": items, "count": len(items), "ts": now_iso()}


@app.get("/vesta/families/{family_id}")
async def get_family(family_id: str):
    it = _find_family(family_id)
    if not it:
        raise HTTPException(status_code=404, detail="family not found")
    return it


@app.post("/vesta/families")
async def create_family(spec: FamilySpec):
    if not spec.id:
        raise HTTPException(status_code=400, detail="id is required")
    out = _upsert_family(spec.model_dump())
    return {"ok": True, "created": True, "item": out, "ts": now_iso()}


@app.put("/vesta/families/{family_id}")
async def update_family(family_id: str, spec: FamilySpec):
    payload = spec.model_dump()
    payload["id"] = family_id
    out = _upsert_family(payload)
    return {"ok": True, "updated": True, "item": out, "ts": now_iso()}


@app.delete("/vesta/families/{family_id}")
async def delete_family(family_id: str):
    ok = _delete_family(family_id)
    if not ok:
        raise HTTPException(status_code=404, detail="family not found")
    return {"ok": True, "deleted": True, "id": family_id, "ts": now_iso()}


# ---- Jobs
@app.post("/vesta/jobs/submit")
async def submit_job(inp: SubmitJobIn):
    spec = inp.spec.model_dump()
    fid = inp.family_id or spec.get("id")
    if not fid:
        raise HTTPException(status_code=400, detail="family_id is required")

    job_id = str(uuid.uuid4())

    job = {
        "job_id": job_id,
        "status": "running",
        "created_at": now_iso(),
        "family_id": fid,
        "spec": spec,
        "manifest": {},
    }
    _write_job(job_id, job)

    try:
        mesh = _mesh_for_family(spec)

        fid_safe = safe_name(fid)
        filename = f"{job_id}_{fid_safe}.glb"
        out_glb = (ARTIFACTS_DIR / filename).resolve()

        size_bytes = _export_glb(mesh, out_glb)

        job["status"] = "done"
        job["finished_at"] = now_iso()
        job["manifest"] = {
            "glb_path": str(out_glb),
            "glb_filename": filename,
            "glb_url": f"/vesta/artifacts/{filename}",
            "bytes": size_bytes,
        }
        _write_job(job_id, job)

    except Exception as e:
        job["status"] = "error"
        job["finished_at"] = now_iso()
        job["error"] = f"{type(e).__name__}: {e}"
        _write_job(job_id, job)

    return {"ok": True, "job_id": job_id, "ts": now_iso()}


@app.get("/vesta/jobs/{job_id}")
async def get_job(job_id: str):
    return _read_job(job_id)