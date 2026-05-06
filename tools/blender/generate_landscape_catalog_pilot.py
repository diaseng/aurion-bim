from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MANIFEST_PATH = ROOT / "catalog" / "flora" / "landscape_pilot_manifest.json"
DEFAULT_OUTPUT_ROOT = ROOT / "catalog" / "generated_assets" / "flora" / "landscape_pilot"
DEFAULT_REGISTRY_PATH = ROOT / "catalog" / "assets" / "landscape_pilot_registry.json"
SCRIPT_PATH = ROOT / "tools" / "blender" / "generate_bim_library_asset.py"

PROFILE_NAMES = ("proxy", "full", "hero")
BLENDER_EXECUTABLE_CANDIDATES = (
    r"C:\aurion\blender\4.5.6\blender.exe",
    r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe",
    r"C:\Program Files\Blender Foundation\Blender\blender.exe",
)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _relative(path: Path) -> str:
    return str(path.resolve().relative_to(ROOT)).replace("\\", "/")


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


def _render_preview(asset: Dict[str, Any], preview_path: Path) -> None:
    preview_path.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (360, 220), "#eef4ea")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((12, 12, 348, 208), radius=18, fill="#ffffff", outline="#c6d4c0", width=2)
    draw.rounded_rectangle((28, 34, 146, 152), radius=16, fill="#d8ead1", outline="#8cbf7f", width=2)
    draw.text((166, 38), str(asset.get("label", "Landscape asset"))[:28], fill="#0f172a")
    draw.text((166, 66), str(asset.get("category", "outdoor")).replace("_", " "), fill="#40634b")
    draw.text((166, 94), str(asset.get("asset_type", "generic")), fill="#52636f")
    draw.text((166, 122), str(asset.get("maintenance_hint", "maintenance"))[:28], fill="#64748b")
    tags = ", ".join(asset.get("outdoor_tags") or [])[:44]
    draw.text((28, 172), tags or "landscape pilot", fill="#4b5563")
    image.save(preview_path, format="PNG")


def _run_blender(asset: Dict[str, Any], profile: str, output_path: Path, blender_exe: Path) -> None:
    spec = {
      "asset_id": asset["asset_id"],
      "asset_type": asset["asset_type"],
      "profile": profile,
      "dimensions": asset.get("dimensions") or {},
    }
    with tempfile.NamedTemporaryFile("w", suffix=".json", encoding="utf-8", delete=False) as handle:
        json.dump(spec, handle, indent=2, ensure_ascii=True)
        spec_path = Path(handle.name)
    try:
        command = [
            str(blender_exe),
            "--factory-startup",
            "-b",
            "-P",
            str(SCRIPT_PATH),
            "--",
            str(spec_path),
            str(output_path),
        ]
        subprocess.run(command, check=True, cwd=str(ROOT), capture_output=True, text=True)
    finally:
        spec_path.unlink(missing_ok=True)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate a landscape catalog batch via Blender headless.")
    parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST_PATH), help="Path to the landscape manifest JSON.")
    parser.add_argument("--output-root", default=str(DEFAULT_OUTPUT_ROOT), help="Directory for generated GLB and preview files.")
    parser.add_argument("--registry-path", default=str(DEFAULT_REGISTRY_PATH), help="Destination registry JSON path.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    manifest_path = Path(args.manifest).resolve()
    output_root = Path(args.output_root).resolve()
    registry_path = Path(args.registry_path).resolve()
    blender_exe = _find_blender()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    items: List[Dict[str, Any]] = list(manifest.get("items") or [])

    registry_items: List[Dict[str, Any]] = []
    failures: List[Dict[str, str]] = []

    for asset in items:
        asset_id = str(asset.get("asset_id") or "").strip()
        if not asset_id:
            failures.append({"asset_id": "missing", "reason": "missing asset_id"})
            continue

        output_dir = output_root / asset_id
        profiles: Dict[str, str] = {}

        try:
            if blender_exe is None:
                raise RuntimeError("blender executable not available")

            for profile in PROFILE_NAMES:
                output_path = output_dir / f"{asset_id}_{profile}.glb"
                _run_blender(asset, profile, output_path, blender_exe)
                profiles[profile] = _relative(output_path)

            preview_path = output_dir / f"{asset_id}_preview.png"
            _render_preview(asset, preview_path)

            metadata = {
                "asset_id": asset_id,
                "label": asset.get("label"),
                "category": asset.get("category"),
                "asset_type": asset.get("asset_type"),
                "source_type": "landscape_catalog_pilot",
                "generation_mode": "blender_generated",
                "proxy_glb": profiles["proxy"],
                "full_glb": profiles["full"],
                "hero_glb": profiles["hero"],
                "preview": _relative(preview_path),
                "metadata_comercial": {
                    "categoria": asset.get("categoria") or asset.get("category"),
                    "maintenance_hint": asset.get("maintenance_hint"),
                    "outdoor_tags": asset.get("outdoor_tags") or [],
                    "biome": asset.get("biome"),
                    "porte": asset.get("porte"),
                },
                "generated_at": _now_iso(),
            }
            metadata_path = output_dir / f"{asset_id}_metadata.json"
            metadata_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
            registry_items.append(metadata)
        except Exception as exc:
            failures.append({"asset_id": asset_id, "reason": str(exc)})

    registry = {
        "generated_at": _now_iso(),
        "source_type": "landscape_catalog_pilot",
        "generation_mode": "blender_generated" if blender_exe else "not_available",
        "blender_executable": str(blender_exe) if blender_exe else None,
        "count": len(registry_items),
        "manifest_path": _relative(manifest_path),
        "output_root": _relative(output_root),
        "items": registry_items,
        "failures": failures,
    }
    registry_path.parent.mkdir(parents=True, exist_ok=True)
    registry_path.write_text(json.dumps(registry, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    print(json.dumps(registry, indent=2, ensure_ascii=True))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
