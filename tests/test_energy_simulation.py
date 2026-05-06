from apps.simulation.energy_simulation import simulate_energy_load, estimate_energy_consumption

def test_simulate_energy_load():
    project = {"area": 100}
    result = simulate_energy_load(project)
    assert "cooling_load" in result
    assert "heating_load" in result

def test_estimate_energy_consumption():
    project = {"area": 100}
    consumption = estimate_energy_consumption(project)
    assert consumption == 1000
