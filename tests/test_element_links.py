from apps.project.element_links import link_issue_to_element, get_issues_for_element
from apps.project.issues import create_issue

def test_link_and_get_issues_for_element():
    create_issue({
        "id": "ISS010",
        "project_id": "P1",
        "revision_id": "r1",
        "title": "Element test",
        "description": "desc",
        "elements": ["elem_1"],
        "discipline": "core",
        "status": "open",
        "priority": "medium"
    })
    link_issue_to_element("ISS010", "elem_1")
    issues = get_issues_for_element("elem_1")
    assert "ISS010" in issues
