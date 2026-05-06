import pytest
import time
from apps.collaboration.change_stream import record_change, get_changes_since

def test_record_and_retrieve_change():
    t0 = time.time()
    record_change("element_update", "W1", "u1", {"height": 4.0})
    changes = get_changes_since(t0)
    assert any(c["element_id"] == "W1" for c in changes)
