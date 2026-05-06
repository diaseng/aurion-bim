import os
import json
from datetime import datetime
from typing import List, Dict, Any

_issues: List[Dict[str, Any]] = []

class Issue:
    def __init__(self, id, project_id, revision_id, title, description, elements, discipline, status, priority, created_at=None, comments=None):
        self.id = id
        self.project_id = project_id
        self.revision_id = revision_id
        self.title = title
        self.description = description
        self.elements = elements
        self.discipline = discipline
        self.status = status
        self.priority = priority
        self.created_at = created_at or datetime.utcnow().isoformat()
        self.comments = comments or []

    def to_dict(self):
        return self.__dict__

def create_issue(data: Dict[str, Any]) -> Issue:
    issue = Issue(**data)
    _issues.append(issue.to_dict())
    return issue

def update_issue(issue_id: str, updates: Dict[str, Any]) -> bool:
    for issue in _issues:
        if issue["id"] == issue_id:
            issue.update(updates)
            return True
    return False

def close_issue(issue_id: str) -> bool:
    return update_issue(issue_id, {"status": "closed"})

def list_issues(project_id: str = None) -> List[Dict[str, Any]]:
    if project_id:
        return [i for i in _issues if i["project_id"] == project_id]
    return list(_issues)
