from apps.editor.performance_cache import cache_geometry, invalidate_cache

def test_cache_creation_and_invalidation():
    cache_geometry("W1", {"mesh": [1,2,3]})
    from apps.editor.performance_cache import _geometry_cache
    assert "W1" in _geometry_cache
    invalidate_cache("W1")
    assert "W1" not in _geometry_cache
