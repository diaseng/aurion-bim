"""Safe placeholder for Aurion proxy generation."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate a placeholder proxy manifest.")
    parser.add_argument("--input", required=True, help="Source asset path.")
    parser.add_argument("--out", required=True, help="Output directory.")
    args = parser.parse_args()

    source = Path(args.input)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "stage": "generate_proxy",
        "status": "STUB",
        "input": str(source),
        "outputs": [],
        "notes": "Real proxy generation requires Blender/Colab heavy runtime.",
    }
    (out_dir / "proxy_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Proxy manifest written to {out_dir / 'proxy_manifest.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
