from __future__ import annotations

from datetime import datetime, timezone

from fastapi import FastAPI

from apps.catalog.catalog_contracts import router as catalog_router


APP_NAME = "catalog"
VERSION = "1.0.0"

app = FastAPI(title="Aurion BIM Catalog", version=VERSION)
app.include_router(catalog_router)


def _ts() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


@app.get("/health")
def health() -> dict[str, str]:
    return {
        "status": "ok",
        "service": APP_NAME,
        "version": VERSION,
        "ts": _ts(),
    }


@app.get("/capabilities")
def capabilities() -> dict[str, object]:
    return {
        "service": APP_NAME,
        "version": VERSION,
        "ts": _ts(),
        "routes": [
            "/health (GET)",
            "/capabilities (GET)",
            "/catalog/items (GET)",
            "/catalog/items/{item_id} (GET)",
            "/catalog/marketplace (GET)",
            "/catalog/qa/report (GET)",
        ],
    }
