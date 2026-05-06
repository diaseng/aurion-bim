from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import Any, Dict, List, Optional


_lock = Lock()


def _aurion_data_dir() -> Path:
    return Path(os.getenv("AURION_DATA_DIR", str(Path.cwd() / "aurion_data")))


def _metrics_file() -> Path:
    return _aurion_data_dir() / "demo_metrics.jsonl"


def _ts() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def record_demo_metric(
    flow: str,
    duration_ms: float,
    status: str = "ok",
    context: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    event = {
        "timestamp": _ts(),
        "flow": str(flow or "unknown"),
        "duration_ms": round(float(duration_ms or 0.0), 3),
        "status": str(status or "ok"),
        "context": dict(context or {}),
    }

    path = _metrics_file()
    with _lock:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(event, ensure_ascii=False) + "\n")
    return event


def read_demo_metrics(flow: Optional[str] = None, limit: int = 200) -> List[Dict[str, Any]]:
    path = _metrics_file()
    if not path.exists():
        return []

    try:
        safe_limit = max(1, min(int(limit), 5000))
    except (TypeError, ValueError):
        safe_limit = 200

    items: List[Dict[str, Any]] = []
    target_flow = str(flow or "").strip().lower()

    with _lock:
        for raw_line in path.read_text(encoding="utf-8").splitlines():
            if not raw_line.strip():
                continue
            try:
                item = json.loads(raw_line)
            except json.JSONDecodeError:
                continue
            if target_flow and str(item.get("flow", "")).lower() != target_flow:
                continue
            items.append(item)

    return items[-safe_limit:]


def summarize_demo_metrics(flow: Optional[str] = None, limit: int = 500) -> Dict[str, Any]:
    samples = read_demo_metrics(flow=flow, limit=limit)
    grouped: Dict[str, Dict[str, Any]] = {}

    for sample in samples:
        key = str(sample.get("flow") or "unknown")
        summary = grouped.setdefault(
            key,
            {
                "flow": key,
                "count": 0,
                "avg_duration_ms": 0.0,
                "min_duration_ms": None,
                "max_duration_ms": None,
                "last_status": "unknown",
                "last_timestamp": None,
            },
        )
        duration = float(sample.get("duration_ms") or 0.0)
        summary["count"] += 1
        summary["avg_duration_ms"] += duration
        summary["min_duration_ms"] = (
            duration
            if summary["min_duration_ms"] is None
            else min(float(summary["min_duration_ms"]), duration)
        )
        summary["max_duration_ms"] = (
            duration
            if summary["max_duration_ms"] is None
            else max(float(summary["max_duration_ms"]), duration)
        )
        summary["last_status"] = str(sample.get("status") or "unknown")
        summary["last_timestamp"] = sample.get("timestamp")

    flows: List[Dict[str, Any]] = []
    for summary in grouped.values():
        count = max(1, int(summary["count"]))
        summary["avg_duration_ms"] = round(float(summary["avg_duration_ms"]) / count, 3)
        if summary["min_duration_ms"] is not None:
            summary["min_duration_ms"] = round(float(summary["min_duration_ms"]), 3)
        if summary["max_duration_ms"] is not None:
            summary["max_duration_ms"] = round(float(summary["max_duration_ms"]), 3)
        flows.append(summary)

    flows.sort(key=lambda item: item["flow"])
    return {
        "count": len(samples),
        "flows": flows,
        "ts": _ts(),
        "path": str(_metrics_file()),
    }
