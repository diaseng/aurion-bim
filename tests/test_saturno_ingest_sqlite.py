"""
Test SINAPI SQLite ingestion for Saturno.
"""
import tempfile
import json
import sys
from pathlib import Path

import pytest

# Test with the sinapi_store module
sys.path.insert(0, str(Path(__file__).parent.parent / "apps" / "saturno"))
from sinapi_store import SinapiStore


def test_sinapi_store_init():
    """Test that SinapiStore initializes correctly."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        store = SinapiStore(str(db_path))
        assert db_path.exists()
        assert store.list_months() == []


def test_sinapi_store_upsert_search():
    """Test upsert and search operations."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        store = SinapiStore(str(db_path))

        # Insert sample data
        assert store.upsert_price(
            month="2026-01",
            uf="SP",
            item_code="SINAPI_001",
            item_type="servico",
            description="Alvenaria estrutural",
            unit="m2",
            price=150.50,
            source_file="sheet1.xlsx",
        )

        # Verify it's there
        months = store.list_months()
        assert "2026-01" in months

        ufs = store.list_ufs("2026-01")
        assert "SP" in ufs

        # Search
        results = store.search("alvenaria", "2026-01", "SP", limit=10)
        assert len(results) == 1
        assert results[0]["code"] == "SINAPI_001"
        assert results[0]["price"] == 150.50


def test_sinapi_store_get_item():
    """Test get_item by code."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        store = SinapiStore(str(db_path))

        store.upsert_price(
            month="2026-01",
            uf="SP",
            item_code="TEST_123",
            item_type="insumo",
            description="Cimento CPV 32",
            unit="kg",
            price=0.45,
            source_file="sheet2.xlsx",
        )

        item = store.get_item("TEST_123", "2026-01", "SP")
        assert item is not None
        assert item["code"] == "TEST_123"
        assert item["unit"] == "kg"
        assert item["price"] == 0.45


def test_sinapi_store_metadata():
    """Test ingestion metadata storage."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        store = SinapiStore(str(db_path))

        store.set_ingest_meta(
            month="2026-01",
            uf="SP",
            files_count=2,
            rows_total=100,
            rows_ok=95,
            rows_skipped=5,
            notes="Test ingestion",
        )

        meta = store.get_ingest_meta("2026-01", "SP")
        assert meta is not None
        assert meta["files_count"] == 2
        assert meta["rows_ok"] == 95
        assert meta["rows_skipped"] == 5


def test_sinapi_store_count():
    """Test count_items."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        store = SinapiStore(str(db_path))

        # Insert 3 items
        for i in range(3):
            store.upsert_price(
                month="2026-01",
                uf="RJ",
                item_code=f"ITEM_{i}",
                item_type="servico",
                description=f"Item {i}",
                unit="un",
                price=100.0 + i,
                source_file="test.xlsx",
            )

        count = store.count_items("2026-01", "RJ")
        assert count == 3

        count_empty = store.count_items("2026-02", "SP")
        assert count_empty == 0
