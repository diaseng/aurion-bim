import os
import sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import json
from apps.ai.layout_generator import LayoutRequest, generate_layout
from apps.simulation.energy_simulation import simulate_energy_load
from apps.simulation.daylight import compute_daylight_factor
from apps.mep.mep_elements import create_pipe
from apps.plugins.plugin_registry import register_plugin

def run_smoke_pipeline():
    project_id = "SMOKE001"
    os.makedirs(os.path.join("projects", project_id), exist_ok=True)
    # Generate layout
    req = LayoutRequest(project_id, 120, ["living", "bedroom"], {"min_bedroom":12, "min_living":20})
    layout = generate_layout(req)
    # Energy simulation
    energy = simulate_energy_load({"area": 120})
    # Daylight simulation
    daylight = compute_daylight_factor({"area": 120})
    # Create pipe
    pipe = create_pipe({"id": "P1", "diameter": 10, "length": 20})
    # Install plugin
    plugin = register_plugin({"name": "energy_plus_export", "version": "1.0", "entrypoint": "plugins.energy.export"})
    # Save report
    report = {
        "layout": layout,
        "energy": energy,
        "daylight": daylight,
        "pipe": {"id": pipe.id, "diameter": pipe.diameter, "length": pipe.length},
        "plugin": {"name": plugin.name, "version": plugin.version}
    }
    report_path = os.path.join("projects", project_id, "ai_simulation_report.json")
    with open(report_path, "w") as f:
        json.dump(report, f, indent=2)
    return report_path

if __name__ == "__main__":
    print(run_smoke_pipeline())
