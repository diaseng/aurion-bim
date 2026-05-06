import os
import json
from datetime import datetime

def generate_coordination_report(project_id: str, clashes: list, disciplines: list, last_sync: str) -> str:
    report = {
        "clashes": len(clashes),
        "disciplines": disciplines,
        "last_sync": last_sync
    }
    report_dir = os.path.join("projects", project_id, "coordination")
    os.makedirs(report_dir, exist_ok=True)
    report_path = os.path.join(report_dir, "report.json")
    with open(report_path, "w") as f:
        json.dump(report, f, indent=2)
    return report_path
