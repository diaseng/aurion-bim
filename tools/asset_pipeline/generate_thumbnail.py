"""Safe placeholder for Aurion asset thumbnail generation."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a placeholder thumbnail report.")
    parser.add_argument("--input", required=True, help="Asset path.")
    parser.add_argument("--out", required=True, help="Output directory.")
    args = parser.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    report = {
        "stage": "generate_thumbnail",
        "status": "STUB",
        "input": args.input,
        "outputs": [],
        "notes": "Real thumbnail generation requires Blender headless.",
    }
    (out_dir / "thumbnail_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Thumbnail report written to {out_dir / 'thumbnail_report.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
