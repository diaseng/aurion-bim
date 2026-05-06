from apps.ai.layout_generator import LayoutRequest, generate_layout, optimize_layout

def test_generate_layout():
    req = LayoutRequest("P001", 120, ["living", "kitchen", "bedroom", "bathroom"], {"min_bedroom":12, "min_living":20})
    layout = generate_layout(req)
    assert "rooms" in layout
    assert len(layout["rooms"]) == 4
    assert layout["rooms"][0]["type"] == "living"

def test_optimize_layout():
    req = LayoutRequest("P001", 120, ["living", "bedroom"], {"min_bedroom":12, "min_living":20})
    layout = generate_layout(req)
    optimized = optimize_layout(layout, req.constraints)
    assert optimized == layout
