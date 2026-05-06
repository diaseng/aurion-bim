import pytest
from apps.collaboration.session_manager import create_session, join_session, leave_session, get_active_sessions

def test_create_session():
    session = create_session("P001", "r0004")
    assert session.project_id == "P001"
    assert session.revision_id == "r0004"

def test_join_leave_user():
    session = create_session("P002", "r0005")
    join_session("P002", "r0005", "u1")
    assert "u1" in session.users
    leave_session("P002", "r0005", "u1")
    assert "u1" not in session.users

def test_get_active_sessions():
    create_session("P003", "r0006")
    sessions = get_active_sessions()
    assert any(s["project_id"] == "P003" for s in sessions)
