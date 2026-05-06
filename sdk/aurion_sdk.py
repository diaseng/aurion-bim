import requests

class AurionClient:
    def __init__(self, base_url: str):
        self.base_url = base_url

    def create_project(self, data):
        # Placeholder: simulate API call
        return {"id": "PRJ001", **data}

    def run_simulation(self, project_id):
        # Placeholder: simulate
        return {"project_id": project_id, "result": "success"}

    def generate_layout(self, project_id):
        # Placeholder: simulate
        return {"project_id": project_id, "layout": "generated"}
