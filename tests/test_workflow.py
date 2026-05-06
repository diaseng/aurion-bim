from apps.project.workflow import change_status, validate_transition

def test_status_transitions():
    assert validate_transition("open", "in_progress")
    assert validate_transition("in_progress", "review")
    assert not validate_transition("closed", "open")
    assert change_status("ISS001", "in_progress")
