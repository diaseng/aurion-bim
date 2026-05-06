from apps.simulation.daylight import compute_daylight_factor, compute_solar_exposure

def test_compute_daylight_factor():
    project = {"area": 100}
    factor = compute_daylight_factor(project)
    assert factor == 1.0

def test_compute_solar_exposure():
    project = {"orientation": 90}
    exposure = compute_solar_exposure(project)
    assert exposure == 9.0
