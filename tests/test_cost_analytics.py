from apps.analytics.cost_analytics import estimate_project_cost, compare_budget_revisions

def test_estimate_project_cost():
    elements = [
        {"type": "wall", "quantity": 10},
        {"type": "door", "quantity": 2}
    ]
    unit_costs = {"wall": 100, "door": 50}
    cost = estimate_project_cost(elements, unit_costs)
    assert cost["cost_total"] == 1100

def test_compare_budget_revisions():
    result = compare_budget_revisions(1000, 1200)
    assert result["cost_total"] == 1200
    assert result["cost_delta"] == 200
