from apps.ai.project_generator import generate_project
from apps.ai.layout_optimizer import optimize_floorplan
from apps.urban.city_model import generate_city_block
from apps.urban.urban_metrics import compute_density, compute_solar_access, compute_walkability
from apps.plugins.marketplace_core import publish_plugin, search_plugins, install_plugin

# API endpoint stubs

def post_ai_project_generate(request_data):
    return generate_project(request_data)

def post_ai_layout_optimize(layout_data):
    return optimize_floorplan(layout_data)

def post_urban_block_generate(block_data):
    return generate_city_block(block_data)

def get_urban_metrics(block):
    return {
        "density": compute_density(block),
        "solar_access": compute_solar_access(block),
        "walkability": compute_walkability(block)
    }

def post_plugins_publish(plugin_data):
    return publish_plugin(plugin_data)

def get_plugins_search(query):
    return search_plugins(query)

def post_plugins_install(name):
    return install_plugin(name)
