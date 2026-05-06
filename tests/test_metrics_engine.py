from apps.analytics.metrics_engine import compute_project_metrics, compute_revision_metrics

def test_compute_area_volume():
    elements = [
        {"type": "wall", "area": 10, "volume": 20},
        {"type": "door", "area": 2, "volume": 1}
    ]
    metrics = compute_revision_metrics(elements)
    assert metrics["area_total"] == 12
    assert metrics["volume_total"] == 21

def test_project_metrics():
    elements = [
        {"type": "wall", "area": 10, "volume": 20},
        {"type": "door", "area": 2, "volume": 1}
    ]
    clashes = [{}, {}]
    metrics = compute_project_metrics(elements, clashes)
    assert metrics["clash_count"] == 2
