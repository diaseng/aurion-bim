from __future__ import annotations

from collections import defaultdict
from typing import Any, Dict, Iterable, List

from apps.engines.common import safe_number, safe_text


SEVERITY_RANK = {
    "low": 1,
    "medium": 2,
    "high": 3,
}

RULE_SEVERITY_TO_ISSUE = {
    "info": "low",
    "warn": "medium",
    "warning": "medium",
    "error": "high",
}


def _normalize_severity(severity: str) -> str:
    s = (severity or "").strip().lower()
    if s == "warn":
        return "warning"
    return s


def issue(
    *,
    issue_id: str,
    discipline: str,
    group: str,
    label: str,
    severity: str,
    message: str,
    element_ids: Iterable[str],
    badge: str | None = None,
    metrics: Dict[str, Any] | None = None,
    knowledge_refs: Iterable[str] | None = None,
    next_actions: Iterable[str] | None = None,
) -> Dict[str, Any]:
    normalized_severity = safe_text(severity, "medium").lower()
    status = "error" if normalized_severity == "high" else "warning"
    return {
        "issue_id": safe_text(issue_id),
        "discipline": safe_text(discipline),
        "group": safe_text(group),
        "label": safe_text(label),
        "severity": normalized_severity,
        "status": status,
        "badge": safe_text(badge, safe_text(group, "warning")),
        "message": safe_text(message),
        "element_ids": [safe_text(item) for item in element_ids if safe_text(item)],
        "metrics": dict(metrics or {}),
        "knowledge_refs": [safe_text(item) for item in (knowledge_refs or []) if safe_text(item)],
        "next_actions": [safe_text(item) for item in (next_actions or []) if safe_text(item)],
    }


def rule_result(
    *,
    rule_id: str,
    severity: str,
    message: str,
    affected_elements: Iterable[str],
    recommendation: str,
    standard: str,
) -> Dict[str, Any]:
    normalized = _normalize_severity(safe_text(severity, "warning"))
    return {
        "rule_id": safe_text(rule_id),
        "severity": normalized,
        "message": safe_text(message),
        "affected_elements": [safe_text(item) for item in affected_elements if safe_text(item)],
        "recommendation": safe_text(recommendation),
        "standard": safe_text(standard),
    }


def rule_result_to_issue(
    rule: Dict[str, Any],
    *,
    discipline: str,
    group: str,
    label: str,
    badge: str,
) -> Dict[str, Any]:
    severity = RULE_SEVERITY_TO_ISSUE.get(safe_text(rule.get("severity"), "warn").lower(), "medium")
    recommendation = safe_text(rule.get("recommendation"))
    standard = safe_text(rule.get("standard"))
    next_actions = [recommendation] if recommendation else []
    knowledge_refs = [standard] if standard else []
    return issue(
        issue_id=safe_text(rule.get("rule_id")),
        discipline=discipline,
        group=group,
        label=label,
        severity=severity,
        badge=badge,
        message=safe_text(rule.get("message")),
        element_ids=rule.get("affected_elements") or [],
        knowledge_refs=knowledge_refs,
        next_actions=next_actions,
        metrics={
            "standard": standard,
            "rule_severity": safe_text(rule.get("severity"), "warn").lower(),
        },
    )


def severity_counts(issues: Iterable[Dict[str, Any]]) -> Dict[str, int]:
    counts = {"low": 0, "medium": 0, "high": 0}
    for current in issues:
        severity = safe_text(current.get("severity"), "medium").lower()
        if severity in counts:
            counts[severity] += 1
    return counts


def build_issue_groups(issues: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    grouped: Dict[str, Dict[str, Any]] = {}
    for current in issues:
        key = safe_text(current.get("group"))
        if not key:
            continue
        existing = grouped.get(key)
        if existing is None:
            grouped[key] = {
                "group": key,
                "label": safe_text(current.get("label"), key),
                "discipline": safe_text(current.get("discipline")),
                "severity": safe_text(current.get("severity"), "medium"),
                "status": safe_text(current.get("status"), "warning"),
                "count": 1,
                "issue_ids": [safe_text(current.get("issue_id"))],
                "element_ids": list(dict.fromkeys(current.get("element_ids") or [])),
                "messages": [safe_text(current.get("message"))],
                "knowledge_refs": list(dict.fromkeys(current.get("knowledge_refs") or [])),
                "next_actions": list(dict.fromkeys(current.get("next_actions") or [])),
            }
            continue

        existing["count"] += 1
        existing["issue_ids"].append(safe_text(current.get("issue_id")))
        existing["messages"].append(safe_text(current.get("message")))
        existing["element_ids"] = list(
            dict.fromkeys([*existing.get("element_ids", []), *(current.get("element_ids") or [])])
        )
        existing["knowledge_refs"] = list(
            dict.fromkeys([*existing.get("knowledge_refs", []), *(current.get("knowledge_refs") or [])])
        )
        existing["next_actions"] = list(
            dict.fromkeys([*existing.get("next_actions", []), *(current.get("next_actions") or [])])
        )
        existing_severity = safe_text(existing.get("severity"), "medium")
        current_severity = safe_text(current.get("severity"), "medium")
        if SEVERITY_RANK.get(current_severity, 0) > SEVERITY_RANK.get(existing_severity, 0):
            existing["severity"] = current_severity
            existing["status"] = safe_text(current.get("status"), existing.get("status"))

    return sorted(
        grouped.values(),
        key=lambda current: (
            -SEVERITY_RANK.get(safe_text(current.get("severity"), "medium"), 0),
            safe_text(current.get("group")),
        ),
    )


def build_highlights(issues: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    by_element: Dict[str, Dict[str, Any]] = {}
    for current in issues:
        for element_id in current.get("element_ids") or []:
            normalized_element_id = safe_text(element_id)
            if not normalized_element_id:
                continue
            existing = by_element.get(normalized_element_id)
            candidate = {
                "element_id": normalized_element_id,
                "status": safe_text(current.get("status"), "warning"),
                "badge": safe_text(current.get("badge"), safe_text(current.get("group"), "warning")),
                "message": safe_text(current.get("message")),
                "discipline": safe_text(current.get("discipline")),
                "severity": safe_text(current.get("severity"), "medium"),
            }
            if existing is None:
                by_element[normalized_element_id] = candidate
                continue
            if SEVERITY_RANK.get(candidate["severity"], 0) > SEVERITY_RANK.get(existing.get("severity", "medium"), 0):
                by_element[normalized_element_id] = candidate

    return sorted(by_element.values(), key=lambda current: (current["element_id"], current["badge"]))


def summarize_warnings(issues: Iterable[Dict[str, Any]]) -> List[str]:
    messages: List[str] = []
    seen = set()
    for current in issues:
        message = safe_text(current.get("message"))
        if message and message not in seen:
            seen.add(message)
            messages.append(message)
    return messages


def average_metric(values: Iterable[Any]) -> float:
    numbers = [safe_number(item, 0.0) for item in values]
    if not numbers:
        return 0.0
    return sum(numbers) / len(numbers)


def by_group(issues: Iterable[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    grouped: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for current in issues:
        grouped[safe_text(current.get("group"))].append(current)
    return dict(grouped)
