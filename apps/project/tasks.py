from datetime import datetime
from typing import Any, Dict, List


class TaskRecord(dict):
    """Dict-backed task record compatible with key and attribute access."""

    def __getattr__(self, name: str) -> Any:
        try:
            return self[name]
        except KeyError as exc:
            raise AttributeError(name) from exc

    def __setattr__(self, name: str, value: Any) -> None:
        self[name] = value


tasks: List[TaskRecord] = []


def create_task(data: Dict[str, Any]) -> TaskRecord:
    task = TaskRecord(data.copy())
    tasks.append(task)
    return task

def assign_task(task_id: str, user_id: str) -> bool:
    for task in tasks:
        if task["id"] == task_id:
            task["assigned_to"] = user_id
            task["status"] = "in_progress"
            return True
    return False

def complete_task(task_id: str) -> bool:
    for task in tasks:
        if task["id"] == task_id:
            task["status"] = "completed"
            task["completed_at"] = datetime.utcnow().isoformat()
            return True
    return False
