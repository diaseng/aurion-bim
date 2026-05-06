\
from __future__ import annotations
import argparse, json
from pathlib import Path
from datetime import datetime

# Dependências esperadas no env aurion-intel:
# pandas, openpyxl, numpy

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True, help="Root do repo aurion_bim")
    ap.add_argument("--month", required=True, help="YYYY-MM (ex: 2026-01)")
    ap.add_argument("--sinapi-in", default="", help="Opcional: caminho para pasta de entrada (override)")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    month = args.month.strip()

    sinapi_month = root / "engines" / "saturno" / "sinapi" / "monthly" / month
    processed = root / "engines" / "saturno" / "sinapi" / "processed" / month
    reports = root / "out" / "saturno" / month
    processed.mkdir(parents=True, exist_ok=True)
    reports.mkdir(parents=True, exist_ok=True)

    if args.sinapi_in:
        sinapi_month = Path(args.sinapi_in).resolve()

    # Aqui é propositalmente “só o esqueleto”:
    # você vai apontar para os XLSX reais e implementar os extractors por aba/layout.
    report = {
        "ts": datetime.now().isoformat(),
        "month": month,
        "sinapi_in": str(sinapi_month),
        "processed_out": str(processed),
        "status": "stub",
        "notes": [
            "Implementar extractors de XLSX (openpyxl/pandas) por layout SINAPI.",
            "Gerar SQLite + JSON-safe exports.",
            "Versionar por mês e registrar contagens.",
        ],
    }

    (reports / "etl_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("OK:", reports / "etl_report.json")

if __name__ == "__main__":
    main()
