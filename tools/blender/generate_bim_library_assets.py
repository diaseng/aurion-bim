from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
LIBRARY_ROOT = ROOT / "aurion_data" / "bim_library" / "core_bim_infra_predial"
ROOT_CATALOG_FILE = ROOT / "aurion_data" / "bim_library" / "catalog.json"
CATALOG_FILE = LIBRARY_ROOT / "catalog.json"
BLENDER_SCRIPT = ROOT / "tools" / "blender" / "generate_bim_library_asset.py"


@dataclass(frozen=True)
class AssetSpec:
    discipline: str
    category: str
    asset_id: str
    display_name: str
    asset_type: str
    dimensions: dict[str, Any]


ASSET_SPECS: tuple[AssetSpec, ...] = (
    AssetSpec("vesta", "doors", "door_single_090", "Door Single 0.90", "door", {"width": 0.9, "height": 2.1, "thickness": 0.05, "frame": 0.1}),
    AssetSpec("vesta", "windows", "window_sliding_120", "Window Sliding 1.20", "window", {"width": 1.2, "height": 1.2, "depth": 0.12, "frame": 0.08}),
    AssetSpec("vesta", "stairs", "stair_straight_basic", "Stair Straight Basic", "stair", {"width": 1.1, "rise": 2.8, "run": 3.6, "steps": 14}),
    AssetSpec("vesta", "furniture", "chair_office_basic", "Chair Office Basic", "chair", {"width": 0.52, "depth": 0.56, "seat_height": 0.46}),
    AssetSpec("vesta", "sanitary", "toilet_floor_basic", "Toilet Floor Basic", "toilet", {"width": 0.38, "depth": 0.68, "height": 0.78}),
    AssetSpec("vulcano", "beams", "beam_rectangular_basic", "Beam Rectangular Basic", "beam", {"length": 6.0, "width": 0.24, "depth": 0.45}),
    AssetSpec("vulcano", "columns", "column_rectangular_basic", "Column Rectangular Basic", "column", {"width": 0.35, "depth": 0.35, "height": 3.2}),
    AssetSpec("netuno", "pumps", "pump_centrifugal_basic", "Pump Centrifugal Basic", "pump", {"length": 1.1, "width": 0.45, "height": 0.55}),
    AssetSpec("jupiter", "lights", "light_linear_basic", "Light Linear Basic", "light", {"length": 1.4, "width": 0.14, "height": 0.08}),
    AssetSpec("jupiter", "outlets", "outlet_2p_t_basic", "Outlet 2P+T Basic", "outlet", {"width": 0.12, "height": 0.08, "depth": 0.018}),
    AssetSpec("naiade", "pools", "pool_rectangular_basic", "Pool Rectangular Basic", "pool", {"length": 6.0, "width": 3.0, "depth": 1.5, "wall": 0.18}),
)


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def find_blender() -> Path:
    env = os.environ.get("BLENDER_EXE", "").strip()
    candidates = [
        env,
        shutil.which("blender") or "",
        shutil.which("blender.exe") or "",
        r"C:\aurion\blender\4.5.6\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender 4.1\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender 4.0\blender.exe",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return Path(candidate)
    raise SystemExit("Nao encontrei blender.exe. Defina BLENDER_EXE ou instale Blender.")


def run_blender(blender_exe: Path, spec: AssetSpec, profile: str, output_path: Path, blender_home: Path) -> None:
    payload = {
        "discipline": spec.discipline,
        "category": spec.category,
        "asset_id": spec.asset_id,
        "display_name": spec.display_name,
        "asset_type": spec.asset_type,
        "dimensions": spec.dimensions,
        "profile": profile,
    }
    with tempfile.NamedTemporaryFile("w", suffix=".json", encoding="utf-8", delete=False) as handle:
        json.dump(payload, handle, ensure_ascii=True, indent=2)
        spec_path = Path(handle.name)
    temp_output = output_path.parent / f".{output_path.stem}.tmp.glb"
    temp_output.unlink(missing_ok=True)
    try:
        command = [
            str(blender_exe),
            "--factory-startup",
            "-b",
            "-P",
            str(BLENDER_SCRIPT),
            "--",
            str(spec_path),
            str(temp_output),
        ]
        env = os.environ.copy()
        env["BLENDER_USER_CONFIG"] = str(blender_home / "config")
        env["BLENDER_USER_SCRIPTS"] = str(blender_home / "scripts")
        env["BLENDER_USER_EXTENSIONS"] = str(blender_home / "extensions")
        subprocess.run(command, check=True, cwd=str(ROOT), env=env)
        if not temp_output.exists() or temp_output.stat().st_size <= 0:
            raise RuntimeError(f"Blender did not create asset: {output_path}")
        temp_output.replace(output_path)
    finally:
        spec_path.unlink(missing_ok=True)
        temp_output.unlink(missing_ok=True)


def relative_path(path: Path) -> str:
    return str(path.relative_to(ROOT)).replace("\\", "/")


def file_info(path: Path) -> dict[str, Any]:
    payload = path.read_bytes()
    return {
        "path": relative_path(path),
        "size_bytes": len(payload),
        "sha256": hashlib.sha256(payload).hexdigest(),
    }


def build_catalog_items() -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for spec in ASSET_SPECS:
        profile_paths = {
            profile: LIBRARY_ROOT / spec.discipline / spec.category / f"{spec.asset_id}_{profile}.glb"
            for profile in ("proxy", "full", "hero")
        }
        items.append(
            {
                "discipline": spec.discipline,
                "category": spec.category,
                "asset_id": spec.asset_id,
                "display_name": spec.display_name,
                "placeholder": False,
                "source_hint": "tools/blender/generate_bim_library_assets.py",
                "generated_with": "Blender headless",
                "dimensions_m": spec.dimensions,
                "profiles": {profile: relative_path(path) for profile, path in profile_paths.items()},
                "profile_stats": {profile: file_info(path) for profile, path in profile_paths.items()},
            }
        )
    return items


def write_catalogs(items: list[dict[str, Any]]) -> None:
    generated_at = now_iso()
    child_catalog = {
        "catalog_id": "core_bim_infra_predial_prod_v2",
        "generated_at": generated_at,
        "safe_mode": True,
        "library_root": "aurion_data/bim_library/core_bim_infra_predial",
        "naming_policy": ["*_proxy.glb", "*_full.glb", "*_hero.glb"],
        "notes": [
            "Assets are production-safe GLBs generated with Blender headless from deterministic parametric specs.",
            "The runtime Vesta catalog remains this file to preserve the existing contract and viewer integration.",
            "Target library coverage includes doors, windows, stairs, furniture, sanitary, lighting, electrical and structural families through the current catalog taxonomy.",
        ],
        "items": items,
    }
    CATALOG_FILE.write_text(json.dumps(child_catalog, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")

    root_catalog = {
        "catalog_id": "aurion_bim_library_index_v1",
        "generated_at": generated_at,
        "safe_mode": True,
        "catalogs": [
            {
                "catalog_id": child_catalog["catalog_id"],
                "path": relative_path(CATALOG_FILE),
                "library_root": child_catalog["library_root"],
                "item_count": len(items),
            }
        ],
        "notes": [
            "Umbrella BIM library manifest added in Sprint 36.",
            "Runtime consumers still load aurion_data/bim_library/core_bim_infra_predial/catalog.json unless expanded in future sprints.",
        ],
    }
    ROOT_CATALOG_FILE.write_text(json.dumps(root_catalog, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")


def main() -> None:
    blender_exe = find_blender()
    blender_home = ROOT / "out" / "blender_sprint36"
    for folder_name in ("config", "scripts", "extensions"):
        (blender_home / folder_name).mkdir(parents=True, exist_ok=True)
    for spec in ASSET_SPECS:
        base_dir = LIBRARY_ROOT / spec.discipline / spec.category
        base_dir.mkdir(parents=True, exist_ok=True)
        for profile in ("proxy", "full", "hero"):
            output_path = base_dir / f"{spec.asset_id}_{profile}.glb"
            run_blender(blender_exe, spec, profile, output_path, blender_home)

    write_catalogs(build_catalog_items())
    print(f"Updated BIM library catalog: {CATALOG_FILE}")
    print(f"Updated BIM library index: {ROOT_CATALOG_FILE}")


if __name__ == "__main__":
    main()
