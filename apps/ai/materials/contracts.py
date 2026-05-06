from __future__ import annotations

from fastapi import APIRouter

from .service import list_material_presets


router = APIRouter(tags=["ai-materials"])


@router.get("/ai/materials/library")
def ai_materials_library_get(discipline: str | None = None, category: str | None = None):
    items = list_material_presets(discipline=discipline, category=category)
    return {
        "items": items,
        "count": len(items),
    }
