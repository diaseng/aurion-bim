import os
from typing import List, Dict

class CollaborationSession:
    def __init__(self, project_id: str, revision_id: str):
        self.project_id = project_id
        self.revision_id = revision_id
        self.users: List[str] = []
        self.active_elements: List[str] = []
        self.locks: Dict[str, str] = {}

    def to_dict(self):
        return {
            "project_id": self.project_id,
            "revision_id": self.revision_id,
            "users": self.users,
            "active_elements": self.active_elements,
            "locks": self.locks
        }

_sessions: Dict[str, CollaborationSession] = {}

def create_session(project_id: str, revision_id: str) -> CollaborationSession:
    session_id = f"{project_id}:{revision_id}"
    session = CollaborationSession(project_id, revision_id)
    _sessions[session_id] = session
    return session

def join_session(project_id: str, revision_id: str, user_id: str) -> CollaborationSession:
    session_id = f"{project_id}:{revision_id}"
    session = _sessions.get(session_id)
    if session and user_id not in session.users:
        session.users.append(user_id)
    return session

def leave_session(project_id: str, revision_id: str, user_id: str) -> CollaborationSession:
    session_id = f"{project_id}:{revision_id}"
    session = _sessions.get(session_id)
    if session and user_id in session.users:
        session.users.remove(user_id)
    return session

def get_active_sessions() -> List[dict]:
    return [s.to_dict() for s in _sessions.values()]
