"""
In-memory runtime metrics for deploy readiness observability.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import os
from threading import Lock
from typing import Any, Dict, List


@dataclass
class RuntimeMetrics:
    request_count: int = 0
    error_count: int = 0
    active_plugins: int = 0
    simulation_runs: int = 0


_lock = Lock()
_metrics = RuntimeMetrics()
_history: List[Dict[str, int | str]] = []


def _safe_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _resolve_history_limit() -> int:
    raw = str(os.getenv("AURION_METRICS_HISTORY_LIMIT", "200")).strip()
    try:
        value = int(raw)
    except ValueError:
        value = 200
    return min(max(value, 10), 5000)


def _timestamp_utc() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _snapshot_locked() -> Dict[str, int]:
    return {
        "request_count": int(_metrics.request_count),
        "error_count": int(_metrics.error_count),
        "active_plugins": int(_metrics.active_plugins),
        "simulation_runs": int(_metrics.simulation_runs),
    }


def _append_history_locked() -> None:
    sample: Dict[str, int | str] = {"timestamp": _timestamp_utc()}
    sample.update(_snapshot_locked())
    _history.append(sample)

    max_samples = _resolve_history_limit()
    if len(_history) > max_samples:
        del _history[: len(_history) - max_samples]


def increment_request(count: int = 1) -> None:
    with _lock:
        _metrics.request_count += max(0, int(count))
        _append_history_locked()


def increment_error(count: int = 1) -> None:
    with _lock:
        _metrics.error_count += max(0, int(count))
        _append_history_locked()


def set_active_plugins(count: int) -> None:
    with _lock:
        _metrics.active_plugins = max(0, int(count))
        _append_history_locked()


def increment_simulation_runs(count: int = 1) -> None:
    with _lock:
        _metrics.simulation_runs += max(0, int(count))
        _append_history_locked()


def get_runtime_metrics() -> Dict[str, int]:
    with _lock:
        return _snapshot_locked()


def get_runtime_metrics_history(limit: int = 100) -> List[Dict[str, int | str]]:
    try:
        safe_limit = max(1, min(int(limit), 1000))
    except (TypeError, ValueError):
        safe_limit = 100
    with _lock:
        if not _history:
            return []
        return [dict(item) for item in _history[-safe_limit:]]


def apply_runtime_metrics_snapshot(
    basic: Dict[str, Any] | None = None,
    history: List[Dict[str, Any]] | None = None,
) -> Dict[str, int]:
    """
    Apply a runtime-metrics snapshot restored from operational backup.
    """
    with _lock:
        basic_payload = basic if isinstance(basic, dict) else {}

        _metrics.request_count = max(0, _safe_int(basic_payload.get("request_count", 0)))
        _metrics.error_count = max(0, _safe_int(basic_payload.get("error_count", 0)))
        _metrics.active_plugins = max(0, _safe_int(basic_payload.get("active_plugins", 0)))
        _metrics.simulation_runs = max(0, _safe_int(basic_payload.get("simulation_runs", 0)))

        _history.clear()
        source_history = history if isinstance(history, list) else []
        for raw_item in source_history:
            if not isinstance(raw_item, dict):
                continue
            sample: Dict[str, int | str] = {
                "timestamp": str(raw_item.get("timestamp") or _timestamp_utc()),
                "request_count": max(0, _safe_int(raw_item.get("request_count", 0))),
                "error_count": max(0, _safe_int(raw_item.get("error_count", 0))),
                "active_plugins": max(0, _safe_int(raw_item.get("active_plugins", 0))),
                "simulation_runs": max(0, _safe_int(raw_item.get("simulation_runs", 0))),
            }
            _history.append(sample)

        max_samples = _resolve_history_limit()
        if len(_history) > max_samples:
            del _history[: len(_history) - max_samples]

        return {"history_count": len(_history)}


def cleanup_runtime_metrics_history(limit: int | None = None) -> Dict[str, int]:
    """
    Keep runtime metrics history within deterministic retention limits.
    """
    with _lock:
        before = len(_history)
        if limit is None:
            target = _resolve_history_limit()
        else:
            target = max(1, min(_safe_int(limit, 200), 5000))

        if len(_history) > target:
            del _history[: len(_history) - target]

        return {"before": before, "after": len(_history)}


def reset_runtime_metrics() -> None:
    with _lock:
        _metrics.request_count = 0
        _metrics.error_count = 0
        _metrics.active_plugins = 0
        _metrics.simulation_runs = 0
        _history.clear()
