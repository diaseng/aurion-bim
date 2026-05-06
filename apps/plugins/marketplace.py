from typing import List, Dict, Any

_marketplace: List[Dict[str, Any]] = []

def publish_plugin(data: Dict[str, Any]) -> bool:
    _marketplace.append(data)
    return True

def install_plugin(name: str) -> bool:
    for plugin in _marketplace:
        if plugin["name"] == name:
            return True
    return False

def remove_plugin(name: str) -> bool:
    for plugin in _marketplace:
        if plugin["name"] == name:
            _marketplace.remove(plugin)
            return True
    return False
