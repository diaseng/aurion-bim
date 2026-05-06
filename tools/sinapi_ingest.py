#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Aurion SINAPI Ingestion Tool v1
================================

Objective:
- Scan entire SINAPI documentation folder (PDFs, docs, xlsx, csvs, etc.)
- Index files with metadata (sha256, size, mtime, tags)
- Extract PDF text into knowledge base JSONL chunks
- Ingest 4 SINAPI price sheets (XLSX) from SINAPI-2026-01-formato-xlsx
- Generate reports (json, markdown, SQL examples, sanity checks)
- Support monthly updates with idempotent upsert logic

Usage:
    python tools/sinapi_ingest.py --month 2026-01
    python tools/sinapi_ingest.py --month auto
    python tools/sinapi_ingest.py --dry-run

"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import logging
import os
import re
import sqlite3
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    import pandas as pd
except ImportError:
    pd = None

try:
    from PyPDF2 import PdfReader
except ImportError:
    PdfReader = None


# ============================= CONFIG =============================

PROJECT_ROOT = Path(__file__).parent.parent
AURION_DATA_DIR = Path(os.getenv("AURION_DATA_DIR", str(PROJECT_ROOT / "aurion_data")))
SINAPI_SRC_ROOT = PROJECT_ROOT / "sinapi"
SINAPI_XLSX_DIR = SINAPI_SRC_ROOT / "SINAPI-2026-01-formato-xlsx"

SINAPI_DATA_DIR = AURION_DATA_DIR / "sinapi"
SINAPI_RAW_SNAPSHOT_DIR = SINAPI_DATA_DIR / "raw_snapshot"
SINAPI_DB_DIR = SINAPI_DATA_DIR / "db"
SINAPI_PARQUET_DIR = SINAPI_DATA_DIR / "parquet"
SINAPI_KB_DIR = SINAPI_DATA_DIR / "kb_jsonl"
SINAPI_REPORTS_DIR = SINAPI_DATA_DIR / "reports"
SINAPI_DB_FILE = SINAPI_DB_DIR / "sinapi.sqlite"


# ============================= LOGGING =============================

def setup_logging(verbose: bool = False) -> logging.Logger:
    """Setup logging with short format."""
    level = logging.DEBUG if verbose else logging.INFO
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(level)
    formatter = logging.Formatter("[SINAPI] %(levelname)s: %(message)s")
    handler.setFormatter(formatter)
    logger = logging.getLogger("sinapi_ingest")
    logger.setLevel(level)
    logger.handlers.clear()
    logger.addHandler(handler)
    return logger


log = setup_logging()


# ============================= HELPERS =============================

def parse_month_arg(month_str: str) -> str:
    """Parse --month argument. 'auto' returns current month YYYY-MM."""
    if month_str == "auto":
        return datetime.now().strftime("%Y-%m")
    return month_str


def ensure_dirs() -> None:
    """Ensure all output directories exist."""
    for d in [SINAPI_DATA_DIR, SINAPI_RAW_SNAPSHOT_DIR, SINAPI_DB_DIR, SINAPI_PARQUET_DIR, SINAPI_KB_DIR, SINAPI_REPORTS_DIR]:
        d.mkdir(parents=True, exist_ok=True)


def sha256_file(path: Path) -> str:
    """Compute SHA256 hash of a file."""
    sha = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            data = f.read(65536)
            if not data:
                break
            sha.update(data)
    return sha.hexdigest()


def parse_month_from_path(path: Path) -> str:
    """Try to extract YYYY-MM from path or use current month."""
    # Look for YYYY-MM pattern in path string
    match = re.search(r"(\d{4})-(\d{2})", str(path))
    if match:
        return f"{match.group(1)}-{match.group(2)}"
    return datetime.now().strftime("%Y-%m")


# ============================= FILE SCANNING =============================

def scan_sinapi_docs(target_month: str) -> Dict[str, Any]:
    """
    Scan all files in sinapi root folder.
    Return: {
        files: [
            {path, filename, size, mtime, sha256, ext, tags, month}
        ],
        errors: [...]
    }
    """
    result = {"files": [], "errors": []}
    
    if not SINAPI_SRC_ROOT.exists():
        result["errors"].append(f"SINAPI source root not found: {SINAPI_SRC_ROOT}")
        return result
    
    supported_exts = {".pdf", ".doc", ".docx", ".xlsx", ".csv", ".txt", ".md", ".json", ".png", ".jpg", ".jpeg"}
    
    log.info(f"Scanning SINAPI docs in {SINAPI_SRC_ROOT}")
    file_count = 0
    
    for fpath in SINAPI_SRC_ROOT.rglob("*"):
        if not fpath.is_file():
            continue
        
        ext = fpath.suffix.lower()
        if ext not in supported_exts:
            continue
        
        try:
            stat = fpath.stat()
            size_bytes = stat.st_size
            mtime_iso = datetime.fromtimestamp(stat.st_mtime).isoformat()
            sha = sha256_file(fpath)
            
            # Infer tags from content
            tags = []
            if ext == ".pdf":
                tags.append("technical_doc")
            elif ext in [".xlsx", ".csv"]:
                tags.append("pricing_data")
            elif ext in [".md"]:
                tags.append("documentation")
            
            rel_path = str(fpath.relative_to(SINAPI_SRC_ROOT))
            
            record = {
                "path": rel_path,
                "filename": fpath.name,
                "size": size_bytes,
                "mtime": mtime_iso,
                "sha256": sha,
                "ext": ext,
                "tags": tags,
                "month": target_month,
            }
            result["files"].append(record)
            file_count += 1
        
        except Exception as e:
            result["errors"].append(f"Error scanning {fpath}: {e}")
    
    log.info(f"Scanned {file_count} files")
    return result


# ============================= PDF EXTRACTION =============================

def extract_pdf_text(pdf_path: Path, chunk_size: int = 500) -> List[Dict[str, Any]]:
    """
    Extract text from PDF and chunk it.
    Return: [
        {id, text, metadata}
    ]
    """
    chunks = []
    
    if not PdfReader:
        return chunks
    
    try:
        with open(pdf_path, "rb") as f:
            reader = PdfReader(f)
            full_text = ""
            for page_num, page in enumerate(reader.pages):
                try:
                    text = page.extract_text() or ""
                    full_text += f"\n--- PAGE {page_num + 1} ---\n{text}"
                except Exception as e:
                    # Skip pages that can't be extracted
                    pass
        
        # Split into chunks
        words = full_text.split()
        chunk_list = []
        current_chunk = []
        current_words = 0
        
        for word in words:
            current_chunk.append(word)
            current_words += len(word) + 1
            
            if current_words >= chunk_size:
                chunk_list.append(" ".join(current_chunk))
                current_chunk = []
                current_words = 0
        
        if current_chunk:
            chunk_list.append(" ".join(current_chunk))
        
        # Create chunk records
        sha = sha256_file(pdf_path)
        for idx, chunk_text in enumerate(chunk_list):
            if chunk_text.strip():
                chunk_id = f"{sha[:16]}_{idx}"
                chunks.append({
                    "id": chunk_id,
                    "text": chunk_text,
                    "metadata": {
                        "source_path": str(pdf_path.relative_to(SINAPI_SRC_ROOT)),
                        "sha256": sha,
                        "chunk_index": idx,
                        "tags": ["technical_doc"],
                    }
                })
    
    except Exception as e:
        log.warning(f"Failed to extract PDF {pdf_path}: {e}")
    
    return chunks


def ingest_kb_docs(scan_result: Dict[str, Any], target_month: str) -> None:
    """
    Save KB JSONL chunks from PDFs.
    """
    pdf_files = [f for f in scan_result["files"] if f["ext"] == ".pdf"]
    
    if not pdf_files:
        log.info("No PDF files to process")
        return
    
    kb_file = SINAPI_KB_DIR / f"sinapi_docs_{target_month}.jsonl"
    chunk_count = 0
    
    with open(kb_file, "w", encoding="utf-8") as out:
        for file_record in pdf_files:
            pdf_path = SINAPI_SRC_ROOT / file_record["path"]
            chunks = extract_pdf_text(pdf_path)
            
            for chunk in chunks:
                out.write(json.dumps(chunk, ensure_ascii=False) + "\n")
                chunk_count += 1
    
    log.info(f"Wrote {chunk_count} chunks to {kb_file.name}")


# ============================= XLSX INGESTION =============================

def find_xlsx_files() -> List[Path]:
    """Find all XLSX files in SINAPI_XLSX_DIR."""
    if not SINAPI_XLSX_DIR.exists():
        log.warning(f"XLSX directory not found: {SINAPI_XLSX_DIR}")
        return []
    
    return list(SINAPI_XLSX_DIR.glob("*.xlsx"))


def detect_column_mapping(df: pd.DataFrame) -> Dict[str, str]:
    """
    Detect column names by heuristic.
    Returns: {logical_name: actual_column}
    """
    cols_lower = {col.lower() for col in df.columns}
    mapping = {}
    
    # Common patterns for SINAPI columns
    patterns = {
        "code": [r"código", r"code", r"c[óo]digo", r"sinapi"],
        "description": [r"descrição", r"description", r"nome", r"name"],
        "unit": [r"unidade", r"unit", r"un"],
        "value": [r"valo?r", r"preço", r"price", r"custo", r"cost"],
        "uf": [r"estado", r"uf", r"state"],
        "month": [r"mês", r"month", r"competência", r"competency"],
    }
    
    for logical, patterns_list in patterns.items():
        for col in df.columns:
            col_lower = col.lower().strip()
            for pat in patterns_list:
                if re.search(pat, col_lower):
                    mapping[logical] = col
                    break
            if logical in mapping:
                break
    
    return mapping


def ingest_xlsx(target_month: str, dry_run: bool = False) -> Dict[str, Any]:
    """
    Ingest SINAPI price sheets from XLSX.
    Returns: {prices_inserted, compositions_inserted, sources_inserted, errors}
    """
    result = {"prices_inserted": 0, "compositions_inserted": 0, "sources_inserted": 0, "errors": []}
    
    if not pd:
        result["errors"].append("pandas not installed")
        return result
    
    xlsx_files = find_xlsx_files()
    if not xlsx_files:
        result["errors"].append(f"No XLSX files found in {SINAPI_XLSX_DIR}")
        return result
    
    log.info(f"Found {len(xlsx_files)} XLSX file(s)")
    
    if dry_run:
        log.info("[DRY-RUN] Skipping database writes")
        return result
    
    # Connect to SQLite
    conn = sqlite3.connect(str(SINAPI_DB_FILE))
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # Create tables (idempotent)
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
        CREATE TABLE IF NOT EXISTS sinapi_compositions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            month TEXT NOT NULL,
            uf TEXT,
            composition_code TEXT NOT NULL,
            component_code TEXT NOT NULL,
            coefficient REAL,
            source_file TEXT,
            inserted_at TEXT DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(month, uf, composition_code, component_code)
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
    
    # Ingest each XLSX
    for xlsx_path in xlsx_files:
        try:
            log.info(f"Reading {xlsx_path.name}")
            
            # Record source
            sha = sha256_file(xlsx_path)
            size = xlsx_path.stat().st_size
            cursor.execute("""
                INSERT OR REPLACE INTO sinapi_sources (month, filename, sha256, size_bytes, source_path)
                VALUES (?, ?, ?, ?, ?)
            """, (target_month, xlsx_path.name, sha, size, str(xlsx_path.relative_to(AURION_DATA_DIR))))
            
            # Read all sheets
            xls = pd.ExcelFile(str(xlsx_path))
            
            for sheet_name in xls.sheet_names:
                try:
                    df = pd.read_excel(xlsx_path, sheet_name=sheet_name)
                    
                    if df.empty:
                        continue
                    
                    # Detect columns
                    col_map = detect_column_mapping(df)
                    log.info(f"  Sheet '{sheet_name}': detected {len(col_map)} columns")
                    
                    # Insert prices
                    if all(k in col_map for k in ["code", "description", "unit", "value"]):
                        for idx, row in df.iterrows():
                            try:
                                code = str(row[col_map["code"]]).strip()
                                desc = str(row[col_map["description"]]).strip() if col_map.get("description") else ""
                                unit = str(row[col_map["unit"]]).strip() if col_map.get("unit") else ""
                                value = float(row[col_map["value"]]) if pd.notna(row[col_map["value"]]) else None
                                uf = str(row[col_map["uf"]]).strip() if col_map.get("uf") else "XX"
                                
                                if code:
                                    cursor.execute("""
                                        INSERT OR REPLACE INTO sinapi_prices
                                        (month, uf, code, description, unit, value, source_file)
                                        VALUES (?, ?, ?, ?, ?, ?, ?)
                                    """, (target_month, uf, code, desc, unit, value, xlsx_path.name))
                                    result["prices_inserted"] += 1
                            
                            except Exception as e:
                                result["errors"].append(f"Row {idx} in {sheet_name}: {e}")
                
                except Exception as e:
                    result["errors"].append(f"Sheet '{sheet_name}': {e}")
        
        except Exception as e:
            result["errors"].append(f"XLSX {xlsx_path.name}: {e}")
    
    conn.commit()
    conn.close()
    
    log.info(f"Ingested {result['prices_inserted']} prices")
    return result


# ============================= PARQUET EXPORT =============================

def export_parquet(target_month: str) -> None:
    """Export SQLite tables to Parquet."""
    if not pd:
        log.warning("pandas not installed, skipping Parquet export")
        return
    
    try:
        conn = sqlite3.connect(str(SINAPI_DB_FILE))
        
        for table in ["sinapi_prices", "sinapi_sources"]:
            try:
                df = pd.read_sql_query(f"SELECT * FROM {table} WHERE month = ?", conn, params=(target_month,))
                if not df.empty:
                    parquet_path = SINAPI_PARQUET_DIR / f"{table}_{target_month}.parquet"
                    df.to_parquet(str(parquet_path), index=False)
                    log.info(f"Exported {len(df)} rows to {parquet_path.name}")
            except Exception as e:
                log.warning(f"Failed to export {table}: {e}")
        
        conn.close()
    except Exception as e:
        log.warning(f"Parquet export error: {e}")


# ============================= REPORTS =============================

def generate_reports(scan_result: Dict[str, Any], ingest_result: Dict[str, Any], target_month: str) -> None:
    """Generate JSON, Markdown, SQL, and sanity check reports."""
    report_dir = SINAPI_REPORTS_DIR / target_month
    report_dir.mkdir(parents=True, exist_ok=True)
    
    # Count files by type
    file_counts = {}
    for f in scan_result["files"]:
        ext = f["ext"]
        file_counts[ext] = file_counts.get(ext, 0) + 1
    
    # Count PDF chunks
    kb_file = SINAPI_KB_DIR / f"sinapi_docs_{target_month}.jsonl"
    chunk_count = 0
    if kb_file.exists():
        with open(kb_file, "r", encoding="utf-8") as f:
            chunk_count = sum(1 for _ in f)
    
    # 1. report.json
    report_json = {
        "timestamp": datetime.now().isoformat(),
        "month": target_month,
        "files": {
            "total": len(scan_result["files"]),
            "by_type": file_counts,
        },
        "knowledge_base": {
            "pdf_chunks": chunk_count,
        },
        "database": {
            "prices_inserted": ingest_result["prices_inserted"],
            "compositions_inserted": ingest_result["compositions_inserted"],
            "sources_inserted": ingest_result["sources_inserted"],
        },
        "errors": {
            "total": len(scan_result["errors"]) + len(ingest_result["errors"]),
            "scan_errors": len(scan_result["errors"]),
            "ingest_errors": len(ingest_result["errors"]),
        }
    }
    
    json_path = report_dir / "report.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(report_json, f, indent=2, ensure_ascii=False)
    log.info(f"Wrote {json_path.name}")
    
    # 2. report.md
    md_lines = [
        f"# SINAPI Ingestion Report - {target_month}",
        f"Generated: {datetime.now().isoformat()}",
        "",
        "## Summary",
        f"- Total files scanned: {len(scan_result['files'])}",
        f"- PDF chunks extracted: {chunk_count}",
        f"- Prices ingested: {ingest_result['prices_inserted']}",
        f"- Errors: {report_json['errors']['total']}",
        "",
        "## Files by Type",
    ]
    
    for ext, count in sorted(file_counts.items()):
        md_lines.append(f"- {ext}: {count}")
    
    if scan_result["errors"]:
        md_lines.extend(["", "## Scan Errors"])
        for err in scan_result["errors"][:10]:  # Limit to first 10
            md_lines.append(f"- {err}")
    
    if ingest_result["errors"]:
        md_lines.extend(["", "## Ingest Errors"])
        for err in ingest_result["errors"][:10]:
            md_lines.append(f"- {err}")
    
    md_path = report_dir / "report.md"
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines))
    log.info(f"Wrote {md_path.name}")
    
    # 3. sample_queries.sql
    sql_lines = [
        "-- SINAPI Sample Queries for Saturno Integration",
        "",
        "-- Top 20 most expensive items",
        "SELECT code, description, unit, value FROM sinapi_prices",
        "  WHERE month = '{}' AND value IS NOT NULL",
        "  ORDER BY value DESC LIMIT 20;",
        "",
        "-- Items by unit type",
        "SELECT unit, COUNT(*) as count FROM sinapi_prices",
        "  WHERE month = '{}' GROUP BY unit ORDER BY count DESC;",
        "",
        "-- Items without unit (data quality check)",
        "SELECT code, description FROM sinapi_prices",
        "  WHERE month = '{}' AND (unit IS NULL OR unit = '');",
        "",
        "-- Search by keyword (e.g., 'parede')",
        "SELECT code, description, unit, value FROM sinapi_prices",
        "  WHERE month = '{}' AND description LIKE '%parede%';",
        "",
        "-- Count by UF",
        "SELECT uf, COUNT(*) as count FROM sinapi_prices",
        "  WHERE month = '{}' GROUP BY uf;",
    ]
    
    sql_path = report_dir / "sample_queries.sql"
    with open(sql_path, "w", encoding="utf-8") as f:
        for line in sql_lines:
            if "{}" in line:
                f.write(line.format(target_month) + "\n")
            else:
                f.write(line + "\n")
    log.info(f"Wrote {sql_path.name}")
    
    # 4. sanity_checks.txt
    sanity_lines = ["SINAPI Sanity Checks", "=" * 40, ""]
    
    try:
        conn = sqlite3.connect(str(SINAPI_DB_FILE))
        cursor = conn.cursor()
        
        # Top 20 by price
        cursor.execute("""
            SELECT code, description, value FROM sinapi_prices
            WHERE month = ? AND value IS NOT NULL
            ORDER BY value DESC LIMIT 20
        """, (target_month,))
        
        sanity_lines.append("Top 20 Most Expensive Items:")
        for code, desc, value in cursor.fetchall():
            sanity_lines.append(f"  {code}: {desc[:40]:40} -> R${value:8.2f}")
        sanity_lines.append("")
        
        # Items without unit
        cursor.execute("""
            SELECT COUNT(*) FROM sinapi_prices
            WHERE month = ? AND (unit IS NULL OR unit = '')
        """, (target_month,))
        
        count_no_unit = cursor.fetchone()[0]
        sanity_lines.append(f"Items without unit: {count_no_unit}")
        sanity_lines.append("")
        
        # Count by UF
        cursor.execute("""
            SELECT uf, COUNT(*) as count FROM sinapi_prices
            WHERE month = ? GROUP BY uf ORDER BY count DESC
        """, (target_month,))
        
        sanity_lines.append("Distribution by UF:")
        for uf, cnt in cursor.fetchall():
            sanity_lines.append(f"  {uf}: {cnt}")
        
        conn.close()
    except Exception as e:
        sanity_lines.append(f"Error running sanity checks: {e}")
    
    sanity_path = report_dir / "sanity_checks.txt"
    with open(sanity_path, "w", encoding="utf-8") as f:
        f.write("\n".join(sanity_lines))
    log.info(f"Wrote {sanity_path.name}")


# ============================= MAIN =============================

def export_csv_from_sqlite(target_month: str) -> None:
    """Export SQLite tables to CSV format."""
    try:
        conn = sqlite3.connect(str(SINAPI_DB_FILE))
        cursor = conn.cursor()
        
        processed_dir = (AURION_DATA_DIR / "saturno" / "sinapi" / "processed" / target_month)
        processed_dir.mkdir(parents=True, exist_ok=True)
        
        # Export prices
        cursor.execute("""
            SELECT code, description, unit, value, uf
            FROM sinapi_prices WHERE month = ?
            ORDER BY code
        """, (target_month,))
        
        csv_path = processed_dir / "precos.csv"
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["code", "description", "unit", "value", "state"])
            for row in cursor.fetchall():
                writer.writerow(row)
        
        log.info(f"Exported prices to {csv_path.name}")
        
        conn.close()
    except Exception as e:
        log.warning(f"CSV export error: {e}")


def generate_sample_dataset(target_month: str = "sample") -> Dict[str, Any]:
    """Generate synthetic sample dataset for testing."""
    log.info(f"Generating synthetic sample dataset")
    
    result = {"prices_inserted": 0}
    
    # Create sample SINAPI database
    conn = sqlite3.connect(str(SINAPI_DB_FILE))
    cursor = conn.cursor()
    
    # Ensure tables exist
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
    
    # Insert sample data
    sample_prices = [
        (target_month, "BR", "001", "Concreto usinado", "m3", 350.0, "sample"),
        (target_month, "BR", "002", "Aço CA50", "kg", 8.5, "sample"),
        (target_month, "BR", "003", "Tijolo cerâmico", "un", 1.2, "sample"),
        (target_month, "BR", "004", "Cimento", "kg", 0.85, "sample"),
        (target_month, "BR", "005", "Areia fina", "m3", 85.0, "sample"),
        (target_month, "BR", "M001", "Pedreiro", "d", 150.0, "sample"),
        (target_month, "BR", "M002", "Carpinteiro", "d", 160.0, "sample"),
        (target_month, "BR", "M003", "Eletricista", "d", 170.0, "sample"),
        (target_month, "BR", "C001", "Parede de alvenaria m2", "m2", None, "sample"),
        (target_month, "BR", "C002", "Laje de concreto m2", "m2", None, "sample"),
    ]
    
    for month, uf, code, desc, unit, value, source in sample_prices:
        cursor.execute("""
            INSERT OR REPLACE INTO sinapi_prices
            (month, uf, code, description, unit, value, source_file)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (month, uf, code, desc, unit, value, source))
        result["prices_inserted"] += 1
    
    cursor.execute("""
        INSERT OR REPLACE INTO sinapi_sources
        (month, filename, sha256, size_bytes, source_path)
        VALUES (?, ?, ?, ?, ?)
    """, (target_month, "sample.xlsx", "sample_hash", 0, "sample"))
    
    conn.commit()
    conn.close()
    
    log.info(f"Inserted {result['prices_inserted']} sample prices")
    return result


def create_latest_pointer(target_month: str) -> None:
    """Create latest.json pointer to current period."""
    latest_dir = AURION_DATA_DIR / "saturno" / "sinapi" / "latest"
    latest_dir.mkdir(parents=True, exist_ok=True)
    
    latest_pointer = {
        "period": target_month,
        "updated_at": datetime.now().isoformat(),
        "paths": {
            "raw": f"raw/{target_month}",
            "processed": f"processed/{target_month}",
            "reports": f"reports/{target_month}",
        },
    }
    
    latest_path = latest_dir / "latest.json"
    with open(latest_path, "w", encoding="utf-8") as f:
        json.dump(latest_pointer, f, indent=2, ensure_ascii=False)
    
    log.info(f"Updated latest pointer: {target_month}")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="SINAPI ingestion tool for Aurion BIM",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python tools/sinapi_ingest.py --month 2026-01
  python tools/sinapi_ingest.py --month auto
  python tools/sinapi_ingest.py --sample
  python tools/sinapi_ingest.py --root "C:/path/to/sinapi" --period 2026-01
  python tools/sinapi_ingest.py --dry-run
        """
    )
    
    parser.add_argument("--month", default=None, help="Target month (YYYY-MM or 'auto')")
    parser.add_argument("--period", default=None, help="Target period (YYYY-MM or 'auto')")
    parser.add_argument("--root", default=None, help="Root SINAPI directory")
    parser.add_argument("--sample", action="store_true", help="Generate synthetic sample dataset")
    parser.add_argument("--dry-run", action="store_true", help="Scan only, don't write DB")
    parser.add_argument("--verbose", action="store_true", help="Verbose logging")
    
    args = parser.parse_args()
    
    if args.verbose:
        global log
        log = setup_logging(verbose=True)
    
    # Resolve period from month or period argument
    period_arg = args.period or args.month or "auto"
    target_month = parse_month_arg(period_arg)
    
    # Override SINAPI_SRC_ROOT if --root provided
    global SINAPI_SRC_ROOT, SINAPI_XLSX_DIR
    if args.root:
        SINAPI_SRC_ROOT = Path(args.root)
        SINAPI_XLSX_DIR = SINAPI_SRC_ROOT / f"SINAPI-{target_month}-formato-xlsx"
    
    log.info(f"Starting SINAPI ingest for period {target_month}")
    
    # Ensure all directories exist
    ensure_dirs()
    log.info(f"Using AURION_DATA_DIR={AURION_DATA_DIR}")
    log.info(f"Using SINAPI_SRC_ROOT={SINAPI_SRC_ROOT}")
    
    # SAMPLE MODE
    if args.sample:
        log.info("[SAMPLE MODE] Generating synthetic dataset")
        ingest_result = generate_sample_dataset(target_month="sample")
        
        if not args.dry_run:
            export_csv_from_sqlite("sample")
            create_latest_pointer("sample")
        
        log.info("[SAMPLE MODE] Sample dataset generated")
        sys.exit(0)
    
    # REAL DATA MODE
    # Phase 1: Scan all docs
    scan_result = scan_sinapi_docs(target_month)
    
    # Phase 2: Extract KB (PDFs)
    if not args.dry_run:
        ingest_kb_docs(scan_result, target_month)
    
    # Phase 3: Ingest XLSX prices
    ingest_result = ingest_xlsx(target_month, dry_run=args.dry_run)
    
    # Phase 4: Export CSV
    if not args.dry_run:
        export_csv_from_sqlite(target_month)
    
    # Phase 5: Export Parquet
    if not args.dry_run:
        export_parquet(target_month)
    
    # Phase 6: Generate reports
    generate_reports(scan_result, ingest_result, target_month)
    
    # Phase 7: Update latest pointer
    if not args.dry_run:
        create_latest_pointer(target_month)
    
    log.info("Ingestion complete")
    
    if ingest_result["errors"]:
        log.warning(f"Completed with {len(ingest_result['errors'])} errors")
        sys.exit(1)
    
    sys.exit(0)


if __name__ == "__main__":
    main()


# ============================= SATURNO INTEGRATION NOTES =============================
#
# How Saturno will consume SINAPI data:
#
# 1. DATABASE QUERIES:
#    Saturno can connect to SINAPI_DB_FILE (SQLite):
#    
#    conn = sqlite3.connect("<AURION_DATA_DIR>/sinapi/db/sinapi.sqlite")
#    cursor = conn.cursor()
#    
#    # Find price by code, UF, month
#    cursor.execute("""
#        SELECT code, description, unit, value
#        FROM sinapi_prices
#        WHERE code = ? AND uf = ? AND month = ?
#    """, ("SINAPI_ABC123", "SP", "2026-01"))
#
# 2. PARQUET READS:
#    Or use pandas for bulk loads:
#    df = pd.read_parquet(
#        "<AURION_DATA_DIR>/sinapi/parquet/sinapi_prices_2026-01.parquet"
#    )
#    df_filtered = df[(df['code'] == 'SINAPI_ABC123') & (df['uf'] == 'SP')]
#
# 3. FALLBACK BEHAVIOR:
#    If Saturno can't find a SINAPI code, it should:
#    - Log a warning
#    - Use CUSTOM_* code instead
#    - Create a "not found" entry in cost estimate report
#
# 4. SCHEMA STABILITY:
#    sinapi_prices table has these columns (stable):
#    - month (TEXT, required)
#    - uf (TEXT, required)
#    - code (TEXT, required)
#    - description (TEXT, optional)
#    - unit (TEXT, optional)
#    - value (REAL, optional)
#    - source_file (TEXT, for audit)
#    - inserted_at (TEXT, timestamp)
#
# 5. MONTHLY UPDATES:
#    Saturno should check month= parameter to get right pricing
#    or use latest month below current date if monthly override not provided.
#
