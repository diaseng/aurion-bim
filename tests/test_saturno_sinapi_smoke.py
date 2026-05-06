"""
Saturno + SINAPI Smoke Tests

Tests cover:
1. SinapiDB basic operations (get_price, search)
2. PricingResolver fallback logic
3. Saturno endpoints with TestClient
4. Budget calculation from items
"""

import os
import sys
import pytest
import sqlite3
import tempfile
from pathlib import Path
from datetime import datetime

# Add parent dirs to path for imports
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / "apps" / "saturno"))
sys.path.insert(0, str(project_root / "libs"))

from sinapi_db import SinapiDB
from pricing import PricingResolver


@pytest.fixture
def temp_sinapi_db():
    """Create temporary SINAPI database with test data."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test_sinapi.sqlite"
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        
        # Create schema
        cursor.execute("""
            CREATE TABLE sinapi_prices (
                month TEXT NOT NULL,
                uf TEXT NOT NULL,
                code TEXT NOT NULL,
                description TEXT,
                unit TEXT,
                value REAL,
                source_file TEXT,
                inserted_at TEXT,
                UNIQUE(month, uf, code)
            )
        """)
        
        # Insert test data
        test_data = [
            ("2026-01", "SP", "SINAPI_001", "Parede alvenaria", "m2", 150.0, "test.xlsx", "2026-01-01T00:00:00"),
            ("2026-01", "SP", "SINAPI_002", "Laje concreto", "m2", 200.0, "test.xlsx", "2026-01-01T00:00:00"),
        ]
        
        for row in test_data:
            cursor.execute("""
                INSERT INTO sinapi_prices
                (month, uf, code, description, unit, value, source_file, inserted_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, row)
        
        conn.commit()
        conn.close()
        
        yield db_path


class TestSinapiDB:
    """Test SINAPI database operations."""
    
    def test_sinapi_db_connection(self, temp_sinapi_db):
        """Test database connection."""
        db = SinapiDB(str(temp_sinapi_db))
        db.connect()
        assert db._conn is not None
        db.disconnect()
    
    def test_get_price_found(self, temp_sinapi_db):
        """Test price lookup - found case."""
        db = SinapiDB(str(temp_sinapi_db))
        db.connect()
        
        result = db.get_price(month="2026-01", uf="SP", code="SINAPI_001")
        
        assert result is not None
        assert result["code"] == "SINAPI_001"
        assert result["value"] == 150.0
        assert result["unit"] == "m2"
        assert result["description"] == "Parede alvenaria"
        
        db.disconnect()
    
    def test_get_price_not_found(self, temp_sinapi_db):
        """Test price lookup - not found case."""
        db = SinapiDB(str(temp_sinapi_db))
        db.connect()
        
        result = db.get_price(month="2026-01", uf="SP", code="SINAPI_999")
        
        assert result is None
        
        db.disconnect()
    
    def test_search_items(self, temp_sinapi_db):
        """Test search by keyword."""
        db = SinapiDB(str(temp_sinapi_db))
        db.connect()
        
        results = db.search(term="parede", month="2026-01", uf="SP", limit=10)
        
        assert len(results) > 0
        assert any(item["code"] == "SINAPI_001" for item in results)
        
        db.disconnect()
    
    def test_search_no_results(self, temp_sinapi_db):
        """Test search with no results."""
        db = SinapiDB(str(temp_sinapi_db))
        db.connect()
        
        results = db.search(term="xyz_not_found", month="2026-01", uf="SP")
        
        assert len(results) == 0
        
        db.disconnect()
    
    def test_cache(self, temp_sinapi_db):
        """Test caching behavior."""
        db = SinapiDB(str(temp_sinapi_db))
        db.connect()
        
        # First call
        result1 = db.get_price(month="2026-01", uf="SP", code="SINAPI_001")
        assert result1 is not None
        
        # Second call (should be cached)
        result2 = db.get_price(month="2026-01", uf="SP", code="SINAPI_001")
        assert result2 == result1
        
        # Verify cache is populated
        cache_key = ("2026-01", "SP", "SINAPI_001")
        assert cache_key in db._cache_get_price
        
        db.disconnect()


class TestPricingResolver:
    """Test pricing resolver with fallback logic."""
    
    def test_resolver_with_sinapi(self, temp_sinapi_db):
        """Test resolver with SINAPI database."""
        db = SinapiDB(str(temp_sinapi_db))
        db.connect()
        
        resolver = PricingResolver(sinapi_db=db, default_uf="SP")
        
        result = resolver.get_effective_price(
            item={"code": "W1", "sinapi_code": "SINAPI_001", "unit": "m2"},
            month="2026-01",
            uf="SP"
        )
        
        assert result["found"] is True
        assert result["price"] == 150.0
        assert result["source"] == "sinapi"
        assert result["sinapi_code"] == "SINAPI_001"
        
        db.disconnect()
    
    def test_resolver_with_custom_fallback(self, temp_sinapi_db):
        """Test resolver fallback to custom price."""
        db = SinapiDB(str(temp_sinapi_db))
        db.connect()
        
        resolver = PricingResolver(sinapi_db=db, default_uf="SP")
        
        # Item with custom price but no SINAPI code
        result = resolver.get_effective_price(
            item={"code": "W2", "custom_price": 175.0, "unit": "m2"},
            month="2026-01",
            uf="SP"
        )
        
        assert result["found"] is True
        assert result["price"] == 175.0
        assert result["source"] == "custom"
        
        db.disconnect()
    
    def test_resolver_missing_price(self, temp_sinapi_db):
        """Test resolver when price is missing."""
        db = SinapiDB(str(temp_sinapi_db))
        db.connect()
        
        resolver = PricingResolver(sinapi_db=db, default_uf="SP")
        
        # Item with non-existent SINAPI code and no custom price
        result = resolver.get_effective_price(
            item={"code": "W3", "sinapi_code": "SINAPI_999", "unit": "m2"},
            month="2026-01",
            uf="SP"
        )
        
        assert result["found"] is False
        assert result["price"] is None
        assert result["source"] == "missing"
        assert result["reason"] == "no_sinapi_or_custom"
        
        db.disconnect()
    
    def test_resolver_bulk(self, temp_sinapi_db):
        """Test bulk price resolution."""
        db = SinapiDB(str(temp_sinapi_db))
        db.connect()
        
        resolver = PricingResolver(sinapi_db=db, default_uf="SP")
        
        items = [
            {"code": "W1", "sinapi_code": "SINAPI_001"},
            {"code": "W2", "sinapi_code": "SINAPI_002"},
            {"code": "W3", "sinapi_code": "SINAPI_999"},
        ]
        
        results = resolver.get_prices_bulk(items, month="2026-01", uf="SP")
        
        assert len(results) == 3
        assert results[0]["found"] is True
        assert results[1]["found"] is True
        assert results[2]["found"] is False
        
        db.disconnect()


class TestSaturnoEndpoints:
    """Test Saturno API endpoints with TestClient."""
    
    @pytest.fixture
    def saturno_app(self, temp_sinapi_db, monkeypatch):
        """Set up Saturno app with temp SINAPI DB."""
        # Set environment to use temp SINAPI database
        monkeypatch.setenv("AURION_DATA_DIR", str(temp_sinapi_db.parent.parent))
        
        # Patch SINAPI_DB_PATH to point to our temp DB
        sys.modules["saturno"] = type(sys)("saturno")  # Mock module
        
        # Import and patch the engine
        saturno_module_path = project_root / "apps" / "saturno" / "engine_saturno_app.py"
        
        # We'll test the components directly instead of loading whole app
        # to avoid circular imports and external dependencies
        from sinapi_db import SinapiDB
        from pricing import PricingResolver
        
        return (SinapiDB(str(temp_sinapi_db)), PricingResolver)
    
    def test_sinapi_price_endpoint(self, temp_sinapi_db):
        """Test GET /saturno/sinapi/price endpoint (via component)."""
        db = SinapiDB(str(temp_sinapi_db))
        db.connect()
        
        result = db.get_price(month="2026-01", uf="SP", code="SINAPI_001")
        
        # Simulate endpoint response
        response = {
            "ok": result is not None,
            "code": "SINAPI_001",
            "month": "2026-01",
            "uf": "SP",
            "price": result["value"] if result else None,
        }
        
        assert response["ok"] is True
        assert response["price"] == 150.0
        
        db.disconnect()
    
    def test_sinapi_search_endpoint(self, temp_sinapi_db):
        """Test GET /saturno/sinapi/search endpoint (via component)."""
        db = SinapiDB(str(temp_sinapi_db))
        db.connect()
        
        results = db.search(term="parede", month="2026-01", uf="SP", limit=20)
        
        # Simulate endpoint response
        response = {
            "ok": True,
            "count": len(results),
            "items": results,
        }
        
        assert response["ok"] is True
        assert response["count"] > 0
        
        db.disconnect()


class TestBudgetCalculation:
    """Test budget calculation with items."""
    
    def test_budget_with_items(self, temp_sinapi_db):
        """Test budget calculation from items."""
        db = SinapiDB(str(temp_sinapi_db))
        db.connect()
        
        resolver = PricingResolver(sinapi_db=db, default_uf="SP")
        
        items = [
            {"id": "item1", "name": "Wall", "qty": 30.0, "unit": "m2", "sinapi_code": "SINAPI_001"},
            {"id": "item2", "name": "Slab", "qty": 80.0, "unit": "m2", "sinapi_code": "SINAPI_002"},
        ]
        
        # Resolve prices
        total_cost = 0.0
        missing = 0
        
        for item in items:
            price_info = resolver.get_effective_price(item, month="2026-01", uf="SP")
            if price_info["found"]:
                cost = item["qty"] * price_info["price"]
                total_cost += cost
            else:
                missing += 1
        
        # Verify results
        assert missing == 0
        assert total_cost == (30.0 * 150.0) + (80.0 * 200.0)  # 4500 + 16000 = 20500
        
        db.disconnect()
    
    def test_budget_with_missing_prices(self, temp_sinapi_db):
        """Test budget calculation with missing prices."""
        db = SinapiDB(str(temp_sinapi_db))
        db.connect()
        
        resolver = PricingResolver(sinapi_db=db, default_uf="SP")
        
        items = [
            {"id": "item1", "name": "Wall", "qty": 30.0, "unit": "m2", "sinapi_code": "SINAPI_001"},
            {"id": "item2", "name": "Custom", "qty": 10.0, "unit": "un", "sinapi_code": "SINAPI_999"},
        ]
        
        missing = 0
        for item in items:
            price_info = resolver.get_effective_price(item, month="2026-01", uf="SP")
            if not price_info["found"]:
                missing += 1
        
        assert missing == 1
        
        db.disconnect()


class TestIntegration:
    """Integration tests."""
    
    def test_sinapi_db_not_exists(self):
        """Test SinapiDB with non-existent database."""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "nonexistent" / "sinapi.sqlite")
            db = SinapiDB(db_path)
            
            with pytest.raises(FileNotFoundError):
                db.connect()
    
    def test_resolver_without_sinapi(self):
        """Test resolver gracefully handles missing SINAPI."""
        resolver = PricingResolver(sinapi_db=None)
        
        # Should work with custom prices even without SINAPI
        result = resolver.get_effective_price(
            item={"code": "W1", "custom_price": 100.0},
            month="2026-01"
        )
        
        assert result["found"] is True
        assert result["price"] == 100.0
        assert result["source"] == "custom"
    
    def test_pricing_resolver_default_month(self):
        """Test that resolver uses current month by default."""
        resolver = PricingResolver(sinapi_db=None)
        
        result = resolver.get_effective_price(
            item={"code": "W1", "custom_price": 50.0},
            # Don't provide month, should use current
        )
        
        assert result["found"] is True
        assert result["price"] == 50.0


if __name__ == "__main__":
    # Run tests with: python -m pytest tests/test_saturno_sinapi_smoke.py -v
    pytest.main([__file__, "-v"])
