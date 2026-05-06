from typing import Dict, Any

def estimate_project_cost(elements: list, unit_costs: Dict[str, float]) -> Dict[str, Any]:
    total = 0
    for e in elements:
        t = e.get("type")
        qty = e.get("quantity", 1)
        total += unit_costs.get(t, 0) * qty
    return {"cost_total": total}

def compare_budget_revisions(cost_a: float, cost_b: float) -> Dict[str, Any]:
    return {
        "cost_total": cost_b,
        "cost_delta": cost_b - cost_a
    }
