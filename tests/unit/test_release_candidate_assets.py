from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EXAMPLES_DIR = ROOT / "examples"


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_release_candidate_examples_are_structurally_complete() -> None:
    example_names = ["house_project", "small_building", "urban_block"]

    for example_name in example_names:
        example_dir = EXAMPLES_DIR / example_name
        manifest = _load_json(example_dir / "manifest.json")
        project = _load_json(example_dir / "project.json")
        latest = _load_json(example_dir / "latest.json")
        revision = _load_json(example_dir / "revisions" / "r0001" / "revision.json")
        central_model = _load_json(example_dir / "revisions" / "r0001" / "central_model.json")
        viewer_scene = _load_json(example_dir / "viewer_scene.json")

        assert manifest["project_id"] == project["project_id"] == latest["project_id"] == revision["project_id"] == central_model["project_id"]
        assert manifest["active_revision"] == project["active_revision"] == latest["revision_id"] == revision["revision_id"] == central_model["revision_id"] == "r0001"
        assert manifest["disciplines"] == project["disciplines"] == central_model["disciplines"]
        assert central_model["elements"], f"{example_name} should include central model elements"
        assert viewer_scene["elements"], f"{example_name} should include viewer elements"
        assert viewer_scene["totalElements"] == len(viewer_scene["elements"])


def test_release_candidate_docs_and_scripts_exist() -> None:
    expected_paths = [
        ROOT / "VERSION",
        ROOT / "RELEASE_NOTES_v1.md",
        ROOT / "LAUNCH_CHECKLIST.md",
        ROOT / "docs" / "INSTALL.md",
        ROOT / "docs" / "GETTING_STARTED.md",
        ROOT / "docs" / "FIRST_PROJECT.md",
        ROOT / "scripts" / "start_backend.py",
        ROOT / "scripts" / "start_frontend.sh",
        ROOT / "scripts" / "run_aurion_local.sh",
    ]

    for path in expected_paths:
        assert path.exists(), f"Missing release candidate asset: {path}"

    assert (ROOT / "VERSION").read_text(encoding="utf-8").strip() == "Aurion BIM v1.0.0"
