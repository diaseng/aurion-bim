import os
import sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import json
from apps.editor.gizmos import create_gizmo, apply_translation
from apps.editor.snapping_visual import find_snap_point, apply_snap

def run_smoke_workflow(project, revision):
    os.makedirs(os.path.join('projects', project), exist_ok=True)
    wall = {"id": "wall1", "position": {"x": 0, "y": 0, "z": 0}}
    gizmo = create_gizmo(wall, "translate_gizmo")
    apply_translation(wall, {"x": 2, "y": 0, "z": 0})
    snap = find_snap_point(wall["position"], "grid_snap")
    apply_snap(wall, snap)
    # Simulate quantities/cost update and delta publish (stub)
    report = {
        "project": project,
        "revision": revision,
        "wall": wall,
        "gizmo": gizmo.gizmo_type,
        "snap": snap
    }
    report_path = os.path.join('projects', project, 'visual_editor_report.json')
    with open(report_path, 'w') as f:
        json.dump(report, f, indent=2)
    return report_path

if __name__ == "__main__":
    run_smoke_workflow("demo_project", "rev1")
