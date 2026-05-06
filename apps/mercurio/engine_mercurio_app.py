from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple
import os
import json
import uuid
import re
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

try:
    import trimesh
except Exception:  # pragma: no cover - runtime fallback only
    trimesh = None

# import shared utils for timestamps, etc.
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "libs"))
from common.engine_module_utils import now_iso as _now_iso
from aurion_core import (
    engine_root,
    jobs_root,
    jobs_dir,
    artifacts_dir,
    ensure_dirs,
    write_job,
    find_job,
    JOB_STATUS_QUEUED,
    JOB_STATUS_RUNNING,
    JOB_STATUS_DONE,
    JOB_STATUS_FAILED,
    JOB_STATUSES,
    log,
)

# === ENGINE CONFIGURATION ===
ENGINE_NAME = "mercurio"          # e.g. "vesta" or "saturno"
VERSION = "1.0.0"                # engine version string

# resolved paths
ENGINE_DIR = engine_root(ENGINE_NAME)
JOBS_ROOT = jobs_root(ENGINE_NAME)
ARTIFACTS_DIR = artifacts_dir(ENGINE_NAME)


def _list_queued_jobs() -> List[str]:
    """List job IDs in the queued folder."""
    q = jobs_dir(ENGINE_NAME, JOB_STATUS_QUEUED)
    if not q.exists():
        return []
    return [p.stem for p in q.glob("*.json")]


# ====================================================================
# FastAPI application
# ====================================================================

app = FastAPI(title=f"Aurion {ENGINE_NAME.title()} Engine", version=VERSION)
ensure_dirs(ARTIFACTS_DIR)

def init_dirs():
    """Initialize all job status directories and artifacts directory."""
    ensure_dirs(*[jobs_dir(ENGINE_NAME, s) for s in JOB_STATUSES])
    ensure_dirs(ARTIFACTS_DIR)
    log(f"[{ENGINE_NAME.upper()}] initialized: data_dir={ENGINE_DIR}")


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_dirs()
    yield


app.router.lifespan_context = lifespan


app.mount("/mercurio/artifacts", StaticFiles(directory=str(ARTIFACTS_DIR)), name="mercurio_artifacts")


# ====================================================================
# Federation endpoints (central model integration)
# ====================================================================

from apps.core.contracts import DisciplineLoadRequest, DisciplineLoadResponse, DisciplinePublishRequest, DisciplinePublishResponse, DisciplineDelta
from apps.core.federation import load_discipline_data, publish_discipline_delta


@app.post("/mercurio/projects/{project_id}/publish", response_model=DisciplinePublishResponse)
async def mercurio_publish_delta(project_id: str):
    """Publish Mercurio import data as delta to central model."""
    try:
        latest_manifest = _latest_import_manifest()
        delta_payload: Dict[str, Any] = {}
        if latest_manifest:
            delta_payload = {
                "import_id": latest_manifest.import_id,
                "filename": latest_manifest.filename,
                "convert_status": latest_manifest.convert_status,
                "conversion_profile": latest_manifest.conversion_profile,
                "glb_public_url": latest_manifest.glb_public_url,
                "glb_metadata_path": latest_manifest.glb_metadata_path,
                "manifest_path": latest_manifest.manifest_path,
                "entity_counts": latest_manifest.entities_count.model_dump(),
                "bbox": latest_manifest.bbox.model_dump() if latest_manifest.bbox else None,
                "metadata_preserved": latest_manifest.metadata_preserved,
            }

        delta = DisciplineDelta(
            discipline="mercurio",
            revision_id="",
            operations=[],
            created_at=_now_iso(),
            created_by="mercurio",
            timestamp=_now_iso(),
            delta_payload=delta_payload,
        )

        request = DisciplinePublishRequest(
            project_id=project_id,
            discipline="mercurio",
            delta=delta
        )

        response = publish_discipline_delta(request)
        return response

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to publish Mercurio delta: {str(e)}")


@app.post("/mercurio/projects/{project_id}/load", response_model=DisciplineLoadResponse)
async def mercurio_load_from_central(project_id: str):
    """Load discipline data from central model (for IFC export)."""
    try:
        request = DisciplineLoadRequest(
            project_id=project_id,
            discipline="mercurio",
            include_geometry=True  # Mercurio needs geometry for IFC export
        )

        response = load_discipline_data(request)
        return response

    except Exception as e:
        raise HTTPException(status_code=404 if "not found" in str(e).lower() else 500,
                          detail=f"Failed to load Mercurio data: {str(e)}")


# ====================================================================
# Standard endpoints (health, capabilities, info)
# ====================================================================

@app.get("/capabilities")
async def capabilities():
    """List all capabilities and routes for this engine."""
    return {
        "service": f"engine_{ENGINE_NAME}",
        "version": VERSION,
        "ts": _now_iso(),
        "routes": [
            f"/{ENGINE_NAME}/health (GET)",
            f"/{ENGINE_NAME}/capabilities (GET)",
            f"/{ENGINE_NAME}/info (GET)",
            f"/{ENGINE_NAME}/jobs/submit (POST)",
            f"/{ENGINE_NAME}/jobs/{{job_id}} (GET)",
            f"/{ENGINE_NAME}/jobs/queue (GET)",
            f"/{ENGINE_NAME}/import/ifc (POST)",
            f"/{ENGINE_NAME}/import/dwg (POST)",
            f"/{ENGINE_NAME}/import/dxf (POST)",
            f"/{ENGINE_NAME}/import/dwf (POST)",
            f"/{ENGINE_NAME}/import/skp (POST)",
            f"/{ENGINE_NAME}/import/rvt (POST)",
            f"/{ENGINE_NAME}/imports/{{import_id}} (GET)",
            f"/{ENGINE_NAME}/imports/{{import_id}}/manifest (GET)",
            f"/{ENGINE_NAME}/imports/{{import_id}}/summary (GET)",
            "/tools/mercurio/convert (POST)",
            "/tools/mercurio/status (GET)",
        ],
        "data_dir": str(ENGINE_DIR),
        "artifacts_dir": str(ARTIFACTS_DIR),
    }


@app.get(f"/{ENGINE_NAME}/health")
async def health():
    """Health check endpoint."""
    return {"ok": True, "ts": _now_iso()}


@app.get(f"/{ENGINE_NAME}/capabilities")
async def engine_capabilities():
    """Engine-scoped capabilities endpoint."""
    return await capabilities()


@app.get(f"/{ENGINE_NAME}/version")
async def version():
    """Return engine version."""
    return {"service": f"engine_{ENGINE_NAME}", "version": VERSION, "ts": _now_iso()}


@app.get(f"/{ENGINE_NAME}/info")
async def info():
    """Return engine information and configuration."""
    return {
        "service": f"engine_{ENGINE_NAME}",
        "version": VERSION,
        "ts": _now_iso(),
        "data_dir": str(ENGINE_DIR),
        "artifacts_dir": str(ARTIFACTS_DIR),
        "jobs_dir": str(JOBS_ROOT),
    }


# ====================================================================
# Job-related schemas and endpoints
# ====================================================================

class SubmitJobIn(BaseModel):
    kind: str = "noop"
    data: Optional[Dict[str, Any]] = None


@app.post(f"/{ENGINE_NAME}/jobs/submit")
async def submit_job(inp: SubmitJobIn):
    """Submit a new job to the queue."""
    job_id = str(uuid.uuid4())

    # Base job metadata
    job: Dict[str, Any] = {
        "job_id": job_id,
        "status": JOB_STATUS_QUEUED,
        "created_at": _now_iso(),
        "kind": inp.kind,
    }

    job_path = write_job(ENGINE_NAME, job_id, job, status=JOB_STATUS_QUEUED)
    log(f"[{ENGINE_NAME.upper()}] queued job: {job_id}")
    return {"ok": True, "job_id": job_id, "ts": _now_iso()}


@app.get(f"/{ENGINE_NAME}/jobs/{{job_id}}")
async def get_job(job_id: str):
    """Get job status by ID."""
    result = find_job(ENGINE_NAME, job_id)
    if result is None:
        raise HTTPException(status_code=404, detail="job not found")
    status, path, job = result
    job["status"] = status
    if status != JOB_STATUS_DONE:
        job.pop("manifest", None)
    return job


@app.get(f"/{ENGINE_NAME}/jobs/queue")
async def get_queue():
    """List currently queued jobs."""
    queued = _list_queued_jobs()
    return {"queued_jobs": queued, "count": len(queued), "ts": _now_iso()}


# ====================================================================
# Mercurio-specific schemas
# ====================================================================

class EntityCount(BaseModel):
    IfcWall: int = 0
    IfcSlab: int = 0
    IfcDoor: int = 0
    IfcWindow: int = 0
    other: int = 0


class BBox(BaseModel):
    x_min: float
    y_min: float
    z_min: float
    x_max: float
    y_max: float
    z_max: float


class ImportManifest(BaseModel):
    import_id: str
    filename: str
    bytes: int
    created_at: str
    entities_count: EntityCount
    bbox: Optional[BBox] = None
    parser: str = "lightweight"  # "lightweight" or "ifcopenshell"
    notes: List[str] = []
    ifc_path: Optional[str] = None
    source_path: Optional[str] = None
    manifest_path: Optional[str] = None
    glb_path: Optional[str] = None
    glb_filename: Optional[str] = None
    glb_public_url: Optional[str] = None
    glb_metadata_path: Optional[str] = None
    convert_status: str = "pending"
    converted_at: Optional[str] = None
    conversion_profile: str = "proxy"
    metadata_preserved: Dict[str, Any] = {}
    conversion_notes: List[str] = []
    source_format: str = "ifc"
    import_profile: str = "ifc_authoring_bridge"
    normalized_pipeline: List[str] = Field(
        default_factory=lambda: [
            "import_file",
            "normalize_geometry",
            "map_to_aurion_objects",
            "attach_metadata",
            "enable_editing_in_vesta",
        ]
    )
    editable_entities: List[Dict[str, Any]] = Field(default_factory=list)
    drawing_base_entities: List[Dict[str, Any]] = Field(default_factory=list)
    readonly_entities: List[Dict[str, Any]] = Field(default_factory=list)
    catalog_candidates: List[str] = Field(default_factory=list)
    inheritance_chain: List[str] = Field(
        default_factory=lambda: [
            "ifc_class",
            "aurion_category",
            "discipline",
            "material",
            "sinapi",
            "rules",
        ]
    )
    editing_readiness: Dict[str, Any] = Field(default_factory=dict)


class ImportResponse(BaseModel):
    ok: bool
    import_id: str
    filename: str
    bytes: int
    ts: str


class ImportFromTextInput(BaseModel):
    filename: str
    ifc_content: str


class MercurioConvertRequest(BaseModel):
    src_path: str
    dst_path: str
    fmt: str = "glb"
    options: Dict[str, Any] = {}


# Explicit rebuild avoids edge cases when the module is loaded dynamically in tests.
for _model in (EntityCount, BBox, ImportManifest, ImportResponse, ImportFromTextInput, MercurioConvertRequest):
    _model.model_rebuild()


# ====================================================================
# Mercurio helper functions
# ====================================================================

IMPORTS_DIR = ENGINE_DIR / "imports"
REFERENCE_FORMATS = {"dwg", "dxf", "dwf", "skp", "rvt"}
DRAWING_REFERENCE_FORMATS = {"dwg", "dxf", "dwf"}


def ensure_imports_dir():
    """Ensure imports directory exists."""
    IMPORTS_DIR.mkdir(parents=True, exist_ok=True)


def _import_manifest_path(import_id: str) -> Path:
    return IMPORTS_DIR / f"{import_id}.json"


def _import_ifc_path(import_id: str) -> Path:
    return IMPORTS_DIR / f"{import_id}.ifc"


def _import_source_path(import_id: str, filename: str) -> Path:
    suffix = Path(filename).suffix.lower() or ".bin"
    return IMPORTS_DIR / f"{import_id}{suffix}"


def _default_glb_path(import_id: str) -> Path:
    return ARTIFACTS_DIR / f"{import_id}.glb"


def _default_glb_metadata_path(import_id: str) -> Path:
    return ARTIFACTS_DIR / f"{import_id}.metadata.json"


def _default_glb_public_url(import_id: str) -> str:
    return f"/mercurio/artifacts/{_default_glb_path(import_id).name}"


def _normalize_ifc_filename(filename: Optional[str]) -> str:
    """
    Normalize IFC filename to a safe basename and ensure `.ifc` suffix.
    """
    safe_name = Path((filename or "unnamed.ifc").strip() or "unnamed.ifc").name
    if not safe_name.lower().endswith(".ifc"):
        safe_name = f"{safe_name}.ifc"
    return safe_name


def _normalize_source_filename(filename: Optional[str], expected_format: str) -> str:
    safe_name = Path((filename or f"unnamed.{expected_format}").strip() or f"unnamed.{expected_format}").name
    if not safe_name.lower().endswith(f".{expected_format}"):
        safe_name = f"{Path(safe_name).stem}.{expected_format}"
    return safe_name


def _validate_ifc_bytes(ifc_bytes: bytes) -> None:
    """Basic payload validation to avoid empty/garbage imports."""
    if not ifc_bytes:
        raise HTTPException(status_code=400, detail="IFC payload is empty")

    sample = ifc_bytes[:4096].decode("utf-8", errors="ignore").upper()
    if "ISO-10303-21" not in sample and "IFC" not in sample:
        raise HTTPException(status_code=400, detail="Invalid IFC payload: IFC signature not detected")


def _validate_reference_bytes(file_bytes: bytes, source_format: str) -> None:
    if not file_bytes:
        raise HTTPException(status_code=400, detail=f"{source_format.upper()} payload is empty")
    if len(file_bytes) < 16:
        raise HTTPException(status_code=400, detail=f"{source_format.upper()} payload is too small to index safely")


def _bbox_metrics(bbox: Optional[BBox]) -> Dict[str, float]:
    if not bbox:
        return {}
    width = round(float(bbox.x_max - bbox.x_min), 3)
    depth = round(float(bbox.y_max - bbox.y_min), 3)
    height = round(float(bbox.z_max - bbox.z_min), 3)
    if width <= 0 or depth <= 0 or height <= 0:
        return {}
    if width > 200.0 or depth > 200.0 or height > 80.0:
        return {}
    return {
        "width_m": width,
        "depth_m": depth,
        "height_m": height,
        "footprint_m2": round(max(width, 0.0) * max(depth, 0.0), 3),
    }


def _entity_bridge_spec(
    *,
    count: int,
    ifc_class: str,
    aurion_category: str,
    discipline: str,
    editable_as: str,
) -> Optional[Dict[str, Any]]:
    if count <= 0:
        return None
    return {
        "ifc_class": ifc_class,
        "count": count,
        "aurion_category": aurion_category,
        "discipline": discipline,
        "editable_as": editable_as,
        "inherits": ["ifc_class", "material", "sinapi", "rules"],
    }


def _derive_reference_semantics(source_format: str, byte_count: int) -> Dict[str, Any]:
    size_mb = round(max(0.0, float(byte_count)) / (1024.0 * 1024.0), 3)
    drawing_base_entities: List[Dict[str, Any]] = []
    readonly_entities: List[Dict[str, Any]] = []
    catalog_candidates: List[str] = []
    import_profile = f"{source_format}_reference_overlay"
    status = "reference_ready"
    notes = [
        f"Source format {source_format.upper()} indexed as a first-class project reference.",
        "Reference pipeline normalized to import -> reference normalization -> authoring overlay -> provenance attachment.",
    ]

    if source_format in DRAWING_REFERENCE_FORMATS:
        drawing_base_entities.append(
            {
                "kind": "cad_reference",
                "format": source_format.upper(),
                "count": 1,
                "handling": "drawing_base_locked_overlay",
                "note": "Use as locked base for tracing walls, openings, floors and roofs.",
            }
        )
        readonly_entities.append(
            {
                "kind": "cad_layer_metadata",
                "count": 1,
                "handling": "readonly_context",
                "note": "Native CAD layer semantics remain attached as provenance until a richer parser is connected.",
            }
        )
        catalog_candidates = ["wall", "door", "window", "grid", "room"]
        notes.append("DWG/DXF/DWF references stay locked by default while Vesta authoring happens on top of the imported base.")
    elif source_format == "skp":
        import_profile = "skp_context_bridge"
        status = "hybrid_ready"
        drawing_base_entities.append(
            {
                "kind": "skp_reference_context",
                "format": "SKP",
                "count": 1,
                "handling": "drawing_base_and_context",
                "note": "SketchUp geometry is treated as editable-adjacent context for authoring and catalog promotion reviews.",
            }
        )
        readonly_entities.append(
            {
                "kind": "skp_components",
                "count": 1,
                "handling": "readonly_context",
                "note": "Groups and components remain tracked as provenance until semantic promotion is requested.",
            }
        )
        catalog_candidates = ["furniture", "interior", "door", "window", "vegetation"]
        notes.append("SKP references support draw-over workflows and selective promotion to Aurion catalog families.")
    elif source_format == "rvt":
        import_profile = "rvt_safe_reference_bridge"
        drawing_base_entities.append(
            {
                "kind": "revit_reference_model",
                "format": "RVT",
                "count": 1,
                "handling": "drawing_base_and_roundtrip_queue",
                "note": "RVT enters Aurion as a locked reference while safe IFC/GLB roundtrip remains auditable.",
            }
        )
        readonly_entities.append(
            {
                "kind": "revit_categories",
                "count": 1,
                "handling": "readonly_context",
                "note": "Native Revit categories remain attached as provenance metadata for downstream reviews.",
            }
        )
        catalog_candidates = ["wall", "slab", "door", "window", "family"]
        notes.append("RVT references favor conservative overlay workflows so authoring can proceed without forcing lossy roundtrip edits.")
    else:
        drawing_base_entities.append(
            {
                "kind": "generic_reference",
                "format": source_format.upper(),
                "count": 1,
                "handling": "drawing_base_locked_overlay",
                "note": "Imported as a generic locked reference.",
            }
        )
        notes.append("Reference imported with generic handling because no dedicated profile was available.")

    editing_readiness = {
        "status": status,
        "editable_entity_count": 0,
        "drawing_base_count": len(drawing_base_entities),
        "readonly_entity_count": sum(int(item.get("count") or 0) for item in readonly_entities),
        "supported_ratio": 1.0 if drawing_base_entities else 0.0,
        "next_step": "/vesta/scene/from_reference_import",
        "reference_mode": "locked_base",
        "source_size_mb": size_mb,
        "adjacent_safe_paths": {
            "trace_over_reference": "Author walls, openings, floors and roofs above the locked base.",
            "lock_toggle": "Keep the reference locked except during alignment and calibration adjustments.",
            "semantic_promotion": "Promote selected geometry to editable BIM objects only after review.",
        },
    }

    return {
        "source_format": source_format,
        "import_profile": import_profile,
        "normalized_pipeline": [
            "import_file",
            "normalize_reference",
            "map_to_reference_overlay",
            "attach_metadata",
            "enable_authoring_overlay_in_vesta",
        ],
        "editable_entities": [],
        "drawing_base_entities": drawing_base_entities,
        "readonly_entities": readonly_entities,
        "catalog_candidates": catalog_candidates,
        "inheritance_chain": [
            "source_format",
            "reference_role",
            "discipline",
            "material",
            "sinapi",
            "rules",
        ],
        "editing_readiness": editing_readiness,
        "notes": notes,
    }


def _derive_import_semantics(filename: str, entities: EntityCount, bbox: Optional[BBox], byte_count: int = 0) -> Dict[str, Any]:
    source_format = (Path(filename).suffix.lower().lstrip(".") or "ifc").lower()
    if source_format in REFERENCE_FORMATS:
        return _derive_reference_semantics(source_format, byte_count)

    bbox_metrics = _bbox_metrics(bbox)
    editable_entities = [
        item
        for item in (
            _entity_bridge_spec(
                count=entities.IfcWall,
                ifc_class="IfcWall",
                aurion_category="wall",
                discipline="vesta",
                editable_as="wall",
            ),
            _entity_bridge_spec(
                count=entities.IfcSlab,
                ifc_class="IfcSlab",
                aurion_category="slab",
                discipline="vesta",
                editable_as="slab",
            ),
            _entity_bridge_spec(
                count=entities.IfcDoor,
                ifc_class="IfcDoor",
                aurion_category="door",
                discipline="vesta",
                editable_as="hosted_opening",
            ),
            _entity_bridge_spec(
                count=entities.IfcWindow,
                ifc_class="IfcWindow",
                aurion_category="window",
                discipline="vesta",
                editable_as="hosted_opening",
            ),
        )
        if item
    ]
    drawing_base_entities: List[Dict[str, Any]] = []
    if bbox_metrics:
        drawing_base_entities.append(
            {
                "kind": "import_bbox",
                "handling": "drawing_base_and_context",
                "bbox": bbox_metrics,
                "note": "Bounding box reused to seed safe Vesta proxy geometry and scene framing.",
            }
        )
    readonly_entities: List[Dict[str, Any]] = []
    if entities.other > 0:
        readonly_entities.append(
            {
                "kind": "unsupported_ifc_entities",
                "count": entities.other,
                "handling": "readonly_context",
                "note": "Unsupported IFC classes remain tracked in Mercurio manifest/proxy metadata.",
            }
        )

    supported_count = sum(int(item.get("count") or 0) for item in editable_entities)
    total_count = supported_count + int(entities.other or 0)
    catalog_candidates = sorted({str(item.get("aurion_category") or "") for item in editable_entities if item.get("aurion_category")})
    editing_readiness = {
        "status": "ready" if supported_count > 0 else "blocked",
        "editable_entity_count": supported_count,
        "drawing_base_count": len(drawing_base_entities),
        "readonly_entity_count": sum(int(item.get("count") or 0) for item in readonly_entities),
        "supported_ratio": round((supported_count / total_count), 4) if total_count else 0.0,
        "next_step": "/vesta/scene/from_mercurio_import" if supported_count > 0 else "inspect_manifest",
        "adjacent_safe_paths": {
            "ifc": "Editable BIM proxies in Vesta.",
            "dwg_dxf": "Use as drawing base or convert to IFC before BIM promotion.",
            "dwf": "Use as review-grade drawing base or convert to IFC before BIM promotion.",
            "skp": "Convert to GLB/IFC context and selectively promote editable objects.",
            "rvt": "Roundtrip through IFC/GLB bridge while preserving provenance metadata.",
        },
    }
    notes = [
        f"Source format {source_format.upper()} routed through canonical Mercurio -> Vesta bridge.",
        "Import pipeline normalized to import -> geometry normalization -> object mapping -> metadata attachment -> Vesta editing.",
    ]
    if bbox_metrics:
        notes.append(
            "Bounding box detected for safe proxy placement "
            f"({bbox_metrics['width_m']}m x {bbox_metrics['depth_m']}m footprint)."
        )
    if readonly_entities:
        notes.append("Some imported IFC classes remain readonly until a richer semantic mapper is available.")
    return {
        "source_format": source_format,
        "import_profile": "ifc_authoring_bridge",
        "normalized_pipeline": [
            "import_file",
            "normalize_geometry",
            "map_to_aurion_objects",
            "attach_metadata",
            "enable_editing_in_vesta",
        ],
        "editable_entities": editable_entities,
        "drawing_base_entities": drawing_base_entities,
        "readonly_entities": readonly_entities,
        "catalog_candidates": catalog_candidates,
        "inheritance_chain": [
            "ifc_class",
            "aurion_category",
            "discipline",
            "material",
            "sinapi",
            "rules",
        ],
        "editing_readiness": editing_readiness,
        "notes": notes,
    }


def parse_ifc_lightweight(ifc_content: str) -> tuple:
    """
    Lightweight IFC parsing using string scanning.
    Returns: (entities_count, bbox, notes)
    """
    entities = EntityCount()
    notes: List[str] = []
    bbox = None
    
    # Count entity types (case-insensitive to support IFC exports with uppercase entity names)
    ifc_lower = ifc_content.lower()
    entities.IfcWall = ifc_lower.count("ifcwall(")
    entities.IfcSlab = ifc_lower.count("ifcslab(")
    entities.IfcDoor = ifc_lower.count("ifcdoor(")
    entities.IfcWindow = ifc_lower.count("ifcwindow(")
    
    # Try to count other IFc entities for debugging
    other_match = len(re.findall(r"#\d+\s*=\s*Ifc\w+\(", ifc_content))
    total_counted = entities.IfcWall + entities.IfcSlab + entities.IfcDoor + entities.IfcWindow
    entities.other = max(0, other_match - total_counted)
    
    # Try basic coordinate extraction (simple float pattern)
    # Most IFC files have coordinates like: (0.0, 0.0, 0.0)
    coords = []
    for match in re.finditer(r'[-+]?\d+\.?\d*(?:[eE][-+]?\d+)?', ifc_content[:10000]):  # scan first 10KB
        try:
            coords.append(float(match.group()))
        except:
            pass
    
    if len(coords) >= 3:
        # Assume every 3 consecutive floats might be xyz
        xs, ys, zs = [], [], []
        for i in range(0, len(coords) - 2, 3):
            xs.append(coords[i])
            ys.append(coords[i + 1])
            zs.append(coords[i + 2])
        
        if xs and ys and zs:
            bbox = BBox(
                x_min=min(xs),
                y_min=min(ys),
                z_min=min(zs),
                x_max=max(xs),
                y_max=max(ys),
                z_max=max(zs),
            )
    
    notes.append(f"Parsed {total_counted + entities.other} entities (lightweight scan)")
    if not bbox:
        notes.append("Could not extract bbox from file")
    
    return entities, bbox, notes


def save_import(import_id: str, filename: str, ifc_content: bytes):
    """Save IFC file and create manifest."""
    ensure_imports_dir()
    
    # Save IFC file
    ifc_path = _import_ifc_path(import_id)
    ifc_path.write_bytes(ifc_content)
    
    # Parse lightweight
    ifc_text = ifc_content.decode("utf-8", errors="ignore")
    entities, bbox, notes = parse_ifc_lightweight(ifc_text)
    semantics = _derive_import_semantics(filename, entities, bbox, byte_count=len(ifc_content))
    notes = notes + list(semantics.get("notes") or [])

    # Create manifest
    manifest = ImportManifest(
        import_id=import_id,
        filename=filename,
        bytes=len(ifc_content),
        created_at=_now_iso(),
        entities_count=entities,
        bbox=bbox,
        notes=notes,
        ifc_path=str(ifc_path),
        source_path=str(ifc_path),
        manifest_path=str(_import_manifest_path(import_id)),
        glb_path=str(_default_glb_path(import_id)),
        glb_filename=_default_glb_path(import_id).name,
        glb_public_url=_default_glb_public_url(import_id),
        glb_metadata_path=str(_default_glb_metadata_path(import_id)),
        convert_status="pending",
        conversion_profile="proxy_pending",
        metadata_preserved={},
        conversion_notes=["GLB conversion not requested yet."],
        source_format=str(semantics.get("source_format") or "ifc"),
        import_profile=str(semantics.get("import_profile") or "ifc_authoring_bridge"),
        normalized_pipeline=list(semantics.get("normalized_pipeline") or []),
        editable_entities=list(semantics.get("editable_entities") or []),
        drawing_base_entities=list(semantics.get("drawing_base_entities") or []),
        readonly_entities=list(semantics.get("readonly_entities") or []),
        catalog_candidates=list(semantics.get("catalog_candidates") or []),
        inheritance_chain=list(semantics.get("inheritance_chain") or []),
        editing_readiness=dict(semantics.get("editing_readiness") or {}),
    )
    
    # Save manifest JSON
    manifest_path = _import_manifest_path(import_id)
    manifest_path.write_text(
        json.dumps(manifest.model_dump(), indent=2),
        encoding="utf-8"
    )
    
    log(f"[MERCURIO] saved import: {import_id} ({len(ifc_content)} bytes)")
    return manifest


def load_import_manifest(import_id: str) -> Optional[ImportManifest]:
    """Load manifest JSON by import_id."""
    ensure_imports_dir()
    manifest_path = _import_manifest_path(import_id)
    
    if not manifest_path.exists():
        return None
    
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        return ImportManifest(**data)
    except Exception as e:
        log(f"[MERCURIO] Error loading manifest {import_id}: {e}")
        return None


def get_import_file_path(import_id: str) -> Optional[Path]:
    """Get IFC file path if exists."""
    ensure_imports_dir()
    manifest = load_import_manifest(import_id)
    if manifest and manifest.source_path:
        source_path = Path(manifest.source_path)
        if source_path.exists():
            return source_path
    ifc_path = _import_ifc_path(import_id)
    if ifc_path.exists():
        return ifc_path
    return None


def _save_manifest(manifest: ImportManifest) -> None:
    manifest_path = _import_manifest_path(manifest.import_id)
    manifest.manifest_path = str(manifest_path)
    if manifest.glb_filename and not manifest.glb_public_url:
        manifest.glb_public_url = f"/mercurio/artifacts/{manifest.glb_filename}"
    manifest_path.write_text(json.dumps(manifest.model_dump(), indent=2), encoding="utf-8")


def _latest_import_manifest() -> Optional[ImportManifest]:
    """Return the most recent Mercurio import manifest, if any."""
    ensure_imports_dir()
    manifests: List[ImportManifest] = []
    for manifest_path in IMPORTS_DIR.glob("*.json"):
        try:
            manifests.append(ImportManifest(**json.loads(manifest_path.read_text(encoding="utf-8"))))
        except Exception:
            continue
    if not manifests:
        return None
    manifests.sort(key=lambda item: item.created_at, reverse=True)
    return manifests[0]


def _get_import_id_for_src(src_path: Path) -> Optional[str]:
    import_id = src_path.stem
    return import_id if load_import_manifest(import_id) else None


def _box_mesh(
    extents: Tuple[float, float, float],
    translation: Tuple[float, float, float],
) -> "trimesh.Trimesh":
    mesh = trimesh.creation.box(extents=extents)
    mesh.apply_translation(translation)
    return mesh


def _build_proxy_scene(manifest: ImportManifest) -> "trimesh.Scene":
    if trimesh is None:
        raise RuntimeError("trimesh is not available for GLB conversion")

    counts = manifest.entities_count
    bbox = manifest.bbox
    size_x = max(4.0, abs(float(bbox.x_max - bbox.x_min)) if bbox else 12.0)
    size_y = max(4.0, abs(float(bbox.y_max - bbox.y_min)) if bbox else 8.0)
    size_z = max(3.0, abs(float(bbox.z_max - bbox.z_min)) if bbox else 3.0)
    span = max(2.0, size_x / 4.0)

    scene = trimesh.Scene()
    items: List[Tuple[str, "trimesh.Trimesh"]] = []

    for index in range(max(1, min(16, counts.IfcWall or 0))):
        items.append((
            f"wall_{index}",
            _box_mesh((span, 0.18, size_z), (index * (span + 0.5), 0.0, size_z * 0.5)),
        ))

    for index in range(max(1, min(8, counts.IfcSlab or 0))):
        items.append((
            f"slab_{index}",
            _box_mesh((size_x * 0.4, size_y * 0.35, 0.16), (index * 1.5, size_y * 0.6, 0.08)),
        ))

    for index in range(max(1, min(8, counts.IfcDoor or 0))):
        items.append((
            f"door_{index}",
            _box_mesh((0.9, 0.08, 2.1), (index * 1.4, -size_y * 0.4, 1.05)),
        ))

    for index in range(max(1, min(8, counts.IfcWindow or 0))):
        items.append((
            f"window_{index}",
            _box_mesh((1.2, 0.08, 1.0), (index * 1.6, size_y * 0.2, 1.5)),
        ))

    if not items:
        items.append(("ifc_proxy", _box_mesh((2.0, 2.0, 2.0), (0.0, 0.0, 1.0))))

    for name, mesh in items:
        scene.add_geometry(mesh, node_name=name, geom_name=name)
    return scene


def _build_glb_enrichment_metadata(manifest: ImportManifest, dst_path: Path) -> Dict[str, Any]:
    """Build safe metadata preserved alongside the enriched proxy GLB."""
    return {
        "schema": "aurion.mercurio.glb_enriched.v1",
        "import_id": manifest.import_id,
        "filename": manifest.filename,
        "created_at": manifest.created_at,
        "converted_at": _now_iso(),
        "ifc_path": manifest.ifc_path,
        "source_path": manifest.source_path or manifest.ifc_path,
        "glb_path": str(dst_path),
        "glb_public_url": f"/mercurio/artifacts/{dst_path.name}",
        "entity_counts": manifest.entities_count.model_dump(),
        "bbox": manifest.bbox.model_dump() if manifest.bbox else None,
        "parser": manifest.parser,
        "notes": list(manifest.notes or []),
    }


def _convert_import_to_glb(src_path: Path, dst_path: Path) -> Dict[str, Any]:
    if not src_path.exists():
        raise FileNotFoundError(f"IFC source not found: {src_path}")

    if dst_path.suffix.lower() != ".glb":
        raise ValueError("Only GLB output is supported")

    import_id = _get_import_id_for_src(src_path)
    manifest = load_import_manifest(import_id) if import_id else None
    if not manifest:
        raise ValueError("Mercurio import manifest not found for source file")

    dst_path.parent.mkdir(parents=True, exist_ok=True)
    scene = _build_proxy_scene(manifest)
    metadata = _build_glb_enrichment_metadata(manifest, dst_path)
    scene.metadata.update({"aurion_ifc": metadata, "extras": metadata})
    exported = scene.export(file_type="glb")
    if isinstance(exported, str):
        exported_bytes = exported.encode("utf-8")
    else:
        exported_bytes = bytes(exported)
    dst_path.write_bytes(exported_bytes)
    metadata_path = _default_glb_metadata_path(manifest.import_id)
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    manifest.glb_path = str(dst_path)
    manifest.glb_filename = dst_path.name
    manifest.glb_public_url = f"/mercurio/artifacts/{dst_path.name}"
    manifest.glb_metadata_path = str(metadata_path)
    manifest.convert_status = "done"
    manifest.converted_at = _now_iso()
    manifest.conversion_profile = "glb_enriched_proxy"
    manifest.metadata_preserved = metadata
    manifest.conversion_notes = [
        "Enriched proxy GLB generated from Mercurio import manifest.",
        "IFC manifest metadata preserved in GLB extras when supported and in sidecar JSON.",
        "Geometry remains approximate and intended for viewer/bootstrap feedback.",
    ]
    _save_manifest(manifest)

    return {
        "ok": True,
        "ts": _now_iso(),
        "import_id": manifest.import_id,
        "src_path": str(src_path),
        "dst_path": str(dst_path),
        "bytes_written": len(exported_bytes),
        "manifest": manifest.model_dump(),
    }


def save_reference_import(import_id: str, filename: str, file_content: bytes, source_format: str) -> ImportManifest:
    """Save a non-IFC reference import and create a manifest for Vesta overlay workflows."""
    ensure_imports_dir()
    source_path = _import_source_path(import_id, filename)
    source_path.write_bytes(file_content)

    entities = EntityCount()
    semantics = _derive_import_semantics(filename, entities, None, byte_count=len(file_content))
    manifest = ImportManifest(
        import_id=import_id,
        filename=filename,
        bytes=len(file_content),
        created_at=_now_iso(),
        entities_count=entities,
        bbox=None,
        parser="reference_manifest",
        notes=list(semantics.get("notes") or []),
        ifc_path=None,
        source_path=str(source_path),
        manifest_path=str(_import_manifest_path(import_id)),
        glb_path=str(_default_glb_path(import_id)),
        glb_filename=_default_glb_path(import_id).name,
        glb_public_url=_default_glb_public_url(import_id),
        glb_metadata_path=str(_default_glb_metadata_path(import_id)),
        convert_status="pending",
        conversion_profile="reference_only_pending",
        metadata_preserved={
            "reference_role": "locked_base",
            "source_size_bytes": len(file_content),
        },
        conversion_notes=[
            f"{source_format.upper()} imported as a reference/base overlay.",
            "Semantic promotion remains optional and should be requested explicitly after review.",
        ],
        source_format=str(semantics.get("source_format") or source_format),
        import_profile=str(semantics.get("import_profile") or f"{source_format}_reference_overlay"),
        normalized_pipeline=list(semantics.get("normalized_pipeline") or []),
        editable_entities=list(semantics.get("editable_entities") or []),
        drawing_base_entities=list(semantics.get("drawing_base_entities") or []),
        readonly_entities=list(semantics.get("readonly_entities") or []),
        catalog_candidates=list(semantics.get("catalog_candidates") or []),
        inheritance_chain=list(semantics.get("inheritance_chain") or []),
        editing_readiness=dict(semantics.get("editing_readiness") or {}),
    )
    _save_manifest(manifest)
    log(f"[MERCURIO] saved reference import: {import_id} ({source_format}, {len(file_content)} bytes)")
    return manifest


async def _handle_reference_import(file: Optional[UploadFile], expected_format: str) -> Dict[str, Any]:
    if not file:
        raise HTTPException(status_code=400, detail=f"{expected_format.upper()} file is required")

    import_id = str(uuid.uuid4())
    final_filename = _normalize_source_filename(file.filename or f"unnamed.{expected_format}", expected_format)
    file_bytes = await file.read()
    _validate_reference_bytes(file_bytes, expected_format)
    manifest = save_reference_import(import_id, final_filename, file_bytes, expected_format)

    response = ImportResponse(
        ok=True,
        import_id=import_id,
        filename=final_filename,
        bytes=len(file_bytes),
        ts=_now_iso(),
    ).model_dump()
    response["manifest"] = manifest.model_dump()
    response["next"] = {
        "open_model_endpoint": "/vesta/scene/from_reference_import",
        "payload": {"import_id": import_id, "level_id": "L1"},
        "pipeline": manifest.normalized_pipeline,
        "editing_readiness": manifest.editing_readiness,
    }
    response["import_matrix"] = {
        "editable_entities": manifest.editable_entities,
        "drawing_base_entities": manifest.drawing_base_entities,
        "readonly_entities": manifest.readonly_entities,
        "catalog_candidates": manifest.catalog_candidates,
    }
    return response


# ====================================================================
# Engine-specific routes
# ====================================================================

@app.post(f"/{ENGINE_NAME}/import/ifc")
async def import_ifc_endpoint(
    file: Optional[UploadFile] = File(None),
    filename: Optional[str] = None,
    ifc_content: Optional[str] = None,
):
    """
    Import IFC file.
    
    Accepts either:
    1. multipart/form-data with file upload
    2. text/plain body with ifc_content and filename in query params
    """
    try:
        import_id = str(uuid.uuid4())
        ifc_bytes = None
        final_filename = None
        
        # Case 1: File upload
        if file:
            final_filename = file.filename or "unnamed.ifc"
            ifc_bytes = await file.read()
        
        # Case 2: Raw text content
        elif ifc_content and filename:
            final_filename = filename
            ifc_bytes = ifc_content.encode("utf-8")
        
        else:
            raise HTTPException(status_code=400, detail="Either file or (ifc_content + filename) required")

        final_filename = _normalize_ifc_filename(final_filename)
        _validate_ifc_bytes(ifc_bytes)

        manifest = save_import(import_id, final_filename, ifc_bytes)

        response = ImportResponse(
            ok=True,
            import_id=import_id,
            filename=final_filename,
            bytes=len(ifc_bytes),
            ts=_now_iso(),
        ).model_dump()
        response["manifest"] = manifest.model_dump()
        response["next"] = {
            "open_model_endpoint": "/vesta/scene/from_mercurio_import",
            "payload": {"import_id": import_id, "level_id": "L1"},
            "convert_endpoint": "/tools/mercurio/convert",
            "convert_payload": {
                "src_path": manifest.ifc_path,
                "dst_path": manifest.glb_path,
                "fmt": "glb",
                "options": {"import_id": import_id},
            },
            "pipeline": manifest.normalized_pipeline,
            "editing_readiness": manifest.editing_readiness,
        }
        response["import_matrix"] = {
            "editable_entities": manifest.editable_entities,
            "drawing_base_entities": manifest.drawing_base_entities,
            "readonly_entities": manifest.readonly_entities,
            "catalog_candidates": manifest.catalog_candidates,
        }
        return response

    except HTTPException:
        raise
    except Exception as e:
        log(f"[MERCURIO] Error in import_ifc: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@app.post(f"/{ENGINE_NAME}/import/dwg")
async def import_dwg_endpoint(file: Optional[UploadFile] = File(None)):
    return await _handle_reference_import(file, "dwg")


@app.post(f"/{ENGINE_NAME}/import/dxf")
async def import_dxf_endpoint(file: Optional[UploadFile] = File(None)):
    return await _handle_reference_import(file, "dxf")


@app.post(f"/{ENGINE_NAME}/import/dwf")
async def import_dwf_endpoint(file: Optional[UploadFile] = File(None)):
    return await _handle_reference_import(file, "dwf")


@app.post(f"/{ENGINE_NAME}/import/skp")
async def import_skp_endpoint(file: Optional[UploadFile] = File(None)):
    return await _handle_reference_import(file, "skp")


@app.post(f"/{ENGINE_NAME}/import/rvt")
async def import_rvt_endpoint(file: Optional[UploadFile] = File(None)):
    return await _handle_reference_import(file, "rvt")


@app.post(f"/{ENGINE_NAME}/importIFC")
async def import_ifc_endpoint_legacy(
    file: Optional[UploadFile] = File(None),
    filename: Optional[str] = None,
    ifc_content: Optional[str] = None,
):
    """
    Legacy alias kept for compatibility with older workflow docs/clients.
    """
    return await import_ifc_endpoint(file=file, filename=filename, ifc_content=ifc_content)


@app.get(f"/{ENGINE_NAME}/imports/{{import_id}}")
async def get_import(import_id: str):
    """Get import info (manifest) by ID."""
    manifest = load_import_manifest(import_id)
    if not manifest:
        raise HTTPException(status_code=404, detail=f"import {import_id} not found")
    
    return {
        "ok": True,
        "ts": _now_iso(),
        "import": manifest.model_dump(),
    }


@app.get(f"/{ENGINE_NAME}/imports/{{import_id}}/manifest")
async def get_import_manifest(import_id: str):
    """Get import manifest JSON by ID."""
    manifest = load_import_manifest(import_id)
    if not manifest:
        raise HTTPException(status_code=404, detail=f"import {import_id} not found")
    
    return {
        "ok": True,
        "ts": _now_iso(),
        "manifest": manifest.model_dump(),
    }


@app.get(f"/{ENGINE_NAME}/imports/{{import_id}}/summary")
async def get_import_summary(import_id: str):
    """Return a concise professional import summary for viewer and report consumers."""
    manifest = load_import_manifest(import_id)
    if not manifest:
        raise HTTPException(status_code=404, detail=f"import {import_id} not found")

    return {
        "ok": True,
        "ts": _now_iso(),
        "import_id": manifest.import_id,
        "filename": manifest.filename,
        "source_format": manifest.source_format,
        "import_profile": manifest.import_profile,
        "source_path": manifest.source_path or manifest.ifc_path,
        "editing_readiness": manifest.editing_readiness,
        "normalized_pipeline": manifest.normalized_pipeline,
        "editable_entities": manifest.editable_entities,
        "drawing_base_entities": manifest.drawing_base_entities,
        "readonly_entities": manifest.readonly_entities,
        "catalog_candidates": manifest.catalog_candidates,
        "next": {
            "ifc": "/vesta/scene/from_mercurio_import",
            "reference": "/vesta/scene/from_reference_import",
        },
    }


@app.post("/tools/mercurio/convert")
async def mercurio_convert(req: MercurioConvertRequest):
    """Convert a Mercurio IFC import into a proxy GLB artifact."""
    src_path = Path(req.src_path)
    dst_path = Path(req.dst_path)

    if req.fmt.lower() != "glb":
        raise HTTPException(status_code=400, detail="Only GLB conversion is supported")

    try:
        return _convert_import_to_glb(src_path, dst_path)
    except Exception as exc:
        import_id = _get_import_id_for_src(src_path)
        manifest = load_import_manifest(import_id) if import_id else None
        if manifest:
            manifest.convert_status = "failed"
            manifest.converted_at = _now_iso()
            manifest.conversion_notes = [str(exc)]
            _save_manifest(manifest)
        raise HTTPException(status_code=500, detail=f"Mercurio conversion failed: {exc}") from exc


@app.get("/tools/mercurio/status")
async def mercurio_convert_status():
    """Report Mercurio conversion status across known imports."""
    ensure_imports_dir()
    manifests: List[Dict[str, Any]] = []
    for manifest_path in sorted(IMPORTS_DIR.glob("*.json"), reverse=True):
        try:
            manifest = ImportManifest(**json.loads(manifest_path.read_text(encoding="utf-8")))
        except Exception:
            continue
        manifests.append(
            {
                "import_id": manifest.import_id,
                "filename": manifest.filename,
                "convert_status": manifest.convert_status,
                "converted_at": manifest.converted_at,
                "glb_path": manifest.glb_path,
                "glb_filename": manifest.glb_filename,
            }
        )

    return {
        "ok": True,
        "ts": _now_iso(),
        "converter_available": trimesh is not None,
        "count": len(manifests),
        "imports": manifests,
    }


# ====================================================================
# Test Examples (curl commands)
# ====================================================================
"""
# 1. Health check
curl -X GET http://localhost:8002/mercurio/health

# 2. Get capabilities
curl -X GET http://localhost:8002/mercurio/capabilities

# 3. Import IFC from file (multipart/form-data)
curl -X POST http://localhost:8002/mercurio/import/ifc \
  -F "file=@/path/to/model.ifc"

# 4. Import IFC from raw text (with filename)
curl -X POST "http://localhost:8002/mercurio/import/ifc?filename=model.ifc" \
  -H "Content-Type: text/plain" \
  -d "
ISO-10303-21;
HEADER;
FILE_DESCRIPTION(('IFC test'),2);
FILE_NAME('model','2026-03-04',('user'),(''),'Mercurio v1','');
FILE_SCHEMA(('IFC2X3'));
ENDSEC;
DATA;
#1 = IFCWALL('Wall-1',#0,#0,$,'W1');
#2 = IFCSLAB('Slab-1',#0,#0,$,'S1');
#3 = IFCDOOR('Door-1',#0,#0,$,'D1');
#4 = IFCWINDOW('Window-1',#0,#0,$,'W1');
ENDSEC;
END-ISO-10303-21;
"

# 5. Get import info (manifest)
curl -X GET http://localhost:8002/mercurio/imports/{import_id}

# 6. Get import manifest JSON
curl -X GET http://localhost:8002/mercurio/imports/{import_id}/manifest
"""


