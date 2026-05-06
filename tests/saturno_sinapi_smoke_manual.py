#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Smoke Test: Saturno + SINAPI Integration

This script performs an end-to-end test without external dependencies:
1. Creates a temporary SINAPI database
2. Tests SinapiDB operations
3. Tests PricingResolver
4. Tests budget calculation

Run: python tests/test_saturno_sinapi_smoke_local.py
"""

import os
import sys
import tempfile
import sqlite3
from pathlib import Path

# Add apps to path
sys.path.insert(0, str(Path(__file__).parent.parent / "apps" / "saturno"))

from sinapi_db import SinapiDB
from pricing import PricingResolver


def create_test_db(db_path: str) -> None:
    """Create temporary test database with sample data."""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Schema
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
    
    # Test data (4 basic SINAPI items)
    test_data = [
        ("2026-01", "SP", "SINAPI_001", "Parede alvenaria com reboco", "m2", 150.0, "test.xlsx", "2026-01-01"),
        ("2026-01", "SP", "SINAPI_002", "Laje concreto armado", "m2", 200.0, "test.xlsx", "2026-01-01"),
        ("2026-01", "SP", "SINAPI_003", "Porta madeira com fechadura", "un", 500.0, "test.xlsx", "2026-01-01"),
        ("2026-01", "SP", "SINAPI_004", "Janela aluminio com vidro", "un", 300.0, "test.xlsx", "2026-01-01"),
    ]
    
    for row in test_data:
        cursor.execute("""
            INSERT INTO sinapi_prices
            (month, uf, code, description, unit, value, source_file, inserted_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, row)
    
    conn.commit()
    conn.close()


def test_sinapi_db(db_path: str) -> bool:
    """Test SinapiDB operations."""
    print("\n" + "="*60)
    print("TEST 1: SinapiDB Operations")
    print("="*60)
    
    try:
        db = SinapiDB(db_path)
        db.connect()
        
        # Test 1.1: Get price
        print("\n[1.1] Testing get_price()...")
        result = db.get_price(month="2026-01", uf="SP", code="SINAPI_001")
        assert result is not None, "Price not found"
        assert result["code"] == "SINAPI_001", f"Wrong code: {result['code']}"
        assert result["value"] == 150.0, f"Wrong value: {result['value']}"
        print(f"✓ Found: {result['code']} = R${result['value']:.2f}/{result['unit']}")
        
        # Test 1.2: Search
        print("\n[1.2] Testing search()...")
        results = db.search(term="parede", month="2026-01", uf="SP")
        assert len(results) > 0, "Search returned no results"
        print(f"✓ Found {len(results)} items matching 'parede'")
        for item in results:
            print(f"  - {item['code']}: R${item['value']:.2f}/{item['unit']}")
        
        # Test 1.3: Not found
        print("\n[1.3] Testing get_price() for non-existent code...")
        result = db.get_price(month="2026-01", uf="SP", code="SINAPI_999")
        assert result is None, "Should return None for missing code"
        print("✓ Correctly returned None for missing code")
        
        # Test 1.4: Cache
        print("\n[1.4] Testing cache...")
        cache_key = ("2026-01", "SP", "SINAPI_001")
        assert cache_key in db._cache_get_price, "Cache not populated"
        print("✓ Cache working correctly")
        
        db.disconnect()
        return True
    
    except Exception as e:
        print(f"✗ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_pricing_resolver(db_path: str) -> bool:
    """Test PricingResolver with fallback logic."""
    print("\n" + "="*60)
    print("TEST 2: PricingResolver Fallback Logic")
    print("="*60)
    
    try:
        db = SinapiDB(db_path)
        db.connect()
        resolver = PricingResolver(sinapi_db=db, default_uf="SP")
        
        # Test 2.1: SINAPI lookup
        print("\n[2.1] Testing SINAPI lookup...")
        result = resolver.get_effective_price(
            item={"code": "W1", "sinapi_code": "SINAPI_001"},
            month="2026-01",
            uf="SP"
        )
        assert result["found"] is True, "Should find SINAPI price"
        assert result["price"] == 150.0, f"Wrong price: {result['price']}"
        assert result["source"] == "sinapi", f"Wrong source: {result['source']}"
        print(f"✓ SINAPI: R${result['price']:.2f} ({result['source']})")
        
        # Test 2.2: Custom fallback
        print("\n[2.2] Testing custom price fallback...")
        result = resolver.get_effective_price(
            item={"code": "W2", "custom_price": 175.0},
            month="2026-01",
            uf="SP"
        )
        assert result["found"] is True, "Should find custom price"
        assert result["price"] == 175.0, f"Wrong price: {result['price']}"
        assert result["source"] == "custom", f"Wrong source: {result['source']}"
        print(f"✓ Custom: R${result['price']:.2f} ({result['source']})")
        
        # Test 2.3: Missing price
        print("\n[2.3] Testing missing price handling...")
        result = resolver.get_effective_price(
            item={"code": "W3", "sinapi_code": "SINAPI_999"},
            month="2026-01",
            uf="SP"
        )
        assert result["found"] is False, "Should return missing"
        assert result["price"] is None, "Price should be None"
        assert result["source"] == "missing", f"Wrong source: {result['source']}"
        print(f"✓ Missing: {result['reason']}")
        
        # Test 2.4: Bulk operation
        print("\n[2.4] Testing bulk price resolution...")
        items = [
            {"code": "W1", "sinapi_code": "SINAPI_001"},
            {"code": "W2", "sinapi_code": "SINAPI_002"},
            {"code": "W3", "sinapi_code": "SINAPI_999"},
        ]
        results = resolver.get_prices_bulk(items, month="2026-01", uf="SP")
        assert len(results) == 3, f"Wrong number of results: {len(results)}"
        assert results[0]["found"] is True, "Item 0 should be found"
        assert results[1]["found"] is True, "Item 1 should be found"
        assert results[2]["found"] is False, "Item 2 should not be found"
        print(f"✓ Bulk: {len(results)} items processed, 2 found, 1 missing")
        
        db.disconnect()
        return True
    
    except Exception as e:
        print(f"✗ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_budget_calculation(db_path: str) -> bool:
    """Test budget calculation from items."""
    print("\n" + "="*60)
    print("TEST 3: Budget Calculation from Items")
    print("="*60)
    
    try:
        db = SinapiDB(db_path)
        db.connect()
        resolver = PricingResolver(sinapi_db=db, default_uf="SP")
        
        # Simulate scene quantities mapped to budget items
        items = [
            {
                "id": "budget_walls",
                "name": "Walls",
                "qty": 30.0,
                "unit": "m2",
                "sinapi_code": "SINAPI_001"
            },
            {
                "id": "budget_slabs",
                "name": "Slabs",
                "qty": 80.0,
                "unit": "m2",
                "sinapi_code": "SINAPI_002"
            },
            {
                "id": "budget_doors",
                "name": "Doors",
                "qty": 1.0,
                "unit": "un",
                "sinapi_code": "SINAPI_003"
            },
            {
                "id": "budget_windows",
                "name": "Windows",
                "qty": 1.0,
                "unit": "un",
                "sinapi_code": "SINAPI_004"
            },
        ]
        
        print(f"\n[3.1] Resolving prices for {len(items)} items...")
        
        # Build budget
        budget_items = []
        total_cost = 0.0
        missing_count = 0
        
        for item in items:
            price_info = resolver.get_effective_price(
                item=item,
                month="2026-01",
                uf="SP"
            )
            
            qty = item["qty"]
            unit = item["unit"]
            price = price_info.get("price")
            
            if price is not None:
                item_cost = qty * price
                total_cost += item_cost
                budget_items.append({
                    "id": item["id"],
                    "name": item["name"],
                    "qty": qty,
                    "unit": unit,
                    "price": price,
                    "total": item_cost,
                    "source": price_info["source"]
                })
                print(f"✓ {item['name']:12} {qty:8.1f} {unit:4} @ R${price:8.2f} = R${item_cost:10.2f}")
            else:
                missing_count += 1
                print(f"✗ {item['name']:12} - MISSING PRICE")
        
        print(f"\n[3.2] Budget Summary:")
        print(f"  Items processed: {len(items)}")
        print(f"  Items with prices: {len(budget_items)}")
        print(f"  Items missing prices: {missing_count}")
        print(f"  Total cost: R$ {total_cost:,.2f}")
        
        # Verify calculation
        expected_total = (30.0 * 150.0) + (80.0 * 200.0) + (1.0 * 500.0) + (1.0 * 300.0)
        assert abs(total_cost - expected_total) < 0.01, f"Wrong total: {total_cost} vs {expected_total}"
        assert missing_count == 0, f"Should have no missing prices, got {missing_count}"
        
        print(f"\n✓ Budget calculation correct!")
        
        db.disconnect()
        return True
    
    except Exception as e:
        print(f"✗ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all tests."""
    print("\n" + "="*60)
    print("SATURNO + SINAPI INTEGRATION SMOKE TEST")
    print("="*60)
    
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = str(Path(tmpdir) / "test_sinapi.sqlite")
        
        print(f"\nCreating temporary test database: {db_path}")
        create_test_db(db_path)
        
        # Run tests
        results = []
        results.append(("SinapiDB Operations", test_sinapi_db(db_path)))
        results.append(("PricingResolver Fallback", test_pricing_resolver(db_path)))
        results.append(("Budget Calculation", test_budget_calculation(db_path)))
        
        # Summary
        print("\n" + "="*60)
        print("TEST SUMMARY")
        print("="*60)
        
        passed = sum(1 for _, success in results if success)
        total = len(results)
        
        for name, success in results:
            status = "✓ PASS" if success else "✗ FAIL"
            print(f"{status}: {name}")
        
        print(f"\nTotal: {passed}/{total} tests passed")
        
        if passed == total:
            print("\n🎉 ALL TESTS PASSED!")
            return 0
        else:
            print("\n❌ SOME TESTS FAILED")
            return 1


if __name__ == "__main__":
    sys.exit(main())
