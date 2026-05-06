import sys
import os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from apps.api.public_api import create_project, get_projects

def test_create_project():
    project = create_project({"name": "Test Project"})
    assert project["name"] == "Test Project"

def test_get_projects():
    create_project({"name": "Another Project"})
    projects = get_projects()
    assert any(p["name"] == "Another Project" for p in projects)
