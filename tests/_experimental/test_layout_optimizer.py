import os
import sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from apps.ai.layout_optimizer import optimize_floorplan, score_layout

def test_score_layout():
    layout = {"rooms": [{"type": "living"}, {"type": "bedroom"}]}
    score = score_layout(layout)
    assert 0.5 <= score <= 1.0

def test_optimize_floorplan():
    layout = {"rooms": [{"type": "living"}, {"type": "bedroom"}]}
    optimized = optimize_floorplan(layout)
    assert optimized == layout
