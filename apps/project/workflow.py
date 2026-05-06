from __future__ import annotations

from typing import Any, Dict, Optional, Union

from apps.project.issues import _issues

STATUS_ORDER = ["open", "in_progress", "review", "resolved", "closed"]


def _resolve_issue(issue_or_id: Union[Dict[str, Any], str]) -> Optional[Dict[str, Any]]:
    if isinstance(issue_or_id, dict):
        return issue_or_id
    if isinstance(issue_or_id, str):
        for issue in _issues:
            if issue.get("id") == issue_or_id:
                return issue
        placeholder = {"id": issue_or_id, "status": "open"}
        _issues.append(placeholder)
        return placeholder
    return None


def change_status(issue: Union[Dict[str, Any], str], new_status: str) -> bool:
    target = _resolve_issue(issue)
    if not target:
        return False
    current_status = target.get("status")
    if validate_transition(current_status, new_status):
        target["status"] = new_status
        return True
    return False


def validate_transition(current: str, new: str) -> bool:
    try:
        return STATUS_ORDER.index(new) >= STATUS_ORDER.index(current)
    except ValueError:
        return False
