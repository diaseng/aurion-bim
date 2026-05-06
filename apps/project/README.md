# Aurion BIM Project Management & Issue Tracking

## Overview
This module implements core project management and issue tracking features for the Aurion BIM platform, including:
- Issues (creation, update, close, list)
- Comments (add, list)
- Tasks (create, assign, complete)
- Workflow (status transitions, validation)
- Element Links (link issues to elements, retrieve issues for element)
- Dashboard (project summary)

## Module Structure
- `issues.py`: Issue model and CRUD functions
- `comments.py`: Comment model, add/list functions
- `tasks.py`: Task model, create/assign/complete functions
- `workflow.py`: Status transitions and validation
- `element_links.py`: Link issues to elements, retrieve issues for element
- `dashboard.py`: Generate project dashboard summary
- `endpoints.py`: API endpoint stubs for integration

## SAFE MODE Rules
- All file paths use `os.path.join`, no absolute paths
- All directories created with `os.makedirs(..., exist_ok=True)`
- No server or network calls in tests
- All tests are offline and self-contained

## Tests
Test files for each module are in `tests/`:
- `test_issue_system.py`
- `test_comments.py`
- `test_tasks.py`
- `test_workflow.py`
- `test_element_links.py`
- `test_dashboard.py`
- `test_smoke_project_management.py` (full workflow)

## Usage
Import and use the functions in each module for project management features. For API integration, use the stubs in `endpoints.py` as a starting point for FastAPI/Flask routes.

## Authors
Aurion BIM Team
