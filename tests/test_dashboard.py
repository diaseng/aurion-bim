from apps.project.dashboard import generate_project_dashboard
from apps.project.issues import create_issue
from apps.project.tasks import create_task

def test_generate_project_dashboard():
    issue = {
        "id": "ISS100",
        "project_id": "P2",
        "revision_id": "r1",
        "title": "Dashboard test",
        "description": "desc",
        "elements": [],
        "discipline": "core",
        "status": "open",
        "priority": "medium"
    }
    create_issue(issue)
    task = {
        "id": "T100",
        "issue_id": "ISS100",
        "assigned_to": "alice",
        "status": "in_progress",
        "due_date": "2024-07-01"
    }
    create_task(task)
    issues = [issue]
    tasks = [task]
    dashboard = generate_project_dashboard(issues, tasks)
    assert dashboard["open_issues"] >= 1
    assert dashboard["tasks_in_progress"] >= 1
