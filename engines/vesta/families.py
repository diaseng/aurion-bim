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
