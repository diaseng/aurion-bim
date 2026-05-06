from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from pydantic import BaseModel, Field

from aurion_core.paths import ensure_dirs

from .project_model import get_project, project_manager, utc_now_iso
from .revision_discipline_storage import collect_revision_discipline_element_ids
from .revisions import get_latest_revision, get_revision_dir


class ReviewCommentState(BaseModel):
    comment_id: str
    project_id: str
    revision_id: str
    discipline: str
    element_id: Optional[str] = None
    author: str
    author_name: Optional[str] = None
    assigned_to: Optional[str] = None
    reviewer: Optional[str] = None
    message: str
    status: str = "open"
    created_at: str
    updated_at: str
    resolved_at: Optional[str] = None
    resolution_note: Optional[str] = None


class ReviewDecisionState(BaseModel):
    action: str
    reviewer: str
    reviewer_name: Optional[str] = None
    message: Optional[str] = None
    created_at: str


class RevisionReviewState(BaseModel):
    review_id: str
    project_id: str
    revision_id: str
    discipline: str
    status: str = "pending"
    assigned_to: Optional[str] = None
    reviewer: Optional[str] = None
    created_at: str
    updated_at: str
    comments: Dict[str, ReviewCommentState] = Field(default_factory=dict)
    decisions: List[ReviewDecisionState] = Field(default_factory=list)


class ProjectReviewState(BaseModel):
    project_id: str
    updated_at: str
    reviews: Dict[str, RevisionReviewState] = Field(default_factory=dict)


for _model in (
    ReviewCommentState,
    ReviewDecisionState,
    RevisionReviewState,
    ProjectReviewState,
):
    _model.model_rebuild()


def _reviews_dir(project_id: str) -> Path:
    root = project_manager.get_project_dir(project_id) / "reviews"
    ensure_dirs(root)
    return root


def _state_path(project_id: str) -> Path:
    return _reviews_dir(project_id) / "reviews.json"


def _review_id(revision_id: str, discipline: Optional[str]) -> str:
    normalized_discipline = str(discipline or "all").strip() or "all"
    return f"{revision_id}:{normalized_discipline}"


def _empty_state(project_id: str) -> ProjectReviewState:
    return ProjectReviewState(
        project_id=str(project_id or "").strip(),
        updated_at=utc_now_iso(),
    )


def _ensure_project_exists(project_id: str) -> None:
    if not get_project(project_id):
        raise ValueError(f"Project {project_id} not found")


def _resolve_revision_id(project_id: str, revision_id: Optional[str]) -> str:
    _ensure_project_exists(project_id)
    normalized_revision_id = str(revision_id or "").strip()
    if normalized_revision_id:
        revision_dir = get_revision_dir(project_id, normalized_revision_id)
        if revision_dir.exists():
            return normalized_revision_id
        raise ValueError(f"Revision {normalized_revision_id} not found for project {project_id}")

    latest = get_latest_revision(project_id)
    if latest:
        return latest.revision_id
    raise ValueError(f"No revisions found for project {project_id}")


def load_review_state(project_id: str) -> ProjectReviewState:
    _ensure_project_exists(project_id)
    path = _state_path(project_id)
    if not path.exists():
        return _empty_state(project_id)

    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        return ProjectReviewState(**payload)
    except Exception:
        return _empty_state(project_id)


def save_review_state(state: ProjectReviewState) -> ProjectReviewState:
    state.updated_at = utc_now_iso()
    path = _state_path(state.project_id)
    path.write_text(state.model_dump_json(indent=2), encoding="utf-8")
    return state


def _revision_element_ids(project_id: str, revision_id: str) -> set[str]:
    central_model_path = get_revision_dir(project_id, revision_id) / "central_model.json"
    if not central_model_path.exists():
        return collect_revision_discipline_element_ids(project_id, revision_id)

    try:
        payload = json.loads(central_model_path.read_text(encoding="utf-8"))
    except Exception:
        return collect_revision_discipline_element_ids(project_id, revision_id)

    raw_elements = payload.get("elements")
    if not isinstance(raw_elements, list):
        return collect_revision_discipline_element_ids(project_id, revision_id)
    return {
        str(element.get("id"))
        for element in raw_elements
        if isinstance(element, dict) and str(element.get("id") or "").strip()
    } | collect_revision_discipline_element_ids(project_id, revision_id)


def _serialize_comment(comment: ReviewCommentState, valid_element_ids: set[str]) -> Dict[str, Any]:
    payload = comment.model_dump()
    element_id = str(comment.element_id or "").strip()
    payload["highlightable"] = bool(element_id and element_id in valid_element_ids)
    return payload


def _serialize_review(review: RevisionReviewState, valid_element_ids: set[str]) -> Dict[str, Any]:
    comments = sorted(
        (_serialize_comment(comment, valid_element_ids) for comment in review.comments.values()),
        key=lambda item: str(item.get("updated_at") or item.get("created_at") or ""),
        reverse=True,
    )
    highlighted_element_ids = sorted(
        {
            str(comment.get("element_id"))
            for comment in comments
            if comment.get("highlightable") and comment.get("element_id")
        }
    )
    open_comment_count = sum(1 for comment in comments if str(comment.get("status") or "") != "resolved")
    resolved_comment_count = len(comments) - open_comment_count
    latest_decision = review.decisions[-1].model_dump() if review.decisions else None

    payload = review.model_dump()
    payload["comments"] = comments
    payload["comment_count"] = len(comments)
    payload["open_comment_count"] = open_comment_count
    payload["resolved_comment_count"] = resolved_comment_count
    payload["highlighted_element_ids"] = highlighted_element_ids
    payload["latest_decision"] = latest_decision
    return payload


def get_review_summary(project_id: str) -> Dict[str, Any]:
    state = load_review_state(project_id)
    latest = get_latest_revision(project_id)

    revision_cache: Dict[str, set[str]] = {}
    reviews = []
    status_counts = {"pending": 0, "approved": 0, "changes_requested": 0}
    total_comments = 0
    total_open_comments = 0

    ordered_reviews = sorted(
        state.reviews.values(),
        key=lambda item: str(item.updated_at or item.created_at),
        reverse=True,
    )

    for review in ordered_reviews:
        valid_element_ids = revision_cache.setdefault(
            review.revision_id,
            _revision_element_ids(project_id, review.revision_id),
        )
        serialized = _serialize_review(review, valid_element_ids)
        reviews.append(serialized)
        status = str(review.status or "pending")
        status_counts[status] = status_counts.get(status, 0) + 1
        total_comments += int(serialized["comment_count"])
        total_open_comments += int(serialized["open_comment_count"])

    return {
        "project_id": project_id,
        "updated_at": state.updated_at,
        "latest_revision_id": latest.revision_id if latest else None,
        "review_count": len(reviews),
        "comment_count": total_comments,
        "open_comment_count": total_open_comments,
        "status_counts": status_counts,
        "reviews": reviews,
    }


def _ensure_review(
    state: ProjectReviewState,
    *,
    project_id: str,
    revision_id: str,
    discipline: Optional[str],
) -> RevisionReviewState:
    normalized_discipline = str(discipline or "all").strip() or "all"
    review_id = _review_id(revision_id, normalized_discipline)
    existing = state.reviews.get(review_id)
    if existing:
        return existing

    now = utc_now_iso()
    state.reviews[review_id] = RevisionReviewState(
        review_id=review_id,
        project_id=project_id,
        revision_id=revision_id,
        discipline=normalized_discipline,
        created_at=now,
        updated_at=now,
    )
    return state.reviews[review_id]


def _comment_or_raise(review: RevisionReviewState, comment_id: str) -> ReviewCommentState:
    comment = review.comments.get(comment_id)
    if not comment:
        raise ValueError(f"Comment {comment_id} not found in review {review.review_id}")
    return comment


def create_or_update_review_comment(
    project_id: str,
    *,
    revision_id: Optional[str],
    discipline: Optional[str],
    author: str,
    message: Optional[str] = None,
    author_name: Optional[str] = None,
    element_id: Optional[str] = None,
    assigned_to: Optional[str] = None,
    reviewer: Optional[str] = None,
    status: Optional[str] = None,
    action: str = "create",
    comment_id: Optional[str] = None,
) -> Dict[str, Any]:
    resolved_revision_id = _resolve_revision_id(project_id, revision_id)
    state = load_review_state(project_id)
    review = _ensure_review(
        state,
        project_id=project_id,
        revision_id=resolved_revision_id,
        discipline=discipline,
    )
    now = utc_now_iso()

    normalized_action = str(action or "create").strip().lower()
    if normalized_action == "resolve":
        normalized_comment_id = str(comment_id or "").strip()
        if not normalized_comment_id:
            raise ValueError("comment_id is required to resolve a comment")
        comment = _comment_or_raise(review, normalized_comment_id)
        comment.status = "resolved"
        comment.updated_at = now
        comment.resolved_at = now
        if message:
            comment.resolution_note = str(message).strip() or None
        if assigned_to:
            comment.assigned_to = assigned_to
        if reviewer:
            comment.reviewer = reviewer
        if all(existing.status == "resolved" for existing in review.comments.values()):
            if review.status == "changes_requested":
                review.status = "pending"
    else:
        normalized_author = str(author or "").strip()
        normalized_message = str(message or "").strip()
        if not normalized_author:
            raise ValueError("author is required")
        if not normalized_message:
            raise ValueError("message is required")

        normalized_comment_id = str(comment_id or f"cmt_{uuid.uuid4().hex[:10]}").strip()
        review.comments[normalized_comment_id] = ReviewCommentState(
            comment_id=normalized_comment_id,
            project_id=project_id,
            revision_id=resolved_revision_id,
            discipline=review.discipline,
            element_id=str(element_id or "").strip() or None,
            author=normalized_author,
            author_name=str(author_name or "").strip() or None,
            assigned_to=str(assigned_to or "").strip() or None,
            reviewer=str(reviewer or "").strip() or None,
            message=normalized_message,
            status=str(status or "open").strip() or "open",
            created_at=now,
            updated_at=now,
        )
        if review.status == "approved":
            review.status = "pending"

    review.updated_at = now
    save_review_state(state)

    summary = get_review_summary(project_id)
    current_review = next(
        (item for item in summary["reviews"] if item["review_id"] == review.review_id),
        None,
    )
    current_comment = None
    if current_review and comment_id:
        current_comment = next(
            (item for item in current_review["comments"] if item["comment_id"] == comment_id),
            None,
        )
    elif current_review:
        current_comment = current_review["comments"][0] if current_review["comments"] else None

    return {
        "ok": True,
        "review": current_review,
        "comment": current_comment,
        "summary": summary,
    }


def _apply_review_decision(
    project_id: str,
    *,
    revision_id: Optional[str],
    discipline: Optional[str],
    reviewer: str,
    action: str,
    message: Optional[str] = None,
    reviewer_name: Optional[str] = None,
) -> Dict[str, Any]:
    normalized_reviewer = str(reviewer or "").strip()
    if not normalized_reviewer:
        raise ValueError("reviewer is required")

    resolved_revision_id = _resolve_revision_id(project_id, revision_id)
    state = load_review_state(project_id)
    review = _ensure_review(
        state,
        project_id=project_id,
        revision_id=resolved_revision_id,
        discipline=discipline,
    )
    now = utc_now_iso()
    review.status = "approved" if action == "approve" else "changes_requested"
    review.reviewer = normalized_reviewer
    review.updated_at = now
    review.decisions.append(
        ReviewDecisionState(
            action=action,
            reviewer=normalized_reviewer,
            reviewer_name=str(reviewer_name or "").strip() or None,
            message=str(message or "").strip() or None,
            created_at=now,
        )
    )
    save_review_state(state)

    summary = get_review_summary(project_id)
    current_review = next(
        (item for item in summary["reviews"] if item["review_id"] == review.review_id),
        None,
    )
    return {
        "ok": True,
        "review": current_review,
        "summary": summary,
    }


def approve_review(
    project_id: str,
    *,
    revision_id: Optional[str],
    discipline: Optional[str],
    reviewer: str,
    message: Optional[str] = None,
    reviewer_name: Optional[str] = None,
) -> Dict[str, Any]:
    return _apply_review_decision(
        project_id,
        revision_id=revision_id,
        discipline=discipline,
        reviewer=reviewer,
        reviewer_name=reviewer_name,
        message=message,
        action="approve",
    )


def request_review_changes(
    project_id: str,
    *,
    revision_id: Optional[str],
    discipline: Optional[str],
    reviewer: str,
    message: Optional[str] = None,
    reviewer_name: Optional[str] = None,
) -> Dict[str, Any]:
    return _apply_review_decision(
        project_id,
        revision_id=revision_id,
        discipline=discipline,
        reviewer=reviewer,
        reviewer_name=reviewer_name,
        message=message,
        action="request_changes",
    )


def assign_review(
    project_id: str,
    *,
    revision_id: Optional[str],
    discipline: Optional[str],
    assigned_to: Optional[str],
    reviewer: Optional[str],
    status: Optional[str] = None,
) -> Dict[str, Any]:
    resolved_revision_id = _resolve_revision_id(project_id, revision_id)
    state = load_review_state(project_id)
    review = _ensure_review(
        state,
        project_id=project_id,
        revision_id=resolved_revision_id,
        discipline=discipline,
    )
    now = utc_now_iso()
    review.assigned_to = str(assigned_to or "").strip() or review.assigned_to
    review.reviewer = str(reviewer or "").strip() or review.reviewer
    review.status = str(status or review.status or "pending").strip() or "pending"
    review.updated_at = now
    save_review_state(state)

    summary = get_review_summary(project_id)
    current_review = next(
        (item for item in summary["reviews"] if item["review_id"] == review.review_id),
        None,
    )
    return {
        "ok": True,
        "review": current_review,
        "summary": summary,
    }


def get_review_for_revision(
    project_id: str,
    revision_id: str,
    discipline: Optional[str],
) -> Tuple[RevisionReviewState, Dict[str, Any]]:
    state = load_review_state(project_id)
    review_id = _review_id(revision_id, discipline)
    review = state.reviews.get(review_id)
    if not review:
        raise ValueError(f"Review {review_id} not found")
    summary = get_review_summary(project_id)
    current_review = next(
        (item for item in summary["reviews"] if item["review_id"] == review_id),
        None,
    )
    return review, current_review or {}
