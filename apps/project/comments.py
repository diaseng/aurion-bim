from datetime import datetime
from typing import List, Dict, Any

_comments: Dict[str, List[Dict[str, Any]]] = {}

def add_comment(issue_id: str, user: str, text: str) -> Dict[str, Any]:
    comment = {
        "user": user,
        "text": text,
        "timestamp": datetime.utcnow().isoformat()
    }
    if issue_id not in _comments:
        _comments[issue_id] = []
    _comments[issue_id].append(comment)
    return comment

def list_comments(issue_id: str) -> List[Dict[str, Any]]:
    return _comments.get(issue_id, [])
