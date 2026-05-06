#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Example: How Saturno Consumes SINAPI Data

This file demonstrates how the Saturno cost estimation engine
can query and use SINAPI pricing data from the ingestion pipeline.

See:
- tools/sinapi_ingest.py (ingestion script)
- apps/saturno/engine_saturno_app.py (current cost estimation engine)
- SINAPI_QUICKSTART.md (full guide)
"""

import sqlite3
from datetime import datetime
from pathlib import Path


class SinapiPriceLookup:
    """Helper class for Saturno to query SINAPI prices."""
    
    def __init__(self, sinapi_db_path: Path):
        """Initialize SINAPI database connection."""
        self.db_path = sinapi_db_path
        self.conn = None
    
    def connect(self) -> None:
        """Connect to SINAPI database."""
        self.conn = sqlite3.connect(str(self.db_path))
    
    def disconnect(self) -> None:
        """Close database connection."""
        if self.conn:
            self.conn.close()
    
    def get_price(self, code: str, uf: str = "SP", month: str = None) -> dict:
        """
        Get SINAPI price by code and UF.
        
        Args:
            code: SINAPI code (e.g., "SINAPI_001A")
            uf: Brazilian state (e.g., "SP", "RJ")
            month: YYYY-MM format (defaults to current month)
        
        Returns:
            {code, description, unit, value, month, source_file}
            or None if not found
        """
        if not self.conn:
            self.connect()
        
        if month is None:
            month = datetime.now().strftime("%Y-%m")
        
        # Query database
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT code, description, unit, value, month, source_file
            FROM sinapi_prices
            WHERE code = ? AND uf = ? AND month = ?
        """, (code, uf, month))
        
        row = cursor.fetchone()
        if row:
            return {
                "code": row[0],
                "description": row[1],
                "unit": row[2],
                "value": row[3],
                "month": row[4],
                "source_file": row[5],
                "found": True,
            }
        
        return {"code": code, "found": False, "error": "Not found in SINAPI"}
    
    def search_by_keyword(self, keyword: str, uf: str = "SP", month: str = None) -> list:
        """
        Search SINAPI items by keyword.
        
        Args:
            keyword: Search term (e.g., "parede", "concreto")
            uf: Brazilian state
            month: YYYY-MM format
        
        Returns:
            List of matching items
        """
        if not self.conn:
            self.connect()
        
        if month is None:
            month = datetime.now().strftime("%Y-%m")
        
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT code, description, unit, value
            FROM sinapi_prices
            WHERE month = ? AND uf = ?
              AND description LIKE ?
            LIMIT 10
        """, (month, uf, f"%{keyword}%"))
        
        results = []
        for row in cursor.fetchall():
            results.append({
                "code": row[0],
                "description": row[1],
                "unit": row[2],
                "value": row[3],
            })
        
        return results
    
    def get_top_items(self, uf: str = "SP", month: str = None, limit: int = 20) -> list:
        """Get top N most expensive items."""
        if not self.conn:
            self.connect()
        
        if month is None:
            month = datetime.now().strftime("%Y-%m")
        
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT code, description, unit, value
            FROM sinapi_prices
            WHERE month = ? AND uf = ? AND value IS NOT NULL
            ORDER BY value DESC
            LIMIT ?
        """, (month, uf, limit))
        
        results = []
        for row in cursor.fetchall():
            results.append({
                "code": row[0],
                "description": row[1],
                "unit": row[2],
                "value": row[3],
            })
        
        return results


# ===== INTEGRATION WITH SATURNO =====

def example_saturno_estimate_with_sinapi():
    """
    Example: How Saturno estimate endpoint uses SINAPI.
    
    When POST /saturno/estimate/from_scene_spec is called:
    1. Parse scene_spec (walls, slabs, doors, windows, etc.)
    2. For each element type:
       - Compute quantity (area, count, etc.)
       - Query SINAPI for matching code + UF + month
       - If found: use SINAPI price
       - If not found: use CUSTOM_ code or fallback estimate
    3. Accumulate costs and return estimate
    
    See: apps/saturno/engine_saturno_app.py for full implementation
    """
    
    # Simulated Saturno code
    aurion_data_dir = Path("/path/to/aurion_data")
    sinapi_db = aurion_data_dir / "sinapi" / "db" / "sinapi.sqlite"
    
    # Initialize price lookup
    sinapi = SinapiPriceLookup(sinapi_db)
    
    # Example scene_spec
    scene_spec = {
        "walls": [
            {"id": "W1", "x1": 0, "y1": 0, "x2": 10, "y2": 0, "height_m": 3.0}
        ],
        "slabs": [
            {"id": "S1", "polygon": [[0, 0], [10, 0], [10, 8], [0, 8]]}
        ],
        "doors": [{"id": "D1"}],
        "windows": [{"id": "WIN1"}],
    }
    
    # Saturno state/config
    uf = "SP"
    month = "2026-01"
    
    # Estimate cost breakdown
    estimate = {
        "items": [],
        "total_cost": 0.0,
        "warnings": [],
    }
    
    # 1. Walls
    wall_area = 10 * 3  # 30 m2
    wall_price = sinapi.get_price("SINAPI_001A", uf, month)
    if wall_price["found"]:
        wall_cost = wall_area * wall_price["value"]
        estimate["items"].append({
            "code": "SINAPI_001A",
            "description": wall_price["description"],
            "unit": "m2",
            "qty": wall_area,
            "unit_cost": wall_price["value"],
            "cost": wall_cost,
        })
        estimate["total_cost"] += wall_cost
    else:
        # Fallback: use CUSTOM code
        estimate["items"].append({
            "code": "CUSTOM_WALL",
            "description": "Wall (approx)",
            "unit": "m2",
            "qty": wall_area,
            "unit_cost": 150.0,  # default estimate
            "cost": wall_area * 150.0,
        })
        estimate["total_cost"] += wall_area * 150.0
        estimate["warnings"].append("SINAPI_001A not found, using fallback")
    
    # 2. Slabs (80 m2)
    slab_area = 80
    slab_price = sinapi.get_price("SINAPI_002A", uf, month)
    if slab_price["found"]:
        slab_cost = slab_area * slab_price["value"]
        estimate["items"].append({
            "code": "SINAPI_002A",
            "description": slab_price["description"],
            "unit": "m2",
            "qty": slab_area,
            "unit_cost": slab_price["value"],
            "cost": slab_cost,
        })
        estimate["total_cost"] += slab_cost
    else:
        estimate["items"].append({
            "code": "CUSTOM_SLAB",
            "description": "Slab (approx)",
            "unit": "m2",
            "qty": slab_area,
            "unit_cost": 200.0,
            "cost": slab_area * 200.0,
        })
        estimate["total_cost"] += slab_area * 200.0
        estimate["warnings"].append("SINAPI_002A not found, using fallback")
    
    # 3. Doors (1 unit)
    door_price = sinapi.get_price("SINAPI_003A", uf, month)
    if door_price["found"]:
        door_cost = 1 * door_price["value"]
        estimate["items"].append({
            "code": "SINAPI_003A",
            "description": door_price["description"],
            "unit": "un",
            "qty": 1,
            "unit_cost": door_price["value"],
            "cost": door_cost,
        })
        estimate["total_cost"] += door_cost
    
    # 4. Windows (1 unit)
    window_price = sinapi.get_price("SINAPI_004A", uf, month)
    if window_price["found"]:
        window_cost = 1 * window_price["value"]
        estimate["items"].append({
            "code": "SINAPI_004A",
            "description": window_price["description"],
            "unit": "un",
            "qty": 1,
            "unit_cost": window_price["value"],
            "cost": window_cost,
        })
        estimate["total_cost"] += window_cost
    
    # Return estimate response
    response = {
        "ok": True,
        "ts": datetime.now().isoformat(),
        "source": "scene_spec_with_sinapi",
        "totals": {
            "cost_total": round(estimate["total_cost"], 2),
            "currency": "BRL",
        },
        "items": estimate["items"],
        "notes": estimate["warnings"],
    }
    
    return response


def example_search_sinapi():
    """Example: Search SINAPI by keyword."""
    sinapi_db = Path("/path/to/aurion_data/sinapi/db/sinapi.sqlite")
    sinapi = SinapiPriceLookup(sinapi_db)
    
    # Search for walls
    results = sinapi.search_by_keyword("parede", uf="SP", month="2026-01")
    
    print(f"Found {len(results)} items matching 'parede':")
    for item in results:
        print(f"  {item['code']}: {item['description']} -> R${item['value']:.2f}/{item['unit']}")
    
    # Get top 10 expensive items
    top_items = sinapi.get_top_items(uf="SP", limit=10)
    
    print("\nTop 10 most expensive items:")
    for item in top_items:
        print(f"  R${item['value']:8.2f} - {item['code']}: {item['description']}")


if __name__ == "__main__":
    # Example usage
    print("=== Saturno + SINAPI Integration Example ===")
    print()
    
    # Example 1: Cost estimation with fallbacks
    estimate = example_saturno_estimate_with_sinapi()
    print("Estimate result:")
    print(f"  Total: R${estimate['totals']['cost_total']:.2f}")
    print(f"  Items: {len(estimate['items'])}")
    print(f"  Warnings: {len(estimate['notes'])}")
    print()
    
    # Example 2: Search and top items
    print("(Skipping live search example - requires populated database)")
    # example_search_sinapi()
