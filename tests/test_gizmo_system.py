from apps.editor.gizmos import create_gizmo, apply_translation, apply_rotation, apply_scale

def test_translation():
    el = {"id": "W1", "position": {"x": 0, "y": 0, "z": 0}}
    apply_translation(el, {"x": 2, "y": 3, "z": 0})
    assert el["position"] == {"x": 2, "y": 3, "z": 0}

def test_rotation():
    el = {"id": "W1", "rotation": 0}
    apply_rotation(el, 90)
    assert el["rotation"] == 90

def test_scale():
    el = {"id": "W1", "scale": 1}
    apply_scale(el, 2)
    assert el["scale"] == 2
