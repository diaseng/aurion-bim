import os
import sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from apps.project.issues import create_issue, list_issues
from apps.project.comments import add_comment, list_comments
from apps.project.tasks import create_task, assign_task, complete_task
from apps.project.workflow import change_status
from apps.project.element_links import link_issue_to_element, get_issues_for_element
from apps.project.dashboard import generate_project_dashboard

def test_smoke_project_management():
    # Create issue
    issue = create_issue({
        "id": "SMK1",
        "project_id": "SMOKE",
        "revision_id": "r1",
        "title": "Smoke test issue",
        "description": "desc",
        "elements": ["el1"],
        "discipline": "core",
        "status": "open",
        "priority": "high"
    })
    # Add comment
    add_comment("SMK1", user="smoke", text="Smoke comment")
    # Create and assign task
    task = create_task({
        "id": "TSMK1",
        "issue_id": "SMK1",
        "assigned_to": None,
        "status": "open",
        "due_date": "2024-07-01"
    })
    assign_task("TSMK1", "smoke_user")
    complete_task("TSMK1")
    # Change status
    change_status(issue.__dict__, "in_progress")
    # Link to element
    link_issue_to_element("SMK1", "el1")
    issues = get_issues_for_element("el1")
    # Dashboard
    dashboard = generate_project_dashboard([issue.__dict__], [task])
    assert "SMK1" in issues
    assert dashboard["open_issues"] >= 0
    assert dashboard["tasks_in_progress"] >= 0
    assert list_comments("SMK1")[0]["user"] == "smoke"
