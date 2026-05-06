import time
from typing import List, Dict, Any

_changes: List[Dict[str, Any]] = []

def record_change(change_type: str, element_id: str, user: str, delta: dict) -> None:
    event = {
        "type": change_type,
        "element_id": element_id,
        "user": user,
        "timestamp": time.time(),
        "delta": delta
    }
    _changes.append(event)

def get_changes_since(timestamp: float) -> List[Dict[str, Any]]:
    return [c for c in _changes if c["timestamp"] >= timestamp]
