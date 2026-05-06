from __future__ import annotations

from pathlib import Path

from apps.topos import osm_provider, terrain_provider, tile_provider


def test_osm_provider_returns_standard_fallback_shape(monkeypatch):
    def _fail_post(*args, **kwargs):
        raise RuntimeError("overpass unavailable")

    monkeypatch.setattr(osm_provider.requests, "post", _fail_post)
    payload = osm_provider.query_osm_context(-23.55, -46.63, 450, force_refresh=True)

    assert payload["status"] == "fallback"
    assert "reason" in payload
    assert payload["data"] == []
    assert payload["layers"]["roads_layer"] == []
    assert payload["layers"]["vegetation_layer"] == []


def test_tile_provider_returns_placeholder_instead_of_throwing(monkeypatch):
    def _fail_get(*args, **kwargs):
        raise RuntimeError("tile blocked")

    monkeypatch.setattr(tile_provider.requests, "get", _fail_get)
    content, content_type, meta = tile_provider.fetch_tile("google", 18, 1, 2)

    assert content
    assert content_type == "image/png"
    assert meta["status"] == "fallback"
    assert "reason" in meta


def test_terrain_provider_marks_stub_as_fallback(monkeypatch, tmp_path):
    monkeypatch.setattr(terrain_provider, "_SRTM_CACHE_DIR", Path(tmp_path))
    monkeypatch.setattr(terrain_provider, "_download_srtm_tile", lambda tile_name: None)

    payload = terrain_provider.generate_terrain_mesh(0.12345, 0.54321)

    assert payload["status"] == "fallback"
    assert payload["data"] == []
    assert payload["terrain_mesh"]["triangles"]
    assert payload["source_metadata"]["source"] == "stub"
