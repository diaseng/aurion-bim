from apps.project.issues import create_issue, update_issue, close_issue, list_issues
from apps.project.comments import add_comment, list_comments
from apps.project.tasks import create_task, assign_task, complete_task
from apps.project.workflow import change_status, validate_transition
from apps.project.element_links import link_issue_to_element, get_issues_for_element
from apps.project.dashboard import generate_project_dashboard

# API endpoint stubs (for future integration with FastAPI/Flask or similar)
def api_create_issue(data):
    return create_issue(data)

def api_update_issue(issue_id, data):
    return update_issue(issue_id, data)

def api_close_issue(issue_id):
    return close_issue(issue_id)

def api_list_issues(project_id):
    return list_issues(project_id)

def api_add_comment(issue_id, user, text):
    return add_comment(issue_id, user, text)

def api_list_comments(issue_id):
    return list_comments(issue_id)

def api_create_task(data):
    return create_task(data)

def api_assign_task(task_id, user):
    return assign_task(task_id, user)

def api_complete_task(task_id):
    return complete_task(task_id)

def api_change_status(issue_id, new_status):
    return change_status(issue_id, new_status)

def api_link_issue_to_element(issue_id, element_id):
    return link_issue_to_element(issue_id, element_id)

def api_get_issues_for_element(element_id):
    return get_issues_for_element(element_id)

def api_generate_project_dashboard(project_id):
    return generate_project_dashboard(project_id)
