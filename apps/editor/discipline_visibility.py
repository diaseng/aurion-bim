from typing import List, Dict, Any

_visible_disciplines: set = set()


def toggle_discipline(discipline: str) -> None:
    if discipline in _visible_disciplines:
        _visible_disciplines.remove(discipline)
    else:
        _visible_disciplines.add(discipline)


def get_visible_elements(elements: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [el for el in elements if el.get("discipline") in _visible_disciplines]
