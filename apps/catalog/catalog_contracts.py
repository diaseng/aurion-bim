from __future__ import annotations

from fastapi import APIRouter, HTTPException

from .catalog_service import build_catalog_qa_report, get_catalog_item, list_catalog_items, list_marketplace_items


router = APIRouter(tags=["catalog"])


def _handle(action):
    try:
        return action()
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/catalog/items")
def catalog_items_get(
    discipline: str | None = None,
    q: str | None = None,
    category: str | None = None,
    source_type: str | None = None,
    family_type: str | None = None,
    placeholder: str | None = None,
    lod: int | None = None,
    sinapi_bound: str | None = None,
):
    return _handle(
        lambda: list_catalog_items(
            discipline=discipline,
            query=q,
            category=category,
            source_type=source_type,
            family_type=family_type,
            placeholder=placeholder,
            lod=lod,
            sinapi_bound=sinapi_bound,
        )
    )


@router.get("/catalog/items/{item_id}")
def catalog_item_get(item_id: str):
    return _handle(lambda: get_catalog_item(item_id))


@router.get("/catalog/marketplace")
def catalog_marketplace_get(
    discipline: str | None = None,
    q: str | None = None,
    category: str | None = None,
    source_type: str | None = None,
    family_type: str | None = None,
    placeholder: str | None = None,
    lod: int | None = None,
    sinapi_bound: str | None = None,
):
    return _handle(
        lambda: list_marketplace_items(
            discipline=discipline,
            query=q,
            category=category,
            source_type=source_type,
            family_type=family_type,
            placeholder=placeholder,
            lod=lod,
            sinapi_bound=sinapi_bound,
        )
    )


@router.get("/catalog/qa/report")
def catalog_qa_report_get():
    return _handle(build_catalog_qa_report)
