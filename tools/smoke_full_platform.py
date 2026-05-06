import sys
import os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
import json
from apps.auth.organizations import create_org
from apps.auth.users import create_user, authenticate_user
from apps.api.public_api import create_project
from apps.ai.layout_generator import LayoutRequest, generate_layout
from apps.simulation.energy_simulation import simulate_energy_load
from apps.plugins.plugin_registry import register_plugin

def run_smoke_platform():
    org = create_org({"id": "ORG01", "name": "Company"})
    user = create_user({"id": "U001", "email": "user@email.com", "password": "pass123", "organization_id": "ORG01", "role": "admin"})
    login = authenticate_user("user@email.com", "pass123")
    project = create_project({"name": "Test Project"})
    req = LayoutRequest("P001", 120, ["living", "kitchen", "bedroom", "bathroom"], {"min_bedroom":12, "min_living":20})
    layout = generate_layout(req)
    simulation = simulate_energy_load({"area": 120})
    plugin = register_plugin({"name": "energy_plus_export", "version": "1.0", "entrypoint": "plugins.energy.export"})
    report = {
        "org": {"id": org.id, "name": org.name},
        "user": {"id": user.id, "email": user.email},
        "login": login.email if login else None,
        "project": project,
        "layout": layout,
        "simulation": simulation,
        "plugin": {"name": plugin.name, "version": plugin.version}
    }
    with open("aurion_platform_report.json", "w") as f:
        json.dump(report, f, indent=2)
    return "aurion_platform_report.json"

if __name__ == "__main__":
    print(run_smoke_platform())
