import os
import sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import json
from apps.analytics.bim_data_store import BIMDataStore
from apps.analytics.metrics_engine import compute_revision_metrics
from apps.analytics.dashboard_data import generate_dashboard

def run_smoke_workflow(project, revision):
    os.makedirs(os.path.join('projects', project), exist_ok=True)
    store = BIMDataStore()
    elements = [
        {"type": "wall", "area": 10, "volume": 20},
        {"type": "door", "area": 2, "volume": 1}
    ]
    metrics = compute_revision_metrics(elements)
    store.store_revision_metrics(project, revision, metrics)
    loaded = store.load_project_metrics(project, revision)
    dashboard = generate_dashboard(loaded, {"cost_total": 5000}, 2)
    report = {
        "project": project,
        "revision": revision,
        "metrics": loaded,
        "dashboard": dashboard
    }
    report_path = os.path.join('projects', project, 'analytics_report.json')
    with open(report_path, 'w') as f:
        json.dump(report, f, indent=2)
    return report_path

if __name__ == "__main__":
    run_smoke_workflow("demo_project", "rev1")
