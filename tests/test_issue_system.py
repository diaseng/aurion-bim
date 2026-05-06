import os
import sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from apps.project.issues import create_issue, update_issue, close_issue, list_issues

def test_create_issue():
    data = {
        "id": "ISS001",
        "project_id": "P1",
        "revision_id": "r1",
        "title": "Pipe clash with wall",
        "description": "Pipe intersects wall",
        "elements": ["pipe_1", "wall_3"],
        "discipline": "netuno",
        "status": "open",
        "priority": "high"
    }
    issue = create_issue(data)
    assert issue.id == "ISS001"

def test_update_issue():
    create_issue({
        "id": "ISS002",
        "project_id": "P1",
        "revision_id": "r1",
        "title": "Test",
        "description": "Test",
        "elements": [],
        "discipline": "vesta",
        "status": "open",
        "priority": "low"
    })
    assert update_issue("ISS002", {"title": "Updated"})

def test_close_issue():
    create_issue({
        "id": "ISS003",
        "project_id": "P1",
        "revision_id": "r1",
        "title": "Test",
        "description": "Test",
        "elements": [],
        "discipline": "vesta",
        "status": "open",
        "priority": "low"
    })
    assert close_issue("ISS003")
    issues = list_issues("P1")
    assert any(i["id"] == "ISS003" and i["status"] == "closed" for i in issues)
