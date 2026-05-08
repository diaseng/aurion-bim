"""Safe placeholder for Aurion texture optimization."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a placeholder texture optimization report.")
    parser.add_argument("--input", required=True, help="Texture folder or file.")
    parser.add_argument("--out", required=True, help="Output directory.")
    parser.add_argument("--max-size", type=int, default=1024, help="Maximum texture size.")
    args = parser.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    report = {
        "stage": "optimize_textures",
        "status": "STUB",
        "input": args.input,
        "maxSize": args.max_size,
        "notes": "Real texture optimization requires image tooling in Colab or CI.",
    }
    (out_dir / "texture_optimization_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Texture report written to {out_dir / 'texture_optimization_report.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
