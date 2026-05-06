from apps.project.tasks import create_task, assign_task, complete_task

def test_create_assign_complete_task():
    task = create_task({
        "id": "T1",
        "issue_id": "ISS001",
        "assigned_to": None,
        "status": "open",
        "due_date": "2024-07-01"
    })
    assert task.id == "T1"
    assign_task("T1", "bob")
    assert task.assigned_to == "bob"
    complete_task("T1")
    assert task.status == "completed"
