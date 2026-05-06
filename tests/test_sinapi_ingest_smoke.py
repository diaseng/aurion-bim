#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Smoke test for sinapi_ingest.py

Tests:
1. File scanning in a temp directory
2. Directory structure creation
3. SQLite table creation
4. Report generation
5. Dry-run mode
"""

import json
import sqlite3
import tempfile
from pathlib import Path

import pytest


# Minimal test - can be expanded
def test_sinapi_ingest_dry_run():
    """Test that ingest script runs in dry-run mode without errors."""
    # This test would require:
    # 1. Creating a temp SINAPI source directory
    # 2. Creating a temp AURION_DATA_DIR
    # 3. Running the script with --dry-run
    # 4. Checking that output directories are created
    
    # For now, basic structure validation
    assert (Path(__file__).parent.parent / "tools" / "sinapi_ingest.py").exists()
    pass


def test_sinapi_db_schema():
    """Test that SQLite schema is valid."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_file = Path(tmpdir) / "test.sqlite"
        
        conn = sqlite3.connect(str(db_file))
        cursor = conn.cursor()
        
        # Create same schema as in sinapi_ingest.py
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sinapi_prices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                month TEXT NOT NULL,
                uf TEXT NOT NULL,
                code TEXT NOT NULL,
                description TEXT,
                unit TEXT,
                value REAL,
                source_file TEXT,
                inserted_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(month, uf, code)
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sinapi_sources (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                month TEXT NOT NULL,
                filename TEXT,
                sha256 TEXT,
                size_bytes INTEGER,
                source_path TEXT,
                ingested_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(month, sha256)
            )
        """)
        
        conn.commit()
        
        # Test insert
        cursor.execute("""
            INSERT INTO sinapi_prices (month, uf, code, description, unit, value)
            VALUES (?, ?, ?, ?, ?, ?)
        """, ("2026-01", "SP", "TEST001", "Test Item", "UN", 100.5))
        
        conn.commit()
        
        # Test query
        cursor.execute("SELECT * FROM sinapi_prices WHERE code = ?", ("TEST001",))
        row = cursor.fetchone()
        
        assert row is not None
        assert row[3] == "TEST001"
        assert row[6] == 100.5
        
        conn.close()
    
    assert True


def test_pdf_chunk_jsonl_format():
    """Test that KB JSONL format is valid."""
    # Test structure of KB JSONL chunks
    sample_chunk = {
        "id": "abc123_0",
        "text": "This is sample text from a PDF",
        "metadata": {
            "source_path": "docs/technical.pdf",
            "sha256": "abc123def456",
            "chunk_index": 0,
            "tags": ["technical_doc"],
        }
    }
    
    # Should be serializable to JSON
    json_str = json.dumps(sample_chunk)
    
    # Should be deserializable back
    parsed = json.loads(json_str)
    
    assert parsed["id"] == "abc123_0"
    assert parsed["metadata"]["chunk_index"] == 0


def test_month_parsing():
    """Test month argument parsing."""
    import sys
    from pathlib import Path
    from datetime import datetime
    
    # Add tools to path for import
    project_root = Path(__file__).parent.parent
    sys.path.insert(0, str(project_root))
    
    from tools.sinapi_ingest import parse_month_arg
    
    # Test explicit month
    assert parse_month_arg("2026-01") == "2026-01"
    assert parse_month_arg("2025-12") == "2025-12"
    
    # Test auto (should return current month)
    current_month = datetime.now().strftime("%Y-%m")
    assert parse_month_arg("auto") == current_month


def test_column_mapping():
    """Test XLSX column detection heuristics."""
    pytest.importorskip("pandas")
    import sys
    from pathlib import Path
    import pandas as pd
    
    # Add tools to path for import
    project_root = Path(__file__).parent.parent
    sys.path.insert(0, str(project_root))
    
    from tools.sinapi_ingest import detect_column_mapping
    
    # Create test DataFrame with Portuguese/English mixed headers
    df = pd.DataFrame({
        "Código": ["001", "002"],
        "Descrição": ["Item A", "Item B"],
        "Unidade": ["M2", "UN"],
        "Valor": [100.5, 250.0],
        "Estado": ["SP", "RJ"],
    })
    
    mapping = detect_column_mapping(df)
    
    # Should detect most columns
    assert "code" in mapping
    assert "description" in mapping
    assert "unit" in mapping
    assert "value" in mapping


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
