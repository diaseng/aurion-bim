from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List

try:
    from pypdf import PdfReader
except Exception:  # pragma: no cover - optional dependency in SAFE MODE
    PdfReader = None  # type: ignore[assignment]


TEXT_EXTENSIONS = {".txt", ".md"}
PDF_EXTENSIONS = {".pdf"}


def _normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def _extract_text_from_pdf(path: Path, page_limit: int) -> str:
    if PdfReader is None:
        return ""
    try:
        reader = PdfReader(str(path))
    except Exception:
        return ""

    chunks: List[str] = []
    for page in reader.pages[: max(1, page_limit)]:
        try:
            extracted = page.extract_text() or ""
        except Exception:
            extracted = ""
        if extracted:
            chunks.append(extracted)
    return _normalize_text("\n".join(chunks))


def extract_source_text(path: str | Path, *, page_limit: int = 80) -> str:
    source_path = Path(path)
    if not source_path.exists():
        return ""
    suffix = source_path.suffix.lower()
    if suffix in TEXT_EXTENSIONS:
        try:
            return _normalize_text(source_path.read_text(encoding="utf-8", errors="ignore"))
        except Exception:
            return ""
    if suffix in PDF_EXTENSIONS:
        return _extract_text_from_pdf(source_path, page_limit)
    return ""


def summarize_source_text(
    text: str,
    *,
    workflow_patterns: List[str],
    keyword_groups: Dict[str, List[str]],
    max_snippets: int = 6,
) -> Dict[str, Any]:
    normalized_text = _normalize_text(text)
    lowered = normalized_text.lower()
    snippets: List[str] = []

    workflow_hits: List[str] = []
    for pattern in workflow_patterns:
        if re.search(pattern, normalized_text, flags=re.IGNORECASE):
            workflow_hits.append(pattern)
            match = re.search(rf"(.{{0,80}}{pattern}.{{0,120}})", normalized_text, flags=re.IGNORECASE)
            if match:
                snippet = _normalize_text(match.group(1))
                if snippet and snippet not in snippets:
                    snippets.append(snippet)

    keyword_hits: Dict[str, int] = {}
    for key, values in keyword_groups.items():
        total = 0
        for value in values:
            total += lowered.count(value.lower())
        if total > 0:
            keyword_hits[key] = total
            if len(snippets) < max_snippets:
                for value in values:
                    match = re.search(rf"(.{{0,80}}{re.escape(value)}.{{0,120}})", normalized_text, flags=re.IGNORECASE)
                    if match:
                        snippet = _normalize_text(match.group(1))
                        if snippet and snippet not in snippets:
                            snippets.append(snippet)
                            break

    return {
        "text_length": len(normalized_text),
        "workflow_hits": workflow_hits,
        "keyword_hits": keyword_hits,
        "snippets": snippets[:max_snippets],
    }
