from typing import List, Dict, Any

class RoomNode:
    def __init__(self, room_id: str, room_type: str):
        self.room_id = room_id
        self.room_type = room_type
        self.adjacent = []

class AdjacencyGraph:
    def __init__(self):
        self.nodes = {}

    def add_room(self, room_id: str, room_type: str):
        self.nodes[room_id] = RoomNode(room_id, room_type)

    def add_adjacency(self, room_id1: str, room_id2: str):
        self.nodes[room_id1].adjacent.append(room_id2)
        self.nodes[room_id2].adjacent.append(room_id1)

def build_room_graph(rooms: List[Dict[str, Any]]) -> AdjacencyGraph:
    graph = AdjacencyGraph()
    for idx, room in enumerate(rooms):
        graph.add_room(str(idx), room["type"])
    for idx in range(len(rooms)-1):
        graph.add_adjacency(str(idx), str(idx+1))
    return graph

def validate_adjacency(graph: AdjacencyGraph) -> bool:
    # Placeholder: ensure all rooms are connected
    return all(len(node.adjacent) > 0 for node in graph.nodes.values())
