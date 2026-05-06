"""
Test SINAPI ingestion in sample mode (no external XLSX files required)
"""
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest


def test_sinapi_ingest_sample_runs():
    """Test that sinapi_ingest.py --sample completes successfully."""
    result = subprocess.run(
        [sys.executable, "tools/sinapi_ingest.py", "--sample"],
        capture_output=True,
        text=True,
        cwd=Path(__file__).parent.parent
    )
    
    assert result.returncode == 0, f"sinapi_ingest failed:\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
    assert "[SAMPLE MODE] Sample dataset generated" in result.stdout


def test_sinapi_sample_database_created():
    """Test that sample data is correctly inserted into database."""
    # Get AURION_DATA_DIR
    aurion_data = Path(os.getenv(
        "AURION_DATA_DIR",
        Path(__file__).parent.parent / "aurion_data"
    ))
    
    db_path = aurion_data / "sinapi" / "db" / "sinapi.sqlite"
    
    # Should exist after sample generation
    assert db_path.exists(), f"Database not found: {db_path}"
    
    # Query the database
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    
    # Check prices table exists and has sample data
    cursor.execute("SELECT COUNT(*) FROM sinapi_prices WHERE month = 'sample'")
    count = cursor.fetchone()[0]
    
    assert count >= 10, f"Expected >= 10 sample prices, got {count}"
    
    # Check for specific codes
    cursor.execute(
        "SELECT COUNT(*) FROM sinapi_prices WHERE month = 'sample' AND code = '001'"
    )
    assert cursor.fetchone()[0] == 1, "Sample code '001' (Concreto) not found"
    
    conn.close()


def test_sinapi_sample_csv_export():
    """Test that CSV files are exported from sample data."""
    aurion_data = Path(os.getenv(
        "AURION_DATA_DIR",
        Path(__file__).parent.parent / "aurion_data"
    ))
    
    csv_path = aurion_data / "saturno" / "sinapi" / "processed" / "sample" / "precos.csv"
    
    assert csv_path.exists(), f"CSV not exported: {csv_path}"
    
    # Check CSV content
    with open(csv_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    assert len(lines) > 1, "CSV should have header + data rows"
    assert "code" in lines[0], "CSV header should contain 'code'"
    assert "001" in lines[1], "CSV should contain sample data"


def test_sinapi_sample_latest_pointer():
    """Test that latest.json pointer is created."""
    aurion_data = Path(os.getenv(
        "AURION_DATA_DIR",
        Path(__file__).parent.parent / "aurion_data"
    ))
    
    latest_path = aurion_data / "saturno" / "sinapi" / "latest" / "latest.json"
    
    assert latest_path.exists(), f"Latest pointer not found: {latest_path}"
    
    with open(latest_path, 'r', encoding='utf-8') as f:
        latest_data = json.load(f)
    
    assert latest_data.get("period") == "sample", "Latest pointer should reference 'sample' period"
    assert "paths" in latest_data, "Latest pointer should have 'paths' key"


def test_sinapi_ingest_with_tempdir(monkeypatch):
    """Test ingestion with isolated temporary directory."""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Override AURION_DATA_DIR
        monkeypatch.setenv("AURION_DATA_DIR", tmpdir)
        
        result = subprocess.run(
            [sys.executable, "tools/sinapi_ingest.py", "--sample"],
            capture_output=True,
            text=True,
            cwd=Path(__file__).parent.parent
        )
        
        assert result.returncode == 0, f"Ingestion failed: {result.stderr}"
        
        # Check temp directory structure
        temp_db = Path(tmpdir) / "sinapi" / "db" / "sinapi.sqlite"
        assert temp_db.exists(), f"Database not in temp dir: {tmp_db}"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
