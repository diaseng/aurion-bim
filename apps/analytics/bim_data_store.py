import os
import json
from typing import Dict, Any, List

class BIMDataStore:
    def __init__(self, base_dir="projects"):
        self.base_dir = base_dir
        os.makedirs(self.base_dir, exist_ok=True)

    def _metrics_path(self, project_id, revision=None):
        if revision:
            return os.path.join(self.base_dir, project_id, "revisions", revision, "metrics.json")
        return os.path.join(self.base_dir, project_id, "metrics.json")

    def store_revision_metrics(self, project_id: str, revision: str, metrics: Dict[str, Any]):
        path = self._metrics_path(project_id, revision)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            json.dump(metrics, f, indent=2)

    def load_project_metrics(self, project_id: str, revision: str = None) -> Dict[str, Any]:
        path = self._metrics_path(project_id, revision)
        if not os.path.exists(path):
            return {}
        with open(path) as f:
            return json.load(f)

    def compare_revisions(self, project_id: str, rev_a: str, rev_b: str) -> Dict[str, Any]:
        metrics_a = self.load_project_metrics(project_id, rev_a)
        metrics_b = self.load_project_metrics(project_id, rev_b)
        diff = {}
        for k in set(metrics_a) | set(metrics_b):
            diff[k] = metrics_b.get(k, 0) - metrics_a.get(k, 0)
        return diff
