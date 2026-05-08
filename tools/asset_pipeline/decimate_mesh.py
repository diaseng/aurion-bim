"""Safe placeholder for Aurion mesh decimation."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a placeholder decimation report.")
    parser.add_argument("--input", required=True, help="Source mesh path.")
    parser.add_argument("--out", required=True, help="Output directory.")
    parser.add_argument("--ratio", type=float, default=0.5, help="Target decimation ratio.")
    args = parser.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    report = {
        "stage": "decimate_mesh",
        "status": "STUB",
        "input": args.input,
        "ratio": args.ratio,
        "notes": "Real decimation requires Blender or a mesh processing backend.",
    }
    (out_dir / "decimation_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Decimation report written to {out_dir / 'decimation_report.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
