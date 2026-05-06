from typing import Dict, Optional

_locks: Dict[str, str] = {}

def lock_element(element_id: str, user_id: str) -> bool:
    if element_id in _locks:
        return False  # Already locked
    _locks[element_id] = user_id
    return True

def unlock_element(element_id: str) -> bool:
    if element_id in _locks:
        del _locks[element_id]
        return True
    return False

def check_lock(element_id: str) -> Optional[str]:
    return _locks.get(element_id)
