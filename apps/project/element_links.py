from typing import Dict, List

_element_issues: Dict[str, List[str]] = {}


def link_issue_to_element(issue_id: str, element_id: str) -> None:
    if element_id not in _element_issues:
        _element_issues[element_id] = []
    if issue_id not in _element_issues[element_id]:
        _element_issues[element_id].append(issue_id)

def get_issues_for_element(element_id: str) -> List[str]:
    return _element_issues.get(element_id, [])
