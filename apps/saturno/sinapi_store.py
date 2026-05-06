"""
SINAPI local SQLite store.

Provides functions to initialize, query, and manage SINAPI pricing data.
"""
import json
import sqlite3
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime


class SinapiStore:
    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_db()

    def init_db(self):
        """Initialize database schema if not exists."""
        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()

        # core tables
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sinapi_prices (
                month TEXT NOT NULL,
                uf TEXT NOT NULL,
                item_code TEXT NOT NULL,
                item_type TEXT,
                description TEXT,
                unit TEXT,
                price REAL,
                source_file TEXT,
                row_hash TEXT,
                created_at TEXT,
                PRIMARY KEY (month, uf, item_code)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sinapi_meta (
                month TEXT NOT NULL,
                uf TEXT NOT NULL,
                ingested_at TEXT,
                files_count INTEGER DEFAULT 0,
                rows_total INTEGER DEFAULT 0,
                rows_ok INTEGER DEFAULT 0,
                rows_skipped INTEGER DEFAULT 0,
                notes TEXT,
                PRIMARY KEY (month, uf)
            )
        """)

        # additional tables for full SINAPI composition support
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sinapi_insumos (
                month TEXT,
                item_code TEXT,
                description TEXT,
                unit TEXT,
                created_at TEXT,
                PRIMARY KEY(month,item_code)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sinapi_servicos (
                month TEXT,
                service_code TEXT,
                description TEXT,
                unit TEXT,
                created_at TEXT,
                PRIMARY KEY(month,service_code)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sinapi_precos (
                month TEXT,
                uf TEXT,
                item_code TEXT,
                unit TEXT,
                price REAL,
                created_at TEXT,
                PRIMARY KEY(month,uf,item_code)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sinapi_composicoes (
                month TEXT,
                composition_code TEXT,
                description TEXT,
                unit TEXT,
                created_at TEXT,
                PRIMARY KEY(month,composition_code)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sinapi_composition_items (
                month TEXT,
                composition_code TEXT,
                item_code TEXT,
                coefficient REAL,
                unit TEXT,
                PRIMARY KEY(month,composition_code,item_code)
            )
        """)

        # indices for search performance
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_month_uf_type 
            ON sinapi_prices(month, uf, item_type)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_description 
            ON sinapi_prices(description COLLATE NOCASE)
        """)

        # indices for new tables
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_insumos_month_code
            ON sinapi_insumos(month, item_code)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_servicos_month_code
            ON sinapi_servicos(month, service_code)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_precos_month_uf
            ON sinapi_precos(month, uf)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_composicoes_month_code
            ON sinapi_composicoes(month, composition_code)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_composition_items_month
            ON sinapi_composition_items(month, composition_code)
        """)

        conn.commit()
        conn.close()

    def upsert_price(
        self,
        month: str,
        uf: str,
        item_code: str,
        item_type: str,
        description: str,
        unit: str,
        price: float,
        source_file: str,
        row_hash: str = "",
    ) -> bool:
        """Insert or update a price record. Returns True if inserted/updated."""
        try:
            conn = sqlite3.connect(str(self.db_path))
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT OR REPLACE INTO sinapi_prices 
                (month, uf, item_code, item_type, description, unit, price, source_file, row_hash, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    month,
                    uf,
                    item_code,
                    item_type,
                    description,
                    unit,
                    price,
                    source_file,
                    row_hash,
                    datetime.utcnow().isoformat(),
                ),
            )
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"[ERROR] upsert_price: {e}")
            return False

    def list_months(self) -> List[str]:
        """List all unique months in the database."""
        try:
            conn = sqlite3.connect(str(self.db_path))
            cursor = conn.cursor()
            cursor.execute("SELECT DISTINCT month FROM sinapi_prices ORDER BY month DESC")
            rows = cursor.fetchall()
            conn.close()
            return [r[0] for r in rows] if rows else []
        except Exception:
            return []

    def list_ufs(self, month: str) -> List[str]:
        """List all UFs for a given month."""
        try:
            conn = sqlite3.connect(str(self.db_path))
            cursor = conn.cursor()
            cursor.execute(
                "SELECT DISTINCT uf FROM sinapi_prices WHERE month = ? ORDER BY uf",
                (month,),
            )
            rows = cursor.fetchall()
            conn.close()
            return [r[0] for r in rows] if rows else []
        except Exception:
            return []

    def search(
        self,
        q: str,
        month: str,
        uf: str,
        item_type: Optional[str] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """Search items by description/code with optional type filter."""
        try:
            conn = sqlite3.connect(str(self.db_path))
            cursor = conn.cursor()

            # Search by code or description (case-insensitive LIKE)
            query_pattern = f"%{q}%"
            if item_type:
                cursor.execute(
                    """
                    SELECT item_code, item_type, description, unit, price, source_file
                    FROM sinapi_prices
                    WHERE month = ? AND uf = ? AND item_type = ?
                      AND (item_code LIKE ? OR description LIKE ? COLLATE NOCASE)
                    LIMIT ?
                    """,
                    (month, uf, item_type, query_pattern, query_pattern, limit),
                )
            else:
                cursor.execute(
                    """
                    SELECT item_code, item_type, description, unit, price, source_file
                    FROM sinapi_prices
                    WHERE month = ? AND uf = ?
                      AND (item_code LIKE ? OR description LIKE ? COLLATE NOCASE)
                    LIMIT ?
                    """,
                    (month, uf, query_pattern, query_pattern, limit),
                )
            rows = cursor.fetchall()
            conn.close()

            return [
                {
                    "code": r[0],
                    "type": r[1],
                    "description": r[2],
                    "unit": r[3],
                    "price": r[4],
                    "source_file": r[5],
                }
                for r in rows
            ]
        except Exception as e:
            print(f"[ERROR] search: {e}")
            return []

    def get_item(self, code: str, month: str, uf: str) -> Optional[Dict[str, Any]]:
        """Get a specific item by code."""
        try:
            conn = sqlite3.connect(str(self.db_path))
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT item_code, item_type, description, unit, price, source_file
                FROM sinapi_prices
                WHERE month = ? AND uf = ? AND item_code = ?
                """,
                (month, uf, code),
            )
            row = cursor.fetchone()
            conn.close()

            if row:
                return {
                    "code": row[0],
                    "type": row[1],
                    "description": row[2],
                    "unit": row[3],
                    "price": row[4],
                    "source_file": row[5],
                }
            return None
        except Exception as e:
            print(f"[ERROR] get_item: {e}")
            return None

    def set_ingest_meta(
        self,
        month: str,
        uf: str,
        files_count: int,
        rows_total: int,
        rows_ok: int,
        rows_skipped: int,
        notes: str = "",
    ) -> bool:
        """Record ingestion metadata."""
        try:
            conn = sqlite3.connect(str(self.db_path))
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT OR REPLACE INTO sinapi_meta
                (month, uf, ingested_at, files_count, rows_total, rows_ok, rows_skipped, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    month,
                    uf,
                    datetime.utcnow().isoformat(),
                    files_count,
                    rows_total,
                    rows_ok,
                    rows_skipped,
                    notes,
                ),
            )
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"[ERROR] set_ingest_meta: {e}")
            return False

    def get_ingest_meta(self, month: str, uf: str) -> Optional[Dict[str, Any]]:
        """Retrieve ingestion metadata."""
        try:
            conn = sqlite3.connect(str(self.db_path))
            cursor = conn.cursor()
            cursor.execute(
                "SELECT ingested_at, files_count, rows_total, rows_ok, rows_skipped, notes FROM sinapi_meta WHERE month = ? AND uf = ?",
                (month, uf),
            )
            row = cursor.fetchone()
            conn.close()

            if row:
                return {
                    "ingested_at": row[0],
                    "files_count": row[1],
                    "rows_total": row[2],
                    "rows_ok": row[3],
                    "rows_skipped": row[4],
                    "notes": row[5],
                }
            return None
        except Exception:
            return None

    def count_items(self, month: str, uf: str) -> int:
        """Count items for a given month/uf."""
        try:
            conn = sqlite3.connect(str(self.db_path))
            cursor = conn.cursor()
            cursor.execute(
                "SELECT COUNT(*) FROM sinapi_prices WHERE month = ? AND uf = ?",
                (month, uf),
            )
            count = cursor.fetchone()[0]
            conn.close()
            return count
        except Exception:
            return 0
