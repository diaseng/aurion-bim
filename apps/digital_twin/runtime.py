import os
import json
from typing import Dict, Any

class DigitalTwinInstance:
    def __init__(self, project_id: str, revision: str, state: Dict[str, Any]):
        self.project_id = project_id
        self.revision = revision
        self.state = state

    def to_dict(self):
        return {
            "project_id": self.project_id,
            "revision": self.revision,
            "state": self.state
        }

def create_twin(project_id: str, revision: str, state: Dict[str, Any]) -> DigitalTwinInstance:
    return DigitalTwinInstance(project_id, revision, state)

def update_twin(twin: DigitalTwinInstance, new_state: Dict[str, Any]) -> None:
    twin.state.update(new_state)

def get_twin_state(twin: DigitalTwinInstance) -> Dict[str, Any]:
    return twin.to_dict()
