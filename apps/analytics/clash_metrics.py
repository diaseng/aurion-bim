from typing import List, Dict, Any

def count_clashes(clashes: List[Dict[str, Any]]) -> int:
    return len(clashes)

def group_clashes_by_discipline(clashes: List[Dict[str, Any]]) -> Dict[str, int]:
    groups = {}
    for c in clashes:
        a = c.get("discipline_a", "unknown")
        b = c.get("discipline_b", "unknown")
        for d in (a, b):
            groups[d] = groups.get(d, 0) + 1
    return groups
