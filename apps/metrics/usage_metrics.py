from typing import Dict, Any

_metrics: Dict[str, Dict[str, int]] = {}

METRIC_KEYS = ["projects_created", "elements_created", "simulations_run", "plugins_installed"]

def record_metric(org_id: str, metric: str, value: int = 1):
    if org_id not in _metrics:
        _metrics[org_id] = {k: 0 for k in METRIC_KEYS}
    if metric in METRIC_KEYS:
        _metrics[org_id][metric] += value

def get_metrics(org_id: str) -> Dict[str, int]:
    return _metrics.get(org_id, {k: 0 for k in METRIC_KEYS})
