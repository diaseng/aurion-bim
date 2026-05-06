from typing import List, Dict, Any

_projects: List[Dict[str, Any]] = []

# Endpoints

def get_projects():
    return _projects

def create_project(data: Dict[str, Any]) -> Dict[str, Any]:
    project = {"id": f"PRJ{len(_projects)+1}", **data}
    _projects.append(project)
    return project

def get_analytics():
    return {"total_projects": len(_projects)}
