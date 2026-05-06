from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    from tools.blender.catalog_asset_job import run_catalog_asset_job
except ImportError:
    from catalog_asset_job import run_catalog_asset_job


def _load_batch(path: Path) -> List[Dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, list):
        items = payload
    elif isinstance(payload, dict) and isinstance(payload.get("items"), list):
        items = payload["items"]
    else:
        raise ValueError("Batch payload must be a list or an object with an 'items' array")
    return [item for item in items if isinstance(item, dict)]


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run multiple unified catalog asset jobs in SAFE MODE.")
    parser.add_argument("batch_json", help="Path to the batch JSON file")
    parser.add_argument("--no-blender", action="store_true", help="Skip Blender execution and use safe fallback generation")
    args = parser.parse_args(list(argv) if argv is not None else None)

    results = [
        run_catalog_asset_job(spec, allow_blender=not args.no_blender)
        for spec in _load_batch(Path(args.batch_json))
    ]
    print(json.dumps({"count": len(results), "items": results}, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
