import sys
import os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from apps.metrics.usage_metrics import record_metric, get_metrics

def test_record_metric():
    record_metric("ORG01", "projects_created", 1)
    metrics = get_metrics("ORG01")
    assert metrics["projects_created"] == 1

def test_get_metrics():
    record_metric("ORG01", "elements_created", 2)
    metrics = get_metrics("ORG01")
    assert metrics["elements_created"] == 2
