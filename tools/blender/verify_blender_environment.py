from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List


ROOT = Path(__file__).resolve().parents[2]
BLENDER_SCRIPT = ROOT / "tools" / "blender" / "generate_bim_library_asset.py"
REPORT_PATH = ROOT / "docs" / "reports" / "blender_environment_report.md"
JSON_PATH = ROOT / "docs" / "reports" / "blender_environment_report.json"
VERIFY_OUTPUT = ROOT / "catalog" / "generated_assets" / "_verification"

BLENDER_EXECUTABLE_CANDIDATES = (
    r"C:\aurion\blender\4.5.6\blender.exe",
    r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe",
    r"C:\Program Files\Blender Foundation\Blender\blender.exe",
)

PLUGIN_PATTERNS = {
    "bonsai": ("bonsai",),
    "ifcopenshell": ("ifcopenshell",),
    "sverchok": ("sverchok",),
    "blendergis": ("blendergis",),
}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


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


def _run(command: List[str], *, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, cwd=str(cwd or ROOT), check=True, capture_output=True, text=True)


def _detect_plugin_paths() -> Dict[str, List[str]]:
    blender_root = Path(os.environ.get("APPDATA", "")) / "Blender Foundation" / "Blender" / "4.5"
    bases = [
        blender_root / "extensions",
        blender_root / "scripts" / "addons",
    ]
    hits: Dict[str, List[str]] = {key: [] for key in PLUGIN_PATTERNS}
    for base in bases:
        if not base.exists():
            continue
        for plugin_name, patterns in PLUGIN_PATTERNS.items():
            for path in base.rglob("*"):
                if not path.exists():
                    continue
                parts = {part.lower() for part in path.parts}
                lowered_name = path.name.lower()
                if any(pattern in parts or lowered_name == pattern for pattern in patterns):
                    hits[plugin_name].append(str(path))
    return {key: sorted(set(value))[:24] for key, value in hits.items()}


def _query_blender_addons(blender_exe: Path) -> Dict[str, Any]:
    expression = (
        "import addon_utils, json;"
        "mods=[{'module': m.__name__, 'name': getattr(m,'bl_info',{}).get('name')} for m in addon_utils.modules()];"
        "print(json.dumps(mods))"
    )
    result = _run([str(blender_exe), "--factory-startup", "-b", "--python-expr", expression])
    lines = [line.strip() for line in result.stdout.splitlines() if line.strip()]
    addon_line = next((line for line in reversed(lines) if line.startswith("[")), "[]")
    addons = json.loads(addon_line)
    return {"addons": addons, "stdout_tail": lines[-8:]}


def _run_headless_job(blender_exe: Path) -> Dict[str, Any]:
    VERIFY_OUTPUT.mkdir(parents=True, exist_ok=True)
    out_path = VERIFY_OUTPUT / "aurion_verify_door_hero.glb"
    spec = {
        "asset_id": "aurion_verify_door",
        "asset_type": "door",
        "profile": "hero",
        "dimensions": {"width": 0.9, "height": 2.1, "thickness": 0.05},
    }
    with tempfile.NamedTemporaryFile("w", suffix=".json", encoding="utf-8", delete=False) as handle:
        json.dump(spec, handle, indent=2, ensure_ascii=True)
        spec_path = Path(handle.name)
    try:
        result = _run(
            [
                str(blender_exe),
                "--factory-startup",
                "-b",
                "-P",
                str(BLENDER_SCRIPT),
                "--",
                str(spec_path),
                str(out_path),
            ]
        )
    finally:
        spec_path.unlink(missing_ok=True)
    return {
        "ok": out_path.exists() and out_path.stat().st_size > 0,
        "output_path": str(out_path),
        "size_bytes": out_path.stat().st_size if out_path.exists() else 0,
        "stdout_tail": [line for line in result.stdout.splitlines() if line.strip()][-8:],
        "stderr_tail": [line for line in result.stderr.splitlines() if line.strip()][-8:],
    }


def verify_blender_environment() -> Dict[str, Any]:
    blender_exe = _find_blender()
    report: Dict[str, Any] = {
        "generated_at": _now_iso(),
        "blender_found": bool(blender_exe),
        "blender_executable": str(blender_exe) if blender_exe else None,
        "version": None,
        "plugin_paths": _detect_plugin_paths(),
        "addons": [],
        "headless_job": {"ok": False},
    }
    if not blender_exe:
        return report

    version_result = _run([str(blender_exe), "--version"])
    report["version"] = version_result.stdout.splitlines()[0].strip() if version_result.stdout else None
    addon_result = _query_blender_addons(blender_exe)
    report["addons"] = addon_result["addons"]
    report["headless_job"] = _run_headless_job(blender_exe)
    return report


def write_reports(payload: Dict[str, Any]) -> None:
    JSON_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    plugin_paths = payload.get("plugin_paths") or {}
    addons = payload.get("addons") or []
    addon_names = {str(item.get("name") or "").lower() for item in addons if isinstance(item, dict)}
    lines = [
        "# Blender Environment Report",
        "",
        f"Generated at: `{payload.get('generated_at')}`",
        "",
        "## Runtime",
        "",
        f"- Blender found: `{payload.get('blender_found')}`",
        f"- Executable: `{payload.get('blender_executable') or 'n/a'}`",
        f"- Version: `{payload.get('version') or 'n/a'}`",
        "",
        "## Plugins",
        "",
        f"- Bonsai detected: `{bool(plugin_paths.get('bonsai') or 'bonsai' in addon_names)}`",
        f"- IfcOpenShell detected: `{bool(plugin_paths.get('ifcopenshell'))}`",
        f"- Sverchok detected: `{bool(plugin_paths.get('sverchok'))}`",
        f"- BlenderGIS detected: `{bool(plugin_paths.get('blendergis'))}`",
        "",
        "## Headless Job",
        "",
        f"- OK: `{(payload.get('headless_job') or {}).get('ok')}`",
        f"- Output: `{(payload.get('headless_job') or {}).get('output_path') or 'n/a'}`",
        f"- Size bytes: `{(payload.get('headless_job') or {}).get('size_bytes') or 0}`",
        "",
        "## Notes",
        "",
        "- SAFE MODE remains active: if Blender categories are unsupported or a headless export fails, the pipeline still falls back to template/trimesh generation.",
        "- Bonsai/IfcOpenShell is available locally in the Blender 4.5 environment used for Sprint 49.",
        "- Plugin detection now scans both Blender extensions and user add-ons to reflect SAFE MODE installs more faithfully.",
    ]
    REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    payload = verify_blender_environment()
    write_reports(payload)
    print(json.dumps(payload, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
