import pytest
from apps.collaboration.locks import lock_element, unlock_element, check_lock

def test_lock_element():
    assert lock_element("E1", "u1")
    assert check_lock("E1") == "u1"

def test_deny_second_lock():
    lock_element("E2", "u1")
    assert not lock_element("E2", "u2")
    assert check_lock("E2") == "u1"

def test_unlock_element():
    lock_element("E3", "u1")
    assert unlock_element("E3")
    assert check_lock("E3") is None
