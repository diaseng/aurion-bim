#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
SINAPI Full Ingestion Tool v2
=============================

Ingest all 4 SINAPI XLSX files for composition-based cost calculation:
- insumos_2026-01.xlsx: Budget inputs/materials
- servicos_2026-01.xlsx: Services (labor)
- precos_2026-01.xlsx: Unit prices by state
- composicoes_2026-01.xlsx: Composite cost items with coefficients

Usage:
    python tools/sinapi_ingest_full.py --month 2026-01 [--verbose]
    python tools/sinapi_ingest_full.py --dry-run

Features:
- Auto-detect columns with heuristic matching
- Support JSON mapping overrides
- Use transactions and bulk operations
- Generate detailed reports (JSON + Markdown)
"""

import argparse
import json
import logging
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import time

try:
    import pandas as pd
    import openpyxl
except ImportError:
    pd = None
    openpyxl = None


# ===== CONFIG =====

PROJECT_ROOT = Path(__file__).parent.parent
AURION_DATA_DIR = Path(os.getenv("AURION_DATA_DIR", str(PROJECT_ROOT / "aurion_data")))
SINAPI_SRC_ROOT = PROJECT_ROOT / "sinapi"
SINAPI_XLSX_DIR = SINAPI_SRC_ROOT / "SINAPI-2026-01-formato-xlsx"
SATURNO_DATA_DIR = AURION_DATA_DIR / "saturno"
SATURNO_DB_PATH = SATURNO_DATA_DIR / "saturno.db"
SATURNO_REPORTS_DIR = SATURNO_DATA_DIR / "reports"
SATURNO_MAPPINGS_DIR = PROJECT_ROOT / "apps" / "saturno" / "mappings"

# Import SinapiDBFull
import sys
sys.path.insert(0, str(PROJECT_ROOT / "apps" / "saturno"))
from sinapi_db_full import SinapiDBFull


# ===== LOGGING =====

def setup_logging(verbose: bool = False):
    """Setup logging."""
    level = logging.DEBUG if verbose else logging.INFO
    handler = logging.StreamHandler()
    handler.setLevel(level)
    formatter = logging.Formatter("[SINAPI_FULL] %(levelname)s: %(message)s")
    handler.setFormatter(formatter)
    logger = logging.getLogger("sinapi_ingest_full")
    logger.setLevel(level)
    logger.handlers.clear()
    logger.addHandler(handler)
    return logger


log = setup_logging()


# ===== COLUMN DETECTION =====

def detect_columns(df: pd.DataFrame, file_type: str) -> Dict[str, Optional[str]]:
    """
    Auto-detect column mapping with heuristic matching.
    
    Returns: {"codigo": col_name, "descricao": col_name, ...}
    """
    cols_lower = {col.lower(): col for col in df.columns}
    detected = {}
    
    # Patterns to match for each column type
    patterns = {
        "codigo": [r"cód.*", r"code", r"id", r"item"],
        "descricao": [r"desc.*", r"name", r"descrição", r"description"],
        "unidade": [r"unit", r"un", r"ud", r"undade"],
        "coeficiente": [r"coef.*", r"factor", r"qty"],
        "preco": [r"prec.*", r"price", r"valor", r"cost"],
        "uf": [r"uf", r"state", r"estado"],
        "tipo": [r"tipo", r"type", r"kind"],
    }
    
    for key, pattern_list in patterns.items():
        for pattern in pattern_list:
            for col_lower, col_orig in cols_lower.items():
                if re.search(pattern, col_lower):
                    detected[key] = col_orig
                    break
            if key in detected:
                break
    
    log.debug(f"Detected columns for {file_type}: {detected}")
    return detected


def load_xlsx_mapping() -> Dict[str, Any]:
    """Load JSON mapping override config if it exists."""
    mapping_file = SATURNO_MAPPINGS_DIR / "sinapi_xlsx_mapping.json"
    if not mapping_file.exists():
        return {}
    
    try:
        with open(mapping_file) as f:
            return json.load(f)
    except Exception as e:
        log.warning(f"Could not load mapping file {mapping_file}: {e}")
        return {}


def apply_mapping_overrides(detected: Dict[str, str], file_type: str, overlays: Dict[str, Any]) -> Dict[str, str]:
    """Apply JSON mapping overrides to detected columns."""
    overrides = overlays.get(file_type, {})
    for key, value in overrides.items():
        if value:
            detected[key] = value
    return detected


# ===== INGEST FUNCTIONS =====

def ingest_insumos(month: str, db: SinapiDBFull, mapping_overrides: Dict[str, Any], verbose: bool = False) -> Tuple[int, int, str]:
    """
    Ingest insumos_XXXX.xlsx
    
    Returns: (rows_inserted, rows_updated, errors_str)
    """
    xlsx_file = SINAPI_XLSX_DIR / f"insumos_{month}.xlsx"
    if not xlsx_file.exists():
        msg = f"File not found: {xlsx_file}"
        log.warning(msg)
        return 0, 0, msg
    
    try:
        log.info(f"Reading {xlsx_file.name}")
        df = pd.read_excel(xlsx_file)
        
        # Detect columns
        cols = detect_columns(df, "insumos")
        cols = apply_mapping_overrides(cols, "insumos", mapping_overrides)
        
        col_codigo = cols.get("codigo")
        col_descricao = cols.get("descricao")
        col_unidade = cols.get("unidade")
        col_tipo = cols.get("tipo", "insumo")
        
        if not col_codigo:
            msg = "Cannot detect 'codigo' column in insumos"
            log.error(msg)
            return 0, 0, msg
        
        # Insert rows
        inserted = 0
        for idx, row in df.iterrows():
            code = str(row[col_codigo]).strip() if col_codigo else f"INSUMO_{idx}"
            desc = str(row[col_descricao]).strip() if col_descricao else ""
            unit = str(row[col_unidade]).strip() if col_unidade else "un"
            tipo = str(row[col_tipo]).strip() if col_tipo and col_tipo in df.columns else "insumo"
            
            if code and code.lower() != "nan":
                db.upsert_insumo(month, code, desc, unit, tipo)
                inserted += 1
        
        log.info(f"Ingested {inserted} insumos for {month}")
        return inserted, 0, ""
    
    except Exception as e:
        msg = f"Error ingesting insumos: {e}"
        log.error(msg)
        return 0, 0, str(e)


def ingest_servicos(month: str, db: SinapiDBFull, mapping_overrides: Dict[str, Any], verbose: bool = False) -> Tuple[int, int, str]:
    """
    Ingest servicos_XXXX.xlsx
    
    Returns: (rows_inserted, rows_updated, errors_str)
    """
    xlsx_file = SINAPI_XLSX_DIR / f"servicos_{month}.xlsx"
    if not xlsx_file.exists():
        msg = f"File not found: {xlsx_file}"
        log.warning(msg)
        return 0, 0, msg
    
    try:
        log.info(f"Reading {xlsx_file.name}")
        df = pd.read_excel(xlsx_file)
        
        # Detect columns
        cols = detect_columns(df, "servicos")
        cols = apply_mapping_overrides(cols, "servicos", mapping_overrides)
        
        col_codigo = cols.get("codigo")
        col_descricao = cols.get("descricao")
        col_unidade = cols.get("unidade")
        
        if not col_codigo:
            msg = "Cannot detect 'codigo' column in servicos"
            log.error(msg)
            return 0, 0, msg
        
        # Insert rows
        inserted = 0
        for idx, row in df.iterrows():
            code = str(row[col_codigo]).strip() if col_codigo else f"SERVICO_{idx}"
            desc = str(row[col_descricao]).strip() if col_descricao else ""
            unit = str(row[col_unidade]).strip() if col_unidade else "un"
            
            if code and code.lower() != "nan":
                db.upsert_servico(month, code, desc, unit)
                inserted += 1
        
        log.info(f"Ingested {inserted} servicos for {month}")
        return inserted, 0, ""
    
    except Exception as e:
        msg = f"Error ingesting servicos: {e}"
        log.error(msg)
        return 0, 0, str(e)


def ingest_precos(month: str, db: SinapiDBFull, mapping_overrides: Dict[str, Any], verbose: bool = False) -> Tuple[int, int, str]:
    """
    Ingest precos_XXXX.xlsx (with multi-UF support)
    
    Expects columns: codigo, descricao, unidade, [precos por UF columns]
    or sheets per UF
    
    Returns: (rows_inserted, rows_updated, errors_str)
    """
    xlsx_file = SINAPI_XLSX_DIR / f"precos_{month}.xlsx"
    if not xlsx_file.exists():
        msg = f"File not found: {xlsx_file}"
        log.warning(msg)
        return 0, 0, msg
    
    try:
        log.info(f"Reading {xlsx_file.name}")
        
        # Try reading all sheets
        excel_file = pd.ExcelFile(xlsx_file)
        sheet_names = excel_file.sheet_names
        log.debug(f"Found sheets: {sheet_names}")
        
        # Detect UF columns in main sheet
        main_df = pd.read_excel(xlsx_file, sheet_name=0)
        
        cols = detect_columns(main_df, "precos")
        cols = apply_mapping_overrides(cols, "precos", mapping_overrides)
        
        col_codigo = cols.get("codigo")
        col_descricao = cols.get("descricao")
        col_unidade = cols.get("unidade")
        
        if not col_codigo:
            msg = "Cannot detect 'codigo' column in precos"
            log.error(msg)
            return 0, 0, msg
        
        # Find UF price columns (e.g., "SP", "RJ", "MG", etc.)
        ufs = []
        for col in main_df.columns:
            col_upper = str(col).upper().strip()
            if len(col_upper) == 2 and col_upper.isalpha():
                ufs.append(col_upper)
        
        if not ufs:
            log.warning(f"No UF columns detected in precos. Trying sheet-based UF detection...")
            # Try to detect UF from sheet names
            for sheet in sheet_names:
                if len(sheet.strip()) == 2 and sheet.strip().isalpha():
                    ufs.append(sheet.strip().upper())
        
        log.debug(f"Detected UFs: {ufs}")
        
        # Ingest prices
        precos_list = []
        inserted = 0
        
        if ufs:
            # Column-based prices
            for idx, row in main_df.iterrows():
                code = str(row[col_codigo]).strip() if col_codigo else f"PRECO_{idx}"
                desc = str(row[col_descricao]).strip() if col_descricao else ""
                unit = str(row[col_unidade]).strip() if col_unidade else "un"
                
                if not code or code.lower() == "nan":
                    continue
                
                for uf in ufs:
                    if uf in main_df.columns:
                        try:
                            price = float(row[uf])
                            precos_list.append((month, uf, code, unit, price, xlsx_file.name))
                            inserted += 1
                        except (ValueError, TypeError):
                            pass
        
        else:
            # Sheet-based prices (one sheet per UF)
            for uf in sheet_names:
                if len(uf.strip()) != 2:
                    continue
                
                uf = uf.strip().upper()
                log.debug(f"Reading prices for UF: {uf}")
                
                df_uf = pd.read_excel(xlsx_file, sheet_name=uf)
                cols_uf = detect_columns(df_uf, "precos")
                cols_uf = apply_mapping_overrides(cols_uf, "precos", mapping_overrides)
                
                col_codigo = cols_uf.get("codigo", col_codigo)
                col_unidade = cols_uf.get("unidade", col_unidade)
                col_preco = cols_uf.get("preco")
                
                for idx, row in df_uf.iterrows():
                    code = str(row[col_codigo]).strip() if col_codigo else f"PRECO_{idx}"
                    unit = str(row[col_unidade]).strip() if col_unidade else "un"
                    
                    if not code or code.lower() == "nan":
                        continue
                    
                    # Find price column (usually named "Preço" or similar)
                    price_val = None
                    for pcol in [col_preco, "Preço", "preco", "Price"]:
                        if pcol and pcol in df_uf.columns:
                            try:
                                price_val = float(row[pcol])
                                break
                            except (ValueError, TypeError):
                                pass
                    
                    if price_val is not None:
                        precos_list.append((month, uf, code, unit, price_val, xlsx_file.name))
                        inserted += 1
        
        # Bulk insert
        if precos_list:
            db.bulk_upsert_precos(precos_list)
        
        log.info(f"Ingested {inserted} prices for {month}")
        return inserted, 0, ""
    
    except Exception as e:
        msg = f"Error ingesting precos: {e}"
        log.error(msg)
        return 0, 0, str(e)


def ingest_composicoes(month: str, db: SinapiDBFull, mapping_overrides: Dict[str, Any], verbose: bool = False) -> Tuple[int, int, str]:
    """
    Ingest composicoes_XXXX.xlsx (compositions with coefficients)
    
    Expected columns: codigo, descricao, unidade, [item_code_cols], [coeficiente_cols]
    
    Returns: (compositions_inserted, composition_items_inserted, errors_str)
    """
    xlsx_file = SINAPI_XLSX_DIR / f"composicoes_{month}.xlsx"
    if not xlsx_file.exists():
        msg = f"File not found: {xlsx_file}"
        log.warning(msg)
        return 0, 0, msg
    
    try:
        log.info(f"Reading {xlsx_file.name}")
        df = pd.read_excel(xlsx_file)
        
        # Basic column detection
        cols = detect_columns(df, "composicoes")
        cols = apply_mapping_overrides(cols, "composicoes", mapping_overrides)
        
        col_codigo = cols.get("codigo")
        col_descricao = cols.get("descricao")
        col_unidade = cols.get("unidade")
        
        if not col_codigo:
            msg = "Cannot detect 'codigo' column in composicoes"
            log.error(msg)
            return 0, 0, msg
        
        # Count composition rows and items
        comp_inserted = 0
        items_inserted = 0
        
        for idx, row in df.iterrows():
            comp_code = str(row[col_codigo]).strip() if col_codigo else f"COMP_{idx}"
            comp_desc = str(row[col_descricao]).strip() if col_descricao else ""
            comp_unit = str(row[col_unidade]).strip() if col_unidade else "un"
            
            if not comp_code or comp_code.lower() == "nan":
                continue
            
            # Insert composition
            db.upsert_composicao(month, comp_code, comp_desc, comp_unit)
            comp_inserted += 1
            
            # Parse items from row - look for patterns like "ITEM_X" and "COEF_X"
            # This is a simplification; real format might vary
            for col in df.columns:
                col_lower = str(col).lower()
                
                # Skip already-used columns
                if col in [col_codigo, col_descricao, col_unidade]:
                    continue
                
                # Look for item code patterns
                if "item" in col_lower or "código" in col_lower or "code" in col_lower:
                    item_code = str(row[col]).strip() if pd.notna(row[col]) else None
                    
                    if not item_code or item_code.lower() == "nan":
                        continue
                    
                    # Try to find corresponding coefficient
                    coef = 1.0
                    for coef_col in df.columns:
                        if f"{item_code}" in str(coef_col).lower() and "coef" in str(coef_col).lower():
                            try:
                                coef = float(row[coef_col])
                            except (ValueError, TypeError):
                                pass
                            break
                    
                    # Insert composition item
                    item_result = db.upsert_composition_item(
                        month=month,
                        composition_code=comp_code,
                        item_code=item_code,
                        item_desc=item_code,  # Use code as desc if not available
                        unit="un",
                        coefficient=coef,
                        item_kind="insumo"
                    )
                    
                    if item_result:
                        items_inserted += 1
        
        log.info(f"Ingested {comp_inserted} compositions with {items_inserted} items for {month}")
        return comp_inserted, items_inserted, ""
    
    except Exception as e:
        msg = f"Error ingesting composicoes: {e}"
        log.error(msg)
        return 0, 0, str(e)


# ===== REPORT GENERATION =====

def generate_reports(month: str, db: SinapiDBFull, results: Dict[str, Any]) -> None:
    """Generate JSON and Markdown reports."""
    SATURNO_REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    
    timestamp = datetime.now().isoformat().replace(":", "-").split(".")[0]
    json_file = SATURNO_REPORTS_DIR / f"sinapi_full_ingest_{month}_{timestamp}.json"
    md_file = SATURNO_REPORTS_DIR / f"sinapi_full_ingest_{month}_{timestamp}.md"
    
    # Generate JSON report
    try:
        with open(json_file, "w") as f:
            json.dump(results, f, indent=2, default=str)
        log.info(f"Wrote JSON report: {json_file}")
    except Exception as e:
        log.error(f"Error writing JSON report: {e}")
    
    # Generate Markdown report
    try:
        with open(md_file, "w") as f:
            f.write(f"# SINAPI Ingest Report - {month}\n\n")
            f.write(f"**Date:** {datetime.now().isoformat()}\n\n")
            
            f.write("## Summary\n\n")
            for table, data in results.get("tables", {}).items():
                f.write(f"- **{table}**: {data.get('rows_inserted', 0)} rows\n")
            
            f.write("\n## Details\n\n")
            for table, data in results.get("tables", {}).items():
                f.write(f"### {table}\n\n")
                f.write(f"- Inserted: {data.get('rows_inserted', 0)}\n")
                f.write(f"- Updated: {data.get('rows_updated', 0)}\n")
                f.write(f"- Time: {data.get('ingest_time_ms', 0)}ms\n")
                if data.get("errors"):
                    f.write(f"- Errors: {data['errors']}\n")
                f.write("\n")
            
            if results.get("ufs"):
                f.write(f"## Available UFs\n\n")
                for uf in sorted(results.get("ufs", [])):
                    f.write(f"- {uf}\n")
                f.write("\n")
        
        log.info(f"Wrote Markdown report: {md_file}")
    except Exception as e:
        log.error(f"Error writing Markdown report: {e}")


# ===== MAIN =====

def main():
    """Main ingestion flow."""
    parser = argparse.ArgumentParser(description="SINAPI Full Ingestion Tool")
    parser.add_argument("--month", type=str, default="2026-01", help="Month in YYYY-MM format")
    parser.add_argument("--verbose", action="store_true", help="Verbose logging")
    parser.add_argument("--dry-run", action="store_true", help="Dry run without committing to DB")
    
    args = parser.parse_args()
    month = args.month
    
    if not pd:
        log.error("pandas not installed. Install with: pip install pandas openpyxl")
        return 1
    
    # Setup
    SATURNO_DATA_DIR.mkdir(parents=True, exist_ok=True)
    
    log.info(f"SINAPI Full Ingest for {month}")
    log.debug(f"  Source dir: {SINAPI_XLSX_DIR}")
    log.debug(f"  DB path: {SATURNO_DB_PATH}")
    
    # Load mapping overrides
    mapping_overrides = load_xlsx_mapping()
    log.debug(f"Loaded {len(mapping_overrides)} mapping overrides")
    
    # Initialize DB
    db = SinapiDBFull(str(SATURNO_DB_PATH))
    db.connect()
    
    init_result = db.init_db()
    log.info(f"Database tables initialized: {init_result}")
    
    # Ingest tables
    results = {
        "month": month,
        "timestamp": datetime.now().isoformat(),
        "tables": {},
        "ufs": []
    }
    
    # 1. Insumos
    start = time.time()
    ins, upd, err = ingest_insumos(month, db, mapping_overrides, args.verbose)
    elapsed_ms = int((time.time() - start) * 1000)
    results["tables"]["sinapi_insumos"] = {
        "rows_inserted": ins,
        "rows_updated": upd,
        "ingest_time_ms": elapsed_ms,
        "errors": err,
    }
    db.set_ingest_metadata(month, "sinapi_insumos", ins, upd, elapsed_ms, err)
    
    # 2. Servicos
    start = time.time()
    ins, upd, err = ingest_servicos(month, db, mapping_overrides, args.verbose)
    elapsed_ms = int((time.time() - start) * 1000)
    results["tables"]["sinapi_servicos"] = {
        "rows_inserted": ins,
        "rows_updated": upd,
        "ingest_time_ms": elapsed_ms,
        "errors": err,
    }
    db.set_ingest_metadata(month, "sinapi_servicos", ins, upd, elapsed_ms, err)
    
    # 3. Precos
    start = time.time()
    ins, upd, err = ingest_precos(month, db, mapping_overrides, args.verbose)
    elapsed_ms = int((time.time() - start) * 1000)
    results["tables"]["sinapi_precos"] = {
        "rows_inserted": ins,
        "rows_updated": upd,
        "ingest_time_ms": elapsed_ms,
        "errors": err,
    }
    db.set_ingest_metadata(month, "sinapi_precos", ins, upd, elapsed_ms, err)
    
    # Get available UFs
    ufs = db.list_ufs_for_month(month)
    results["ufs"] = ufs
    
    # 4. Composicoes
    start = time.time()
    ins, upd, err = ingest_composicoes(month, db, mapping_overrides, args.verbose)
    elapsed_ms = int((time.time() - start) * 1000)
    results["tables"]["sinapi_composicoes"] = {
        "rows_inserted": ins,
        "rows_updated": upd,
        "ingest_time_ms": elapsed_ms,
        "errors": err,
    }
    db.set_ingest_metadata(month, "sinapi_composicoes", ins, upd, elapsed_ms, err)
    
    # Commit
    if not args.dry_run:
        db.commit()
        log.info("Changes committed to database")
    else:
        log.info("(DRY RUN - no changes committed)")
    
    db.disconnect()
    
    # Generate reports
    if not args.dry_run:
        generate_reports(month, db, results)
    
    log.info(f"Ingest complete for {month}")
    
    return 0


if __name__ == "__main__":
    exit(main())
