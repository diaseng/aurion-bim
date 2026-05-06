from apps.analytics.dashboard_data import generate_dashboard

def test_generate_dashboard():
    metrics = {"area_total": 100, "volume_total": 200}
    cost = {"cost_total": 5000}
    dashboard = generate_dashboard(metrics, cost, 3)
    assert dashboard["area_total"] == 100
    assert dashboard["cost_total"] == 5000
    assert dashboard["clashes"] == 3
