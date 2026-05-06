import pytest
from apps.collaboration.realtime_sync import apply_realtime_update

def test_edit_element_and_delta():
    central_model = {"W1": {"height": 3.0}}
    delta = {"height": 4.0}
    updated = apply_realtime_update("W1", "u1", delta, central_model)
    assert updated["W1"]["height"] == 4.0
