from typing import List, Dict, Any

def generate_project_dashboard(issues: List[Dict[str, Any]], tasks: List[Dict[str, Any]]) -> Dict[str, Any]:
    open_issues = sum(1 for i in issues if i["status"] == "open")
    resolved_issues = sum(1 for i in issues if i["status"] in ("resolved", "closed"))
    tasks_in_progress = sum(1 for t in tasks if t["status"] == "in_progress")
    disciplines = list(set(i["discipline"] for i in issues))
    return {
        "open_issues": open_issues,
        "resolved_issues": resolved_issues,
        "tasks_in_progress": tasks_in_progress,
        "disciplines": disciplines
    }
