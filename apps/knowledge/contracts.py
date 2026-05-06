from __future__ import annotations

from fastapi import APIRouter, HTTPException

from .service import build_knowledge_summary, get_knowledge_presets


router = APIRouter(tags=["knowledge"])


def _handle(action):
    try:
        return action()
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/knowledge/summary")
def knowledge_summary_get():
    return _handle(build_knowledge_summary)


@router.get("/knowledge/presets")
def knowledge_presets_get():
    return _handle(lambda: {"generated_at": build_knowledge_summary()["generated_at"], "items": get_knowledge_presets()})
