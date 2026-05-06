from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Sequence

from PIL import Image, ImageDraw
import trimesh
from trimesh.transformations import rotation_matrix, translation_matrix


ROOT = Path(__file__).resolve().parents[2]
CATALOG_PATH = ROOT / "catalog" / "catalog.json"
GENERATED_ROOT = ROOT / "catalog" / "generated_assets"
JOBS_ROOT = ROOT / "catalog" / "blender_jobs"
REPORT_PATH = ROOT / "docs" / "reports" / "real_asset_coverage.json"
SWAP_REPORT_PATH = ROOT / "docs" / "reports" / "blender_asset_swap_report.json"
TEMPLATE_ROOT = ROOT / "aurion_data" / "bim_library"
BLENDER_SCRIPT = ROOT / "tools" / "blender" / "generate_bim_library_asset.py"
PROFILE_NAMES = ("proxy", "full", "hero")

CATEGORY_TEMPLATE_MAP = {
    "door": "door_single_090",
    "window": "window_sliding_120",
    "stair": "stair_straight_basic",
    "furniture": "chair_office_basic",
    "sanitary": "toilet_floor_basic",
    "light": "light_linear_basic",
    "outlet": "outlet_2p_t_basic",
    "beam": "beam_rectangular_basic",
    "column": "column_rectangular_basic",
    "pump": "pump_centrifugal_basic",
    "pool": "pool_rectangular_basic",
}

BLENDER_EXECUTABLE_CANDIDATES = (
    r"C:\aurion\blender\4.5.6\blender.exe",
    r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe",
    r"C:\Program Files\Blender Foundation\Blender\blender.exe",
)

SANITARY_ASSET_TYPES = {
    "hydraulic_fixture_toilet": "toilet",
    "hydraulic_fixture_basin": "basin",
    "hydraulic_fixture_sink": "sink",
}

FURNITURE_ASSET_TYPES = {
    "furniture_workstation": "workstation",
    "furniture_compact_sofa": "sofa",
    "furniture_modular_shelf": "shelf",
    "furniture_meeting_table": "table",
}

VEGETATION_ASSET_TYPES = {
    "tree_native_medium": "tree",
    "tree_tropical_tall": "tree",
    "shrub_ornamental_round": "shrub",
    "grass_bermuda_roll": "grass",
}

CATEGORY_ASSET_TYPES = {
    "door": "door",
    "window": "window",
    "wall": "wall",
    "slab": "slab",
    "roof": "roof",
    "stair": "stair",
    "beam": "beam",
    "column": "column",
    "foundation": "foundation",
    "outlet": "outlet",
    "light": "light",
    "panel": "panel",
    "conduit": "conduit",
    "pipe": "pipe",
    "fitting": "fitting",
    "pump": "pump",
    "pool": "pool",
}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _relative_to_root(path: Path) -> str:
    return str(path.resolve().relative_to(ROOT)).replace("\\", "/")


def _load_catalog() -> Dict[str, Any]:
    payload = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("catalog/catalog.json must contain an object")
    payload.setdefault("items", [])
    return payload


def _safe_text(value: Any, fallback: str = "") -> str:
    text = str(value or "").strip()
    return text or fallback


def _safe_float(value: Any, fallback: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return fallback


def _find_template(category: str, profile: str) -> Path | None:
    template_id = CATEGORY_TEMPLATE_MAP.get(category)
    if not template_id:
        return None
    matches = list(TEMPLATE_ROOT.glob(f"**/{template_id}_{profile}.glb"))
    return matches[0] if matches else None


def _find_blender() -> Path | None:
    env_candidate = os.environ.get("BLENDER_EXE", "").strip()
    candidates = [
        env_candidate,
        shutil.which("blender") or "",
        shutil.which("blender.exe") or "",
        *BLENDER_EXECUTABLE_CANDIDATES,
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return Path(candidate)
    return None


def _infer_blender_asset_type(item: Mapping[str, Any]) -> str | None:
    category = _safe_text(item.get("category")).lower()
    family_type = _safe_text(item.get("family_type")).lower()
    if category == "sanitary":
        return SANITARY_ASSET_TYPES.get(family_type, "toilet")
    if category == "furniture":
        return FURNITURE_ASSET_TYPES.get(family_type, "cabinet")
    if category == "vegetation":
        return VEGETATION_ASSET_TYPES.get(family_type, "tree")
    return CATEGORY_ASSET_TYPES.get(category)


def _run_blender_export(item: Mapping[str, Any], output_path: Path, profile: str, blender_exe: Path) -> None:
    asset_type = _infer_blender_asset_type(item)
    if not asset_type:
        raise ValueError(f"Unsupported Blender asset type for category '{_safe_text(item.get('category'))}'")

    payload = {
        "asset_id": _safe_text(item.get("asset_id") or item.get("catalog_item_id")),
        "asset_type": asset_type,
        "category": _safe_text(item.get("category")),
        "family_type": _safe_text(item.get("family_type")),
        "profile": profile,
        "dimensions": _dimension_payload(item),
    }
    with tempfile.NamedTemporaryFile("w", suffix=".json", encoding="utf-8", delete=False) as handle:
        json.dump(payload, handle, indent=2, ensure_ascii=True)
        spec_path = Path(handle.name)
    try:
        command = [
            str(blender_exe),
            "--factory-startup",
            "-b",
            "-P",
            str(BLENDER_SCRIPT),
            "--",
            str(spec_path),
            str(output_path),
        ]
        subprocess.run(command, check=True, cwd=str(ROOT), capture_output=True, text=True)
    finally:
        spec_path.unlink(missing_ok=True)


def _dimension_payload(item: Mapping[str, Any]) -> Dict[str, float]:
    dims_m = dict(item.get("dimensions_m") or {})
    dims = dict(item.get("dimensions") or {})
    category = _safe_text(item.get("category")).lower()

    width = _safe_float(dims_m.get("width", dims.get("width")), 1.2)
    height = _safe_float(dims_m.get("height", dims.get("height")), 1.0)
    depth = _safe_float(dims_m.get("depth", dims.get("depth")), 0.2)
    thickness = _safe_float(dims_m.get("thickness", dims.get("thickness")), 0.15)
    length = _safe_float(dims_m.get("length", dims.get("width")), 1.8)
    diameter = _safe_float(dims_m.get("diameter", dims.get("diameter")), 0.05)

    if category == "door":
        width = width or 0.9
        height = height or 2.1
        depth = depth or 0.05
    elif category == "window":
        width = width or 1.2
        height = height or 1.0
        depth = depth or 0.08
    elif category == "wall":
        length = length or 4.0
        thickness = thickness or 0.15
        height = height or 2.8
    elif category in {"slab", "roof", "foundation"}:
        length = length or 4.0
        width = width or 4.0
        thickness = thickness or 0.18
    elif category == "stair":
        width = width or 1.1
        length = length or 3.6
        height = height or 2.8
    elif category == "beam":
        length = length or 6.0
        width = width or 0.24
        height = height or 0.45
    elif category == "column":
        width = width or 0.25
        depth = depth or width
        height = height or 3.2
    elif category in {"pipe", "conduit"}:
        length = length or 2.4
        diameter = diameter or max(width, 0.032)
    elif category in {"outlet", "light", "panel", "fitting", "pump", "sanitary"}:
        width = width or 0.2
        height = height or 0.2
        depth = depth or 0.2
    elif category == "vegetation":
        width = width or 1.6
        height = height or 4.0
        depth = depth or width
    elif category == "furniture":
        width = width or 1.4
        depth = depth or 0.7
        height = height or 0.85

    return {
        "width": max(width, 0.05),
        "height": max(height, 0.05),
        "depth": max(depth, 0.05),
        "thickness": max(thickness, 0.03),
        "length": max(length, 0.1),
        "diameter": max(diameter, 0.02),
    }


def _face_color(mesh: trimesh.Trimesh, rgba: Sequence[int]) -> trimesh.Trimesh:
    clone = mesh.copy()
    clone.visual.face_colors = list(rgba)
    return clone


def _scene_for_item(item: Mapping[str, Any], profile: str) -> trimesh.Scene:
    category = _safe_text(item.get("category")).lower()
    dims = _dimension_payload(item)
    scene = trimesh.Scene()
    detail = {"proxy": 8, "full": 12, "hero": 18}.get(profile, 12)

    def add(mesh: trimesh.Trimesh, color: Sequence[int], transform: Any = None) -> None:
        colored = _face_color(mesh, color)
        if transform is not None:
            colored.apply_transform(transform)
        scene.add_geometry(colored)

    if category == "door":
        leaf = trimesh.creation.box((dims["width"], dims["depth"], dims["height"]))
        add(leaf, (164, 116, 72, 255), translation_matrix((0.0, 0.0, dims["height"] * 0.5)))
        handle = trimesh.creation.box((0.06, 0.02, 0.04))
        add(handle, (210, 176, 84, 255), translation_matrix((dims["width"] * 0.3, dims["depth"] * 0.6, 1.0)))
    elif category == "window":
        frame = trimesh.creation.box((dims["width"], dims["depth"], dims["height"]))
        glass = trimesh.creation.box((dims["width"] * 0.82, dims["depth"] * 0.5, dims["height"] * 0.8))
        add(frame, (168, 176, 184, 255), translation_matrix((0.0, 0.0, dims["height"] * 0.5)))
        add(glass, (120, 184, 214, 180), translation_matrix((0.0, 0.0, dims["height"] * 0.5)))
    elif category == "wall":
        wall = trimesh.creation.box((dims["length"], dims["thickness"], dims["height"]))
        add(wall, (202, 156, 108, 255), translation_matrix((0.0, 0.0, dims["height"] * 0.5)))
    elif category in {"slab", "roof", "foundation"}:
        body = trimesh.creation.box((dims["length"], dims["width"], dims["thickness"]))
        add(body, (150, 156, 164, 255), translation_matrix((0.0, 0.0, dims["thickness"] * 0.5)))
    elif category == "stair":
        step_count = 8
        step_height = dims["height"] / step_count
        step_run = dims["length"] / step_count
        for index in range(step_count):
            step = trimesh.creation.box((dims["width"], step_run, step_height))
            y = (-dims["length"] * 0.5) + (index * step_run) + (step_run * 0.5)
            z = (index * step_height) + (step_height * 0.5)
            add(step, (148, 150, 156, 255), translation_matrix((0.0, y, z)))
    elif category == "beam":
        beam = trimesh.creation.box((dims["length"], dims["width"], dims["height"]))
        add(beam, (122, 130, 138, 255), translation_matrix((0.0, 0.0, dims["height"] * 0.5)))
    elif category == "column":
        column = trimesh.creation.box((dims["width"], dims["depth"], dims["height"]))
        add(column, (128, 136, 144, 255), translation_matrix((0.0, 0.0, dims["height"] * 0.5)))
    elif category in {"pipe", "conduit"}:
        pipe = trimesh.creation.cylinder(radius=dims["diameter"] * 0.5, height=dims["length"], sections=detail)
        add(pipe, (84, 148, 194, 255), rotation_matrix(math.pi * 0.5, (0, 1, 0)))
    elif category in {"fitting", "pump"}:
        body = trimesh.creation.cylinder(radius=max(dims["width"], dims["depth"]) * 0.35, height=max(dims["height"], 0.3), sections=detail)
        add(body, (86, 140, 182, 255), translation_matrix((0.0, 0.0, max(dims["height"], 0.3) * 0.5)))
    elif category == "outlet":
        outlet = trimesh.creation.box((0.12, 0.04, 0.12))
        add(outlet, (238, 232, 220, 255), translation_matrix((0.0, 0.0, 0.06)))
    elif category == "light":
        light = trimesh.creation.box((max(dims["width"], 0.8), 0.08, 0.08))
        add(light, (244, 224, 144, 255), translation_matrix((0.0, 0.0, 0.04)))
    elif category == "panel":
        panel = trimesh.creation.box((max(dims["width"], 0.6), 0.12, max(dims["height"], 0.9)))
        add(panel, (206, 210, 214, 255), translation_matrix((0.0, 0.0, max(dims["height"], 0.9) * 0.5)))
    elif category == "sanitary":
        bowl = trimesh.creation.cylinder(radius=max(dims["width"], 0.36) * 0.45, height=0.42, sections=detail)
        box = trimesh.creation.box((0.42, 0.2, 0.72))
        add(bowl, (240, 242, 238, 255), translation_matrix((0.0, 0.0, 0.21)))
        add(box, (240, 242, 238, 255), translation_matrix((0.0, -0.08, 0.36)))
    elif category == "furniture":
        seat = trimesh.creation.box((dims["width"], dims["depth"], dims["height"] * 0.35))
        back = trimesh.creation.box((dims["width"], dims["depth"] * 0.18, dims["height"] * 0.65))
        add(seat, (188, 144, 92, 255), translation_matrix((0.0, 0.0, dims["height"] * 0.45)))
        add(back, (164, 122, 80, 255), translation_matrix((0.0, -dims["depth"] * 0.38, dims["height"] * 0.72)))
    elif category == "vegetation":
        trunk = trimesh.creation.cylinder(radius=max(dims["width"] * 0.08, 0.08), height=dims["height"] * 0.4, sections=detail)
        canopy = trimesh.creation.icosphere(subdivisions=2 if profile == "hero" else 1, radius=max(dims["width"], dims["depth"]) * 0.45)
        add(trunk, (108, 84, 56, 255), translation_matrix((0.0, 0.0, dims["height"] * 0.2)))
        add(canopy, (86, 142, 88, 255), translation_matrix((0.0, 0.0, dims["height"] * 0.72)))
    elif category == "pool":
        shell = trimesh.creation.box((max(dims["length"], 6.0), max(dims["width"], 3.0), max(dims["depth"], 1.5)))
        water = trimesh.creation.box((max(dims["length"], 6.0) * 0.94, max(dims["width"], 3.0) * 0.94, 0.06))
        add(shell, (184, 190, 196, 255), translation_matrix((0.0, 0.0, max(dims["depth"], 1.5) * 0.5)))
        add(water, (78, 168, 216, 180), translation_matrix((0.0, 0.0, max(dims["depth"], 1.5) - 0.03)))
    else:
        generic = trimesh.creation.box((dims["length"], dims["width"], dims["height"]))
        add(generic, (156, 164, 172, 255), translation_matrix((0.0, 0.0, dims["height"] * 0.5)))

    return scene


def _export_scene_glb(scene: trimesh.Scene, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(scene.export(file_type="glb"))


def _render_preview(item: Mapping[str, Any], preview_path: Path, generation_mode: str) -> None:
    preview_path.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (360, 220), "#f1f5f9")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((12, 12, 348, 208), radius=18, fill="#ffffff", outline="#cbd5e1", width=2)
    draw.rectangle((30, 34, 150, 154), fill="#dbeafe", outline="#93c5fd", width=2)
    label = _safe_text(item.get("display_name"), _safe_text(item.get("asset_id"), "asset"))
    draw.text((168, 38), label[:28], fill="#0f172a")
    draw.text((168, 66), f"{_safe_text(item.get('discipline')).upper()} | {_safe_text(item.get('category')).upper()}", fill="#334155")
    draw.text((168, 94), f"SINAPI: {_safe_text(item.get('sinapi_code'), 'N/A')}", fill="#475569")
    draw.text((168, 122), f"LOD {_safe_text(item.get('lod'), '200')}", fill="#475569")
    draw.text((168, 150), generation_mode.replace("_", " "), fill="#0f766e")
    draw.text((30, 170), _safe_text(item.get("technical_name"), "Technical sheet ready")[:44], fill="#475569")
    image.save(preview_path, format="PNG")


def _write_technical_sheet(
    item: Mapping[str, Any],
    sheet_path: Path,
    profiles: Mapping[str, str],
    preview_asset: str,
    generation_mode: str,
) -> None:
    sheet_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "catalog_item_id": item.get("catalog_item_id"),
        "asset_id": item.get("asset_id"),
        "display_name": item.get("display_name"),
        "technical_name": item.get("technical_name"),
        "discipline": item.get("discipline"),
        "category": item.get("category"),
        "family_id": item.get("family_id"),
        "ifc_class": item.get("ifc_class"),
        "sinapi_code": item.get("sinapi_code"),
        "dimensions": item.get("dimensions"),
        "dimensions_m": item.get("dimensions_m"),
        "performance_fields": item.get("performance_fields"),
        "rules_applicable": item.get("rules_applicable"),
        "abnt_norms_applicable": item.get("abnt_norms_applicable"),
        "profiles": dict(profiles),
        "preview_asset": preview_asset,
        "generation_mode": generation_mode,
        "generated_at": _now_iso(),
    }
    sheet_path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")


def generate_real_assets(
    *,
    categories: Sequence[str] | None = None,
    limit: int | None = None,
) -> Dict[str, Any]:
    payload = _load_catalog()
    items = payload.get("items") if isinstance(payload.get("items"), list) else []
    before_placeholder = sum(1 for item in items if item.get("placeholder"))
    blender_exe = _find_blender()

    normalized_categories = {str(value).strip().lower() for value in (categories or []) if str(value).strip()}
    processed_ids: List[str] = []
    failures: List[Dict[str, str]] = []
    template_backed = 0
    parametric_backed = 0
    blender_backed = 0
    preview_count = 0
    sheet_count = 0

    for item in items:
        category = _safe_text(item.get("category")).lower()
        if normalized_categories and category not in normalized_categories:
            continue
        if limit is not None and len(processed_ids) >= limit:
            break

        asset_id = _safe_text(item.get("asset_id") or item.get("catalog_item_id"))
        if not asset_id:
            failures.append({"asset_id": "missing", "reason": "missing asset_id"})
            continue

        discipline = _safe_text(item.get("discipline"), "generic").lower()
        output_dir = GENERATED_ROOT / discipline / category / asset_id
        job_path = JOBS_ROOT / f"{asset_id}.json"

        try:
            profiles: Dict[str, str] = {}
            generation_mode = "trimesh_parametric_fallback"
            template_asset_id = None
            asset_type = _infer_blender_asset_type(item)
            blender_enabled = blender_exe is not None and bool(asset_type)

            for profile in PROFILE_NAMES:
                profile_path = output_dir / f"{asset_id}_{profile}.glb"
                if blender_enabled:
                    _run_blender_export(item, profile_path, profile, blender_exe)
                    generation_mode = "blender_generated"
                else:
                    template = _find_template(category, profile)
                    if template is not None:
                        profile_path.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copyfile(template, profile_path)
                        generation_mode = "real_template_fallback"
                        template_asset_id = template.stem.rsplit("_", 1)[0]
                    else:
                        scene = _scene_for_item(item, profile)
                        _export_scene_glb(scene, profile_path)
                profiles[profile] = _relative_to_root(profile_path)

            preview_path = output_dir / f"{asset_id}_preview.png"
            _render_preview(item, preview_path, generation_mode)
            preview_count += 1

            sheet_path = output_dir / f"{asset_id}_technical_sheet.json"
            preview_rel = _relative_to_root(preview_path)
            _write_technical_sheet(item, sheet_path, profiles, preview_rel, generation_mode)
            sheet_count += 1

            item["profiles"] = profiles
            item["preview_asset"] = preview_rel
            item["technical_spec_path"] = _relative_to_root(sheet_path)
            item["placeholder"] = False
            item["generated_with"] = generation_mode
            metadata = dict(item.get("generation_metadata") or {})
            metadata.update(
                {
                    "real_asset_pipeline": "sprint50_real_catalog_assets",
                    "generation_mode": generation_mode,
                    "generated_at": _now_iso(),
                    "output_dir": _relative_to_root(output_dir),
                    "preview_asset": preview_rel,
                    "template_asset_id": template_asset_id,
                    "asset_type": asset_type,
                    "blender_executable": str(blender_exe) if blender_exe and generation_mode == "blender_generated" else None,
                }
            )
            item["generation_metadata"] = metadata

            job_payload = {
                "asset_id": asset_id,
                "discipline": discipline,
                "category": category,
                "profiles": profiles,
                "preview_asset": preview_rel,
                "technical_spec_path": item["technical_spec_path"],
                "generation_mode": generation_mode,
                "template_asset_id": template_asset_id,
                "asset_type": asset_type,
                "generated_at": _now_iso(),
            }
            job_path.parent.mkdir(parents=True, exist_ok=True)
            job_path.write_text(json.dumps(job_payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")

            processed_ids.append(asset_id)
            if generation_mode == "blender_generated":
                blender_backed += 1
            elif generation_mode == "real_template_fallback":
                template_backed += 1
            else:
                parametric_backed += 1
        except Exception as exc:
            item["placeholder"] = True
            failures.append({"asset_id": asset_id, "reason": str(exc)})

    payload["generated_at"] = _now_iso()
    CATALOG_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")

    after_placeholder = sum(1 for item in items if item.get("placeholder"))
    real_asset_count = sum(1 for item in items if not item.get("placeholder"))
    category_counts: Dict[str, int] = {}
    discipline_counts: Dict[str, int] = {}
    for item in items:
        if item.get("placeholder"):
            continue
        category = _safe_text(item.get("category")).lower()
        discipline = _safe_text(item.get("discipline")).lower()
        category_counts[category] = category_counts.get(category, 0) + 1
        discipline_counts[discipline] = discipline_counts.get(discipline, 0) + 1

    report = {
        "generated_at": _now_iso(),
        "catalog_path": _relative_to_root(CATALOG_PATH),
        "generated_assets_root": _relative_to_root(GENERATED_ROOT),
        "jobs_root": _relative_to_root(JOBS_ROOT),
        "catalog_item_count": len(items),
        "processed_count": len(processed_ids),
        "real_asset_count": real_asset_count,
        "placeholder_before": before_placeholder,
        "placeholder_after": after_placeholder,
        "template_backed_count": template_backed,
        "parametric_generated_count": parametric_backed,
        "blender_generated_count": blender_backed,
        "blender_binary_available": bool(blender_exe),
        "blender_executable": str(blender_exe) if blender_exe else None,
        "preview_count": preview_count,
        "technical_sheet_count": sheet_count,
        "category_counts": dict(sorted(category_counts.items())),
        "discipline_counts": dict(sorted(discipline_counts.items())),
        "sample_processed_ids": processed_ids[:24],
        "failures": failures[:24],
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    SWAP_REPORT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    return report


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Materialize real 3D catalog assets in SAFE MODE.")
    parser.add_argument("--categories", nargs="*", help="Optional category filters")
    parser.add_argument("--limit", type=int, default=None, help="Optional item processing limit")
    args = parser.parse_args(list(argv) if argv is not None else None)
    report = generate_real_assets(categories=args.categories, limit=args.limit)
    print(json.dumps(report, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
