import sys
import os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
import json
from apps.ai.project_generator import ProjectRequest, generate_project
from apps.ai.layout_optimizer import optimize_floorplan
from apps.simulation.energy_simulation import simulate_energy_load
from apps.urban.city_model import generate_city_block
from apps.plugins.marketplace_core import publish_plugin, install_plugin

def run_godmode_pipeline():
    project_id = "GODMODE001"
    os.makedirs(os.path.join("projects", project_id), exist_ok=True)
    # Generate project
    req = ProjectRequest(800, 2, ["living", "kitchen", "bedroom", "bathroom", "garage"])
    project = generate_project(req)
    # Optimize layout
    layout = {"rooms": req.rooms}
    optimized = optimize_floorplan(layout)
    # Simulate energy
    energy = simulate_energy_load({"area": 800})
    # Create urban block
    block = generate_city_block({"plots": [1,2,3], "buildings": ["A","B"]})
    # Publish plugin
    plugin = publish_plugin({"name": "plugin_example", "version": "1.0", "author": "dev", "entrypoint": "plugins.example"})
    # Install plugin
    installed = install_plugin("plugin_example")
    # Save report
    report = {
        "project": project,
        "optimized_layout": optimized,
        "energy": energy,
        "urban_block": {"plots": block.plots, "buildings": block.buildings},
        "plugin": {"name": plugin.name, "version": plugin.version},
        "installed": installed
    }
    report_path = os.path.join("projects", project_id, "godmode_report.json")
    with open(report_path, "w") as f:
        json.dump(report, f, indent=2)
    return report_path

if __name__ == "__main__":
    print(run_godmode_pipeline())
