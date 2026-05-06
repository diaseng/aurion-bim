from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, Iterable

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from apps.catalog.catalog_registry import register_catalog_item


DEFAULT_GENERATED_ROOT = ROOT / "aurion_data" / "bim_library" / "generated"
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


def _generated_root() -> Path:
    raw = os.environ.get("AURION_CATALOG_GENERATED_ROOT", "").strip()
    return Path(raw).resolve() if raw else DEFAULT_GENERATED_ROOT


def _find_blender() -> Path | None:
    candidates = [
        os.environ.get("BLENDER_EXE", "").strip(),
        shutil.which("blender") or "",
        shutil.which("blender.exe") or "",
        r"C:\aurion\blender\4.5.6\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender\blender.exe",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return Path(candidate)
    return None


def _relative_to_root(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT)).replace("\\", "/")
    except Exception:
        return str(path).replace("\\", "/")


def _write_metadata_file(path: Path, payload: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")


def _stub_glb(path: Path, payload: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(json.dumps(payload, ensure_ascii=True).encode("utf-8"))


def _template_asset_for_category(category: str, profile: str) -> Path | None:
    template_id = CATEGORY_TEMPLATE_MAP.get(category)
    if not template_id:
        return None
    matches = list((ROOT / "aurion_data" / "bim_library").glob(f"**/{template_id}_{profile}.glb"))
    return matches[0] if matches else None


def _infer_asset_type(category: str, family_type: str) -> str:
    family_map = {
        "hydraulic_fixture_toilet": "toilet",
        "hydraulic_fixture_basin": "basin",
        "hydraulic_fixture_sink": "sink",
        "furniture_workstation": "workstation",
        "furniture_compact_sofa": "sofa",
        "furniture_modular_shelf": "shelf",
        "furniture_meeting_table": "table",
        "tree_native_medium": "tree",
        "tree_tropical_tall": "tree",
        "shrub_ornamental_round": "shrub",
        "grass_bermuda_roll": "grass",
    }
    if family_type in family_map:
        return family_map[family_type]
    return {
        "door": "door",
        "window": "window",
        "stair": "stair",
        "wall": "wall",
        "slab": "slab",
        "roof": "roof",
        "foundation": "foundation",
        "furniture": "cabinet",
        "sanitary": "toilet",
        "light": "light",
        "outlet": "outlet",
        "panel": "panel",
        "conduit": "conduit",
        "pipe": "pipe",
        "fitting": "fitting",
        "beam": "beam",
        "column": "column",
        "pump": "pump",
        "vegetation": "tree",
        "pool": "pool",
    }.get(category, "cabinet")


def _blender_supported(category: str) -> bool:
    return category in {
        "door",
        "window",
        "wall",
        "slab",
        "roof",
        "stair",
        "foundation",
        "furniture",
        "sanitary",
        "light",
        "outlet",
        "panel",
        "conduit",
        "pipe",
        "fitting",
        "beam",
        "column",
        "pump",
        "vegetation",
        "pool",
    }


def _run_blender_job(
    *,
    blender_exe: Path,
    spec: Dict[str, Any],
    output_path: Path,
    profile: str,
) -> None:
    payload = {
        "discipline": spec["discipline"],
        "category": spec["category"],
        "asset_id": spec["item_id"],
        "display_name": spec["name"],
        "asset_type": _infer_asset_type(spec["category"], spec["family_type"]),
        "dimensions": spec.get("dimensions_m") or {},
        "profile": profile,
    }
    with tempfile.NamedTemporaryFile("w", suffix=".json", encoding="utf-8", delete=False) as handle:
        json.dump(payload, handle, ensure_ascii=True, indent=2)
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
        subprocess.run(command, check=True, cwd=str(ROOT))
    finally:
        spec_path.unlink(missing_ok=True)


def build_catalog_job_spec(payload: Dict[str, Any]) -> Dict[str, Any]:
    category = str(payload.get("category") or "").strip().lower() or "furniture"
    family_type = str(payload.get("family_type") or "").strip().lower() or "basic"
    return {
        "item_id": str(payload.get("item_id") or payload.get("id") or "").strip(),
        "name": str(payload.get("name") or payload.get("display_name") or payload.get("item_id") or payload.get("id") or "").strip(),
        "category": category,
        "discipline": str(payload.get("discipline") or "").strip().lower() or "interior",
        "family_type": family_type,
        "version": str(payload.get("version") or "v1").strip() or "v1",
        "default_parameters": dict(payload.get("default_parameters") or {}),
        "dimensions_m": dict(payload.get("dimensions_m") or {}),
        "source_type": str(payload.get("source_type") or "blender_generated").strip().lower(),
        "source_ref": str(payload.get("source_ref") or "tools/blender/catalog_asset_job.py").strip(),
        "placeholder": bool(payload.get("placeholder", False)),
        "tags": [str(tag).strip() for tag in payload.get("tags") or [] if str(tag).strip()],
        "generation_metadata": dict(payload.get("generation_metadata") or {}),
    }


def run_catalog_asset_job(
    spec: Dict[str, Any],
    *,
    allow_blender: bool = True,
) -> Dict[str, Any]:
    job = build_catalog_job_spec(spec)
    if not job["item_id"]:
        raise ValueError("item_id is required for catalog asset job")

    output_dir = _generated_root() / job["discipline"] / job["category"] / job["item_id"]
    output_dir.mkdir(parents=True, exist_ok=True)
    metadata_path = output_dir / f"{job['item_id']}_metadata.json"

    blender_exe = _find_blender() if allow_blender else None
    used_blender = bool(blender_exe and _blender_supported(job["category"]))
    used_template = False
    asset_representations: Dict[str, str | None] = {
        "proxy_glb": None,
        "full_glb": None,
        "hero_glb": None,
        "metadata_json": _relative_to_root(metadata_path),
    }

    for profile in PROFILE_NAMES:
        output_path = output_dir / f"{job['item_id']}_{profile}.glb"
        if used_blender:
            _run_blender_job(blender_exe=blender_exe, spec=job, output_path=output_path, profile=profile)
        else:
            template = _template_asset_for_category(job["category"], profile)
            if template and template.exists():
                shutil.copyfile(template, output_path)
                used_template = True
            else:
                _stub_glb(
                    output_path,
                    {
                        "safe_mode": True,
                        "item_id": job["item_id"],
                        "category": job["category"],
                        "profile": profile,
                        "note": "Fallback stub asset generated because Blender was unavailable.",
                    },
                )
                job["placeholder"] = True
        asset_representations[f"{profile}_glb"] = _relative_to_root(output_path)

    _write_metadata_file(
        metadata_path,
        {
            "item_id": job["item_id"],
            "name": job["name"],
            "category": job["category"],
            "discipline": job["discipline"],
            "family_type": job["family_type"],
            "version": job["version"],
            "source_type": job["source_type"],
            "used_blender": used_blender,
            "used_template_asset": used_template,
            "dimensions_m": job["dimensions_m"],
            "default_parameters": job["default_parameters"],
            "asset_representations": asset_representations,
        },
    )

    registered = register_catalog_item(
        {
            "item_id": job["item_id"],
            "name": job["name"],
            "category": job["category"],
            "discipline": job["discipline"],
            "family_type": job["family_type"],
            "version": job["version"],
            "default_parameters": job["default_parameters"],
            "asset_representations": asset_representations,
            "preview_asset": asset_representations["hero_glb"] or asset_representations["full_glb"] or asset_representations["proxy_glb"],
            "tags": sorted(set([job["category"], job["family_type"], *job["tags"]])),
            "source_type": job["source_type"],
            "source_ref": job["source_ref"],
            "placeholder": bool(job["placeholder"]),
            "dimensions_m": job["dimensions_m"],
            "generation_metadata": {
                **job["generation_metadata"],
                "pipeline": "blender_pipeline_foundation",
                "used_blender": used_blender,
                "used_template_asset": used_template,
                "output_dir": _relative_to_root(output_dir),
            },
        }
    )
    return {
        "item": registered,
        "metadata_path": _relative_to_root(metadata_path),
        "output_dir": _relative_to_root(output_dir),
        "used_blender": used_blender,
        "used_template_asset": used_template,
    }


def _load_input(path: Path) -> Dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("Catalog asset job input must be a JSON object")
    return payload


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate or register a unified catalog asset in SAFE MODE.")
    parser.add_argument("input_json", help="Path to the asset spec JSON file")
    parser.add_argument("--no-blender", action="store_true", help="Skip Blender execution and use safe fallback generation")
    args = parser.parse_args(list(argv) if argv is not None else None)

    result = run_catalog_asset_job(_load_input(Path(args.input_json)), allow_blender=not args.no_blender)
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
