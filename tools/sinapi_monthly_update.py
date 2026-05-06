#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SINAPI Monthly Update Diff Tool
================================

Compares two consecutive SINAPI months and generates:
- Price increases/decreases
- New items
- Removed items  
- % change analysis by category
- Diff report in JSON + Markdown

Usage:
    python tools/sinapi_monthly_update.py --prev 2025-12 --curr 2026-01 --uf SP
    python tools/sinapi_monthly_update.py --prev 2025-12 --curr 2026-01  # All UFs
"""

import sqlite3
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime
import os
import sys
import argparse

# CONFIG
PROJECT_ROOT = Path(__file__).parent.parent
AURION_DATA_DIR = Path(os.getenv("AURION_DATA_DIR", str(PROJECT_ROOT / "aurion_data")))
SINAPI_DB_PATH = AURION_DATA_DIR / "sinapi" / "db" / "sinapi.sqlite"
SINAPI_REPORTS_DIR = AURION_DATA_DIR / "sinapi" / "reports"


class DiffAnalyzer:
    """Compare two SINAPI months and generate diff report."""
    
    def __init__(self, db_path: str | Path):
        self.db_path = str(db_path)
        self.diff_report: Dict[str, Any] = {}
    
    def analyze(
        self,
        prev_month: str,
        curr_month: str,
        uf: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Analyze differences between two months.
        
        Returns:
        {
            "prev_month": str,
            "curr_month": str,
            "uf": str or "*" (all),
            "timestamp": ISO,
            "summary": {
                "prev_count": int,
                "curr_count": int,
                "new_items": int,
                "removed_items": int,
                "modified_items": int,
                "unchanged_items": int,
            },
            "top_increases": [...],
            "top_decreases": [...],
            "new_items": [...],
            "removed_items": [...],
            "notes": [...]
        }
        """
        report = {
            "prev_month": prev_month,
            "curr_month": curr_month,
            "uf": uf or "*",
            "timestamp": datetime.now().isoformat(),
            "summary": {},
            "top_increases": [],
            "top_decreases": [],
            "new_items": [],
            "removed_items": [],
            "notes": []
        }
        
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # Get previous month data
            if uf:
                cursor.execute(
                    "SELECT item_code, description, unit, price, item_type "
                    "FROM sinapi_prices WHERE month = ? AND uf = ? ORDER BY item_code",
                    (prev_month, uf)
                )
            else:
                cursor.execute(
                    "SELECT item_code, description, unit, price, item_type "
                    "FROM sinapi_prices WHERE month = ? ORDER BY item_code",
                    (prev_month,)
                )
            prev_rows = {row['item_code']: dict(row) for row in cursor.fetchall()}
            
            # Get current month data
            if uf:
                cursor.execute(
                    "SELECT item_code, description, unit, price, item_type "
                    "FROM sinapi_prices WHERE month = ? AND uf = ? ORDER BY item_code",
                    (curr_month, uf)
                )
            else:
                cursor.execute(
                    "SELECT item_code, description, unit, price, item_type "
                    "FROM sinapi_prices WHERE month = ? ORDER BY item_code",
                    (curr_month,)
                )
            curr_rows = {row['item_code']: dict(row) for row in cursor.fetchall()}
            
            conn.close()
            
            # Analysis
            prev_codes = set(prev_rows.keys())
            curr_codes = set(curr_rows.keys())
            
            new_codes = curr_codes - prev_codes
            removed_codes = prev_codes - curr_codes
            common_codes = prev_codes & curr_codes
            
            # Categorize changes
            modified_codes = []
            price_changes = []
            
            for code in common_codes:
                prev_item = prev_rows[code]
                curr_item = curr_rows[code]
                if abs(prev_item['price'] - curr_item['price']) > 0.01:
                    modified_codes.append(code)
                    pct_change = ((curr_item['price'] - prev_item['price']) / prev_item['price'] * 100) if prev_item['price'] > 0 else 0
                    price_changes.append({
                        'code': code,
                        'description': curr_item['description'],
                        'prev_price': round(prev_item['price'], 2),
                        'curr_price': round(curr_item['price'], 2),
                        'absolute_change': round(curr_item['price'] - prev_item['price'], 2),
                        'percent_change': round(pct_change, 2),
                        'type': curr_item['item_type']
                    })
            
            # Sort by absolute price change
            price_changes.sort(key=lambda x: abs(x['absolute_change']), reverse=True)
            
            # Top increases and decreases
            increases = [x for x in price_changes if x['absolute_change'] > 0]
            decreases = [x for x in price_changes if x['absolute_change'] < 0]
            
            report['summary'] = {
                'prev_count': len(prev_rows),
                'curr_count': len(curr_rows),
                'new_items': len(new_codes),
                'removed_items': len(removed_codes),
                'modified_items': len(modified_codes),
                'unchanged_items': len(common_codes) - len(modified_codes),
            }
            
            report['top_increases'] = increases[:10]
            report['top_decreases'] = sorted(decreases, key=lambda x: x['absolute_change'])[:10]
            
            # New items (top 10 by code)
            new_items = []
            for code in sorted(new_codes)[:10]:
                item = curr_rows[code]
                new_items.append({
                    'code': code,
                    'description': item['description'],
                    'unit': item['unit'],
                    'price': round(item['price'], 2),
                    'type': item['item_type']
                })
            report['new_items'] = new_items
            
            # Removed items (top 10 by code)
            removed_items = []
            for code in sorted(removed_codes)[:10]:
                item = prev_rows[code]
                removed_items.append({
                    'code': code,
                    'description': item['description'],
                    'unit': item['unit'],
                    'price': round(item['price'], 2),
                    'type': item['item_type']
                })
            report['removed_items'] = removed_items
            
            # Add notes
            if len(new_codes) > 10:
                report['notes'].append(f"... and {len(new_codes) - 10} more new items")
            if len(removed_codes) > 10:
                report['notes'].append(f"... and {len(removed_codes) - 10} more removed items")
            
            if report['summary']['curr_count'] > 0:
                avg_increase = sum(1 for x in price_changes if x['absolute_change'] > 0) / len(price_changes) * 100 if price_changes else 0
                report['notes'].append(f"Price changes detected in {len(modified_codes)} items ({len(increases)} increases, {len(decreases)} decreases)")
            
        except Exception as e:
            report['notes'].append(f"Error: {e}")
        
        self.diff_report = report
        return report
    
    def save_json(self, output_path: str | Path) -> None:
        """Save report as JSON."""
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w') as f:
            json.dump(self.diff_report, f, indent=2, ensure_ascii=False)
    
    def save_markdown(self, output_path: str | Path) -> None:
        """Save report as Markdown."""
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        
        r = self.diff_report
        lines = [
            f"# SINAPI Monthly Diff Report",
            f"",
            f"**Period:** {r['prev_month']} → {r['curr_month']}",
            f"**Region:** {r['uf']}",
            f"**Generated:** {r['timestamp']}",
            f"",
            f"## Summary",
            f"",
            f"| Metric | Value |",
            f"|--------|-------|",
            f"| Previous Month Items | {r['summary']['prev_count']} |",
            f"| Current Month Items | {r['summary']['curr_count']} |",
            f"| New Items | {r['summary']['new_items']} |",
            f"| Removed Items | {r['summary']['removed_items']} |",
            f"| Modified Items | {r['summary']['modified_items']} |",
            f"| Unchanged Items | {r['summary']['unchanged_items']} |",
            f"",
        ]
        
        if r['top_increases']:
            lines.append(f"## Top 10 Price Increases")
            lines.append(f"")
            for item in r['top_increases'][:10]:
                lines.append(
                    f"- **{item['code']}** ({item['type']}): {item['prev_price']:.2f} → {item['curr_price']:.2f} "
                    f"(+{item['absolute_change']:.2f}, +{item['percent_change']:.1f}%)"
                )
                lines.append(f"  - {item['description']}")
            lines.append(f"")
        
        if r['top_decreases']:
            lines.append(f"## Top 10 Price Decreases")
            lines.append(f"")
            for item in r['top_decreases'][:10]:
                lines.append(
                    f"- **{item['code']}** ({item['type']}): {item['prev_price']:.2f} → {item['curr_price']:.2f} "
                    f"({item['absolute_change']:.2f}, {item['percent_change']:.1f}%)"
                )
                lines.append(f"  - {item['description']}")
            lines.append(f"")
        
        if r['new_items']:
            lines.append(f"## New Items (Sample)")
            lines.append(f"")
            for item in r['new_items'][:10]:
                lines.append(f"- **{item['code']}** ({item['type']}): {item['price']:.2f} {item['unit']}")
                lines.append(f"  - {item['description']}")
            lines.append(f"")
        
        if r['removed_items']:
            lines.append(f"## Removed Items (Sample)")
            lines.append(f"")
            for item in r['removed_items'][:10]:
                lines.append(f"- **{item['code']}** ({item['type']}): {item['price']:.2f} {item['unit']}")
                lines.append(f"  - {item['description']}")
            lines.append(f"")
        
        if r['notes']:
            lines.append(f"## Notes")
            lines.append(f"")
            for note in r['notes']:
                lines.append(f"- {note}")
            lines.append(f"")
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="SINAPI Monthly Diff Analyzer"
    )
    parser.add_argument('--prev', required=True, help='Previous month (YYYY-MM)')
    parser.add_argument('--curr', required=True, help='Current month (YYYY-MM)')
    parser.add_argument('--uf', default=None, help='State code (optional; all regions if not provided)')
    
    args = parser.parse_args()
    
    if not SINAPI_DB_PATH.exists():
        print(f"ERROR: Database not found: {SINAPI_DB_PATH}")
        print(f"  Run: python tools/sinapi_ingest.py --month {args.prev} --month {args.curr}")
        sys.exit(1)
    
    print(f"[SINAPI] Analyzing months: {args.prev} → {args.curr} (UF: {args.uf or 'all'})")
    
    analyzer = DiffAnalyzer(str(SINAPI_DB_PATH))
    report = analyzer.analyze(args.prev, args.curr, args.uf)
    
    # Save reports
    SINAPI_REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    
    uf_suffix = f"_{args.uf}" if args.uf else "_all"
    json_path = SINAPI_REPORTS_DIR / f"diff_{args.prev}_to_{args.curr}{uf_suffix}.json"
    md_path = SINAPI_REPORTS_DIR / f"diff_{args.prev}_to_{args.curr}{uf_suffix}.md"
    
    analyzer.save_json(json_path)
    analyzer.save_markdown(md_path)
    
    print(f"[SINAPI] ✓ Report saved:")
    print(f"  JSON: {json_path}")
    print(f"  MD:   {md_path}")
    print(f"")
    print(f"Summary:")
    for key, val in report['summary'].items():
        print(f"  {key}: {val}")


if __name__ == "__main__":
    main()
