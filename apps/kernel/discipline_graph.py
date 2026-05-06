from typing import List, Dict, Any

def build_graph(elements: List[Dict[str, Any]]) -> Dict[str, Any]:
    graph = {}
    for el in elements:
        node = el["id"]
        graph[node] = {
            "node": node,
            "discipline": el.get("discipline", "unknown"),
            "relations": el.get("relations", [])
        }
    return graph

def find_dependencies(graph: Dict[str, Any], element_id: str) -> List[Dict[str, Any]]:
    node = graph.get(element_id)
    if not node:
        return []
    return node["relations"]

def update_graph_after_edit(graph: Dict[str, Any], element_id: str, new_relations: List[Dict[str, Any]]) -> None:
    if element_id in graph:
        graph[element_id]["relations"] = new_relations
