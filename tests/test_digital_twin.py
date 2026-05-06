from apps.digital_twin.runtime import create_twin, update_twin, get_twin_state

def test_create_twin():
    state = {"elements": [], "metrics": {}}
    twin = create_twin("P1", "r1", state)
    assert twin.project_id == "P1"
    assert twin.revision == "r1"

def test_update_and_get_state():
    state = {"elements": [], "metrics": {}}
    twin = create_twin("P1", "r1", state)
    update_twin(twin, {"metrics": {"walls": 10}})
    s = get_twin_state(twin)
    assert s["state"]["metrics"]["walls"] == 10
