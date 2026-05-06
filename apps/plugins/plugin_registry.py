from typing import List, Dict, Any

class Plugin:
    def __init__(self, name: str, version: str, entrypoint: str):
        self.name = name
        self.version = version
        self.entrypoint = entrypoint

_plugins: List[Plugin] = []

def register_plugin(data: Dict[str, Any]) -> Plugin:
    plugin = Plugin(data["name"], data["version"], data["entrypoint"])
    _plugins.append(plugin)
    return plugin

def load_plugin(name: str) -> Plugin:
    for plugin in _plugins:
        if plugin.name == name:
            return plugin
    return None

def list_plugins() -> List[Dict[str, Any]]:
    return [{"name": p.name, "version": p.version, "entrypoint": p.entrypoint} for p in _plugins]
