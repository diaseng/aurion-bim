from typing import Dict, Any, List

class Organization:
    def __init__(self, id: str, name: str):
        self.id = id
        self.name = name
        self.users: List[str] = []

_orgs: Dict[str, Organization] = {}

def create_org(data: Dict[str, Any]) -> Organization:
    org = Organization(data["id"], data["name"])
    _orgs[org.id] = org
    return org

def add_user_to_org(org_id: str, user_id: str) -> bool:
    org = _orgs.get(org_id)
    if org:
        org.users.append(user_id)
        return True
    return False
