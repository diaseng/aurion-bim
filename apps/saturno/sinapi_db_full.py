"""
SINAPI Database Module - Full Composition Support

Enhanced schema with composition tables for cost breakdown:
  - sinapi_insumos: Budget inputs/materials
  - sinapi_servicos: Services (labor)
  - sinapi_precos: Unit prices by month/UF (from precos Excel)
  - sinapi_composicoes: Composite cost items (sum of insumos + servicos)
  - sinapi_composition_items: Items that make up a composition with coefficients

Usage:
  db = SinapiDBFull()
  db.init_db()
  
  # Query compositions
  comp = db.get_composition("COMP_001", month="2026-01")
  cost = db.compute_composition_cost("COMP_001", month="2026-01", uf="SP")
  composed = db.search_compositions(term="parede", month="2026-01")
"""

import os
import sqlite3
from pathlib import Path
from typing import Optional, Dict, Any, List
from datetime import datetime


def _default_db_path() -> Path:
    """Return default SINAPI database path."""
    aurion_data_dir = os.getenv("AURION_DATA_DIR", str(Path.cwd() / "aurion_data"))
    return Path(aurion_data_dir) / "saturno" / "saturno.db"


class SinapiDBFull:
    """SINAPI database with full composition support."""
    
    def __init__(self, db_path: Optional[str] = None):
        """Initialize database connection."""
        if db_path is None:
            db_path = str(_default_db_path())
        
        self.db_path = Path(db_path)
        self._conn: Optional[sqlite3.Connection] = None
    
    def connect(self) -> None:
        """Open database connection, create if missing."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode = WAL")  # Better for concurrent access
    
    def disconnect(self) -> None:
        """Close database connection."""
        if self._conn:
            self._conn.close()
            self._conn = None
    
    def _ensure_connected(self) -> None:
        """Ensure database connection is open."""
        if self._conn is None:
            self.connect()
    
    def init_db(self) -> Dict[str, bool]:
        """
        Initialize/upgrade database schema.
        Returns: {table_name: created_or_existed}
        """
        self._ensure_connected()
        cursor = self._conn.cursor()
        results = {}
        
        # 1. INSUMOS (materials/inputs)
        try:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sinapi_insumos (
                    month TEXT NOT NULL,
                    item_code TEXT NOT NULL,
                    description TEXT,
                    unit TEXT,
                    item_type TEXT DEFAULT 'insumo',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (month, item_code)
                )
            """)
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_insumos_month ON sinapi_insumos(month)"
            )
            self._conn.commit()
            results["sinapi_insumos"] = True
        except Exception as e:
            print(f"[SINAPI_DB] Error creating sinapi_insumos: {e}")
            results["sinapi_insumos"] = False
        
        # 2. SERVICOS (labor/services)
        try:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sinapi_servicos (
                    month TEXT NOT NULL,
                    service_code TEXT NOT NULL,
                    description TEXT,
                    unit TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (month, service_code)
                )
            """)
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_servicos_month ON sinapi_servicos(month)"
            )
            self._conn.commit()
            results["sinapi_servicos"] = True
        except Exception as e:
            print(f"[SINAPI_DB] Error creating sinapi_servicos: {e}")
            results["sinapi_servicos"] = False
        
        # 3. PRECOS (unit prices per state/month)
        try:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sinapi_precos (
                    month TEXT NOT NULL,
                    uf TEXT NOT NULL,
                    item_code TEXT NOT NULL,
                    unit TEXT,
                    price REAL,
                    source_file TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (month, uf, item_code)
                )
            """)
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_precos_month_uf ON sinapi_precos(month, uf)"
            )
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_precos_code ON sinapi_precos(item_code)"
            )
            self._conn.commit()
            results["sinapi_precos"] = True
        except Exception as e:
            print(f"[SINAPI_DB] Error creating sinapi_precos: {e}")
            results["sinapi_precos"] = False
        
        # 4. COMPOSICOES (composite cost items)
        try:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sinapi_composicoes (
                    month TEXT NOT NULL,
                    composition_code TEXT NOT NULL,
                    description TEXT,
                    unit TEXT,
                    has_insumos INTEGER DEFAULT 0,
                    has_servicos INTEGER DEFAULT 0,
                    item_count INTEGER DEFAULT 0,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (month, composition_code)
                )
            """)
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_composicoes_month ON sinapi_composicoes(month)"
            )
            self._conn.commit()
            results["sinapi_composicoes"] = True
        except Exception as e:
            print(f"[SINAPI_DB] Error creating sinapi_composicoes: {e}")
            results["sinapi_composicoes"] = False
        
        # 5. COMPOSITION_ITEMS (component breakdown)
        try:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sinapi_composition_items (
                    month TEXT NOT NULL,
                    composition_code TEXT NOT NULL,
                    item_code TEXT NOT NULL,
                    item_desc TEXT,
                    unit TEXT,
                    coefficient REAL,
                    item_kind TEXT DEFAULT 'insumo',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (month, composition_code, item_code)
                )
            """)
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_comp_items_code ON sinapi_composition_items(month, composition_code)"
            )
            self._conn.commit()
            results["sinapi_composition_items"] = True
        except Exception as e:
            print(f"[SINAPI_DB] Error creating sinapi_composition_items: {e}")
            results["sinapi_composition_items"] = False
        
        # 6. INGEST_METADATA (audit trail)
        try:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sinapi_ingest_metadata (
                    month TEXT NOT NULL,
                    table_name TEXT NOT NULL,
                    rows_inserted INTEGER,
                    rows_updated INTEGER,
                    ingest_time_ms INTEGER,
                    errors TEXT,
                    completed_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (month, table_name)
                )
            """)
            self._conn.commit()
            results["sinapi_ingest_metadata"] = True
        except Exception as e:
            print(f"[SINAPI_DB] Error creating sinapi_ingest_metadata: {e}")
            results["sinapi_ingest_metadata"] = False
        
        return results
    
    # ===== INSUMOS OPERATIONS =====
    
    def upsert_insumo(self, month: str, code: str, description: str, unit: str, item_type: str = "insumo") -> bool:
        """Insert or replace an insumo."""
        self._ensure_connected()
        try:
            self._conn.execute("""
                INSERT OR REPLACE INTO sinapi_insumos (month, item_code, description, unit, item_type)
                VALUES (?, ?, ?, ?, ?)
            """, (month, code, description, unit, item_type))
            self._conn.commit()
            return True
        except Exception as e:
            print(f"[SINAPI_DB] Error upserting insumo {code}: {e}")
            return False
    
    def get_insumo(self, month: str, code: str) -> Optional[Dict[str, Any]]:
        """Get a single insumo by code."""
        self._ensure_connected()
        try:
            cursor = self._conn.execute("""
                SELECT month, item_code, description, unit, item_type, created_at
                FROM sinapi_insumos
                WHERE month = ? AND item_code = ?
            """, (month, code))
            row = cursor.fetchone()
            if row:
                return dict(row)
            return None
        except Exception as e:
            print(f"[SINAPI_DB] Error getting insumo {code}: {e}")
            return None
    
    # ===== SERVICOS OPERATIONS =====
    
    def upsert_servico(self, month: str, code: str, description: str, unit: str) -> bool:
        """Insert or replace a servico."""
        self._ensure_connected()
        try:
            self._conn.execute("""
                INSERT OR REPLACE INTO sinapi_servicos (month, service_code, description, unit)
                VALUES (?, ?, ?, ?)
            """, (month, code, description, unit))
            self._conn.commit()
            return True
        except Exception as e:
            print(f"[SINAPI_DB] Error upserting servico {code}: {e}")
            return False
    
    def get_servico(self, month: str, code: str) -> Optional[Dict[str, Any]]:
        """Get a single servico by code."""
        self._ensure_connected()
        try:
            cursor = self._conn.execute("""
                SELECT month, service_code, description, unit, created_at
                FROM sinapi_servicos
                WHERE month = ? AND service_code = ?
            """, (month, code))
            row = cursor.fetchone()
            if row:
                return dict(row)
            return None
        except Exception as e:
            print(f"[SINAPI_DB] Error getting servico {code}: {e}")
            return None
    
    # ===== PRECOS OPERATIONS =====
    
    def upsert_preco(self, month: str, uf: str, code: str, unit: str, price: float, source_file: str = "") -> bool:
        """Insert or replace a price."""
        self._ensure_connected()
        try:
            self._conn.execute("""
                INSERT OR REPLACE INTO sinapi_precos (month, uf, item_code, unit, price, source_file)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (month, uf, code, unit, price, source_file))
            self._conn.commit()
            return True
        except Exception as e:
            print(f"[SINAPI_DB] Error upserting preco {code}/{uf}: {e}")
            return False
    
    def get_preco(self, month: str, uf: str, code: str) -> Optional[Dict[str, Any]]:
        """Get a single price by month/UF/code."""
        self._ensure_connected()
        try:
            cursor = self._conn.execute("""
                SELECT month, uf, item_code, unit, price, source_file, created_at
                FROM sinapi_precos
                WHERE month = ? AND uf = ? AND item_code = ?
            """, (month, uf, code))
            row = cursor.fetchone()
            if row:
                return dict(row)
            return None
        except Exception as e:
            print(f"[SINAPI_DB] Error getting preco {code}/{uf}: {e}")
            return None
    
    def list_ufs_for_month(self, month: str) -> List[str]:
        """List all UFs available for a month."""
        self._ensure_connected()
        try:
            cursor = self._conn.execute("""
                SELECT DISTINCT uf FROM sinapi_precos WHERE month = ? ORDER BY uf
            """, (month,))
            return [row[0] for row in cursor.fetchall()]
        except Exception as e:
            print(f"[SINAPI_DB] Error listing UFs: {e}")
            return []
    
    # ===== COMPOSICOES OPERATIONS =====
    
    def upsert_composicao(
        self,
        month: str,
        code: str,
        description: str,
        unit: str,
        has_insumos: int = 0,
        has_servicos: int = 0,
        item_count: int = 0
    ) -> bool:
        """Insert or replace a composition."""
        self._ensure_connected()
        try:
            self._conn.execute("""
                INSERT OR REPLACE INTO sinapi_composicoes 
                (month, composition_code, description, unit, has_insumos, has_servicos, item_count)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (month, code, description, unit, has_insumos, has_servicos, item_count))
            self._conn.commit()
            return True
        except Exception as e:
            print(f"[SINAPI_DB] Error upserting composicao {code}: {e}")
            return False
    
    def get_composition(self, month: str, code: str) -> Optional[Dict[str, Any]]:
        """Get a single composition by code."""
        self._ensure_connected()
        try:
            cursor = self._conn.execute("""
                SELECT month, composition_code, description, unit, has_insumos, has_servicos, item_count, created_at
                FROM sinapi_composicoes
                WHERE month = ? AND composition_code = ?
            """, (month, code))
            row = cursor.fetchone()
            if row:
                return dict(row)
            return None
        except Exception as e:
            print(f"[SINAPI_DB] Error getting composition {code}: {e}")
            return None
    
    def search_compositions(self, term: str, month: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Search compositions by description."""
        self._ensure_connected()
        try:
            cursor = self._conn.execute("""
                SELECT month, composition_code, description, unit, item_count
                FROM sinapi_composicoes
                WHERE month = ? AND (description LIKE ? OR composition_code LIKE ?)
                ORDER BY item_count DESC
                LIMIT ?
            """, (month, f"%{term}%", f"%{term}%", limit))
            
            results = []
            for row in cursor.fetchall():
                results.append(dict(row))
            return results
        except Exception as e:
            print(f"[SINAPI_DB] Error searching compositions: {e}")
            return []
    
    # ===== COMPOSITION_ITEMS OPERATIONS =====
    
    def upsert_composition_item(
        self,
        month: str,
        composition_code: str,
        item_code: str,
        item_desc: str,
        unit: str,
        coefficient: float,
        item_kind: str = "insumo"
    ) -> bool:
        """Insert or replace a composition item (component)."""
        self._ensure_connected()
        try:
            self._conn.execute("""
                INSERT OR REPLACE INTO sinapi_composition_items
                (month, composition_code, item_code, item_desc, unit, coefficient, item_kind)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (month, composition_code, item_code, item_desc, unit, coefficient, item_kind))
            self._conn.commit()
            return True
        except Exception as e:
            print(f"[SINAPI_DB] Error upserting composition item {composition_code}/{item_code}: {e}")
            return False
    
    def get_composition_items(self, month: str, composition_code: str) -> List[Dict[str, Any]]:
        """Get all items for a composition."""
        self._ensure_connected()
        try:
            cursor = self._conn.execute("""
                SELECT month, composition_code, item_code, item_desc, unit, coefficient, item_kind
                FROM sinapi_composition_items
                WHERE month = ? AND composition_code = ?
                ORDER BY item_kind, item_code
            """, (month, composition_code))
            
            results = []
            for row in cursor.fetchall():
                results.append(dict(row))
            return results
        except Exception as e:
            print(f"[SINAPI_DB] Error getting composition items: {e}")
            return []
    
    def compute_composition_cost(self, month: str, composition_code: str, uf: str) -> Dict[str, Any]:
        """
        Compute total cost of a composition for a given UF.
        
        Returns: {
            "ok": bool,
            "composition_code": str,
            "unit": str,
            "total_cost": float,
            "items": [{item_code, coefficient, unit_price, subtotal, item_kind}],
            "missing_items": [item_code],
            "notes": [str]
        }
        """
        self._ensure_connected()
        
        # Get composition details
        comp = self.get_composition(month, composition_code)
        if not comp:
            return {
                "ok": False,
                "composition_code": composition_code,
                "total_cost": 0.0,
                "items": [],
                "missing_items": [],
                "notes": [f"Composition {composition_code} not found"],
            }
        
        # Get items in composition
        items = self.get_composition_items(month, composition_code)
        if not items:
            return {
                "ok": False,
                "composition_code": composition_code,
                "unit": comp.get("unit", "un"),
                "total_cost": 0.0,
                "items": [],
                "missing_items": [],
                "notes": [f"Composition {composition_code} has no items"],
            }
        
        # Calculate cost
        total_cost = 0.0
        result_items = []
        missing = []
        
        for item in items:
            item_code = item["item_code"]
            coefficient = item["coefficient"]
            
            # Get price for this item and UF
            preco = self.get_preco(month, uf, item_code)
            
            if not preco or preco.get("price") is None:
                missing.append(item_code)
                result_items.append({
                    "item_code": item_code,
                    "description": item.get("item_desc", ""),
                    "coefficient": coefficient,
                    "unit": item.get("unit", ""),
                    "unit_price": None,
                    "subtotal": 0.0,
                    "item_kind": item.get("item_kind", "insumo"),
                })
                continue
            
            unit_price = float(preco["price"])
            subtotal = coefficient * unit_price
            total_cost += subtotal
            
            result_items.append({
                "item_code": item_code,
                "description": item.get("item_desc", ""),
                "coefficient": coefficient,
                "unit": preco.get("unit", "un"),
                "unit_price": unit_price,
                "subtotal": subtotal,
                "item_kind": item.get("item_kind", "insumo"),
            })
        
        notes = []
        if missing:
            notes.append(f"Missing prices for {len(missing)} items: {', '.join(missing)}")
        
        return {
            "ok": True,
            "composition_code": composition_code,
            "description": comp.get("description", ""),
            "unit": comp.get("unit", "un"),
            "total_cost": round(total_cost, 2),
            "items": result_items,
            "missing_items": missing,
            "notes": notes,
        }
    
    # ===== METADATA OPERATIONS =====
    
    def set_ingest_metadata(
        self,
        month: str,
        table_name: str,
        rows_inserted: int,
        rows_updated: int,
        ingest_time_ms: int,
        errors: str = ""
    ) -> bool:
        """Record ingest metadata."""
        self._ensure_connected()
        try:
            self._conn.execute("""
                INSERT OR REPLACE INTO sinapi_ingest_metadata
                (month, table_name, rows_inserted, rows_updated, ingest_time_ms, errors)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (month, table_name, rows_inserted, rows_updated, ingest_time_ms, errors))
            self._conn.commit()
            return True
        except Exception as e:
            print(f"[SINAPI_DB] Error setting metadata: {e}")
            return False
    
    def get_ingest_metadata(self, month: str) -> Dict[str, Any]:
        """Get ingest metadata for a month."""
        self._ensure_connected()
        try:
            cursor = self._conn.execute("""
                SELECT table_name, rows_inserted, rows_updated, ingest_time_ms, errors, completed_at
                FROM sinapi_ingest_metadata
                WHERE month = ?
                ORDER BY completed_at DESC
            """, (month,))
            
            results = {}
            for row in cursor.fetchall():
                results[row["table_name"]] = {
                    "rows_inserted": row["rows_inserted"],
                    "rows_updated": row["rows_updated"],
                    "ingest_time_ms": row["ingest_time_ms"],
                    "errors": row["errors"],
                    "completed_at": row["completed_at"],
                }
            
            return results
        except Exception as e:
            print(f"[SINAPI_DB] Error getting metadata: {e}")
            return {}
    
    def commit(self) -> None:
        """Commit pending transactions."""
        if self._conn:
            self._conn.commit()
    
    def bulk_upsert_precos(self, precos_list: List[tuple]) -> int:
        """
        Bulk insert prices (optimized for large data).
        
        precos_list: [(month, uf, item_code, unit, price, source_file), ...]
        Returns: number of rows inserted
        """
        self._ensure_connected()
        try:
            self._conn.executemany("""
                INSERT OR REPLACE INTO sinapi_precos (month, uf, item_code, unit, price, source_file)
                VALUES (?, ?, ?, ?, ?, ?)
            """, precos_list)
            self._conn.commit()
            return len(precos_list)
        except Exception as e:
            print(f"[SINAPI_DB] Error bulk upserting precos: {e}")
            return 0
    
    def bulk_upsert_composition_items(self, items_list: List[tuple]) -> int:
        """
        Bulk insert composition items.
        
        items_list: [(month, composition_code, item_code, item_desc, unit, coefficient, item_kind), ...]
        Returns: number of rows inserted
        """
        self._ensure_connected()
        try:
            self._conn.executemany("""
                INSERT OR REPLACE INTO sinapi_composition_items
                (month, composition_code, item_code, item_desc, unit, coefficient, item_kind)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, items_list)
            self._conn.commit()
            return len(items_list)
        except Exception as e:
            print(f"[SINAPI_DB] Error bulk upserting composition items: {e}")
            return 0
    
    def count_items(self, table_name: str, month: str, uf: Optional[str] = None) -> int:
        """Count items in a table."""
        self._ensure_connected()
        try:
            if table_name == "sinapi_precos" and uf:
                cursor = self._conn.execute(
                    f"SELECT COUNT(*) FROM {table_name} WHERE month = ? AND uf = ?",
                    (month, uf)
                )
            else:
                cursor = self._conn.execute(
                    f"SELECT COUNT(*) FROM {table_name} WHERE month = ?",
                    (month,)
                )
            return cursor.fetchone()[0]
        except Exception as e:
            print(f"[SINAPI_DB] Error counting items in {table_name}: {e}")
            return 0
