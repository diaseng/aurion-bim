import pytest
from apps.collaboration.conflicts import detect_clashes

def test_pipe_intersect_wall():
    elements = [
        {"id": "pipe_1", "geometry": "A", "discipline": "netuno"},
        {"id": "wall_3", "geometry": "A", "discipline": "vesta"}
    ]
    clashes = detect_clashes(elements)
    assert any("pipe_1" in c["elements"] and "wall_3" in c["elements"] for c in clashes)

def test_beam_intersect_duct():
    elements = [
        {"id": "beam_1", "geometry": "B", "discipline": "jupiter"},
        {"id": "duct_2", "geometry": "B", "discipline": "netuno"}
    ]
    clashes = detect_clashes(elements)
    assert any("beam_1" in c["elements"] and "duct_2" in c["elements"] for c in clashes)
