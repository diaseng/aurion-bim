from apps.urban.city_model import generate_city_block
from apps.urban.urban_metrics import compute_density, compute_solar_access

def test_generate_city_block():
    block = generate_city_block({"plots": [1,2,3], "buildings": ["A","B"]})
    assert hasattr(block, "plots")
    assert hasattr(block, "buildings")

def test_compute_density():
    block = {"plots": [1,2,3], "buildings": ["A","B"]}
    density = compute_density(block)
    assert density == 2/3

def test_compute_solar_access():
    block = {"plots": [1,2,3], "buildings": ["A","B"]}
    solar = compute_solar_access(block)
    assert solar == 0.8
