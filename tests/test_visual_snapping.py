from apps.editor.snapping_visual import find_snap_point, apply_snap

def test_grid_snap():
    cursor = {"x": 2.3, "y": 3.7, "z": 0}
    snap = find_snap_point(cursor, "grid_snap")
    assert snap == {"x": 2.0, "y": 4.0, "z": 0.0}

def test_apply_snap():
    el = {"id": "W1"}
    point = {"x": 1, "y": 1, "z": 0}
    apply_snap(el, point)
    assert el["position"] == point
