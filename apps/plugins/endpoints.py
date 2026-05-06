from apps.ai.layout_generator import generate_layout
from apps.simulation.energy_simulation import simulate_energy_load
from apps.simulation.daylight import compute_daylight_factor
from apps.mep.mep_elements import create_pipe
from apps.plugins.plugin_registry import register_plugin, list_plugins

# API endpoint stubs

def post_ai_layout_generate(request_data):
    return generate_layout(request_data)

def get_simulation_energy(project_id):
    # Placeholder: load project data
    project_data = {"project_id": project_id, "area": 100}
    return simulate_energy_load(project_data)

def get_simulation_daylight(project_id):
    project_data = {"project_id": project_id, "area": 100}
    return {"daylight_factor": compute_daylight_factor(project_data)}

def post_mep_pipe_create(pipe_data):
    return create_pipe(pipe_data)

def post_plugins_register(plugin_data):
    return register_plugin(plugin_data)

def get_plugins_list():
    return list_plugins()
