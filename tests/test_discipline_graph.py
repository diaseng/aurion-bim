from apps.kernel.discipline_graph import build_graph, find_dependencies, update_graph_after_edit

def test_dependency_creation():
    elements = [
        {"id": "W1", "discipline": "vesta", "relations": [{"type": "supports", "target": "S1"}]},
        {"id": "S1", "discipline": "vesta", "relations": []}
    ]
    graph = build_graph(elements)
    deps = find_dependencies(graph, "W1")
    assert deps[0]["target"] == "S1"

def test_graph_update():
    elements = [
        {"id": "B1", "discipline": "jupiter", "relations": []}
    ]
    graph = build_graph(elements)
    update_graph_after_edit(graph, "B1", [{"type": "supports", "target": "F1"}])
    deps = find_dependencies(graph, "B1")
    assert deps[0]["target"] == "F1"
