from typing import List, Dict, Any

class PluginModel:
    def __init__(self, name: str, version: str, author: str, entrypoint: str):
        self.name = name
        self.version = version
        self.author = author
        self.entrypoint = entrypoint

_plugins: List[PluginModel] = []

def publish_plugin(data: Dict[str, Any]) -> PluginModel:
    plugin = PluginModel(data["name"], data["version"], data["author"], data["entrypoint"])
    _plugins.append(plugin)
    return plugin

def search_plugins(query: str) -> List[Dict[str, Any]]:
    return [{"name": p.name, "version": p.version, "author": p.author, "entrypoint": p.entrypoint} for p in _plugins if query in p.name]

def install_plugin(name: str) -> bool:
    for plugin in _plugins:
        if plugin.name == name:
            return True
    return False
