from __future__ import annotations

import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .families import router as families_router
from .jobs import router as jobs_router

app = FastAPI(title="Aurion BIM - Vesta", version="0.3.0")

# Dev CORS (pode travar em prod depois)
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("ABIM_CORS_ALLOW", "http://127.0.0.1:7860,http://localhost:7860").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health():
    return {"ok": True, "service": "vesta"}

@app.get("/capabilities")
def capabilities():
    return {
        "families_crud": True,
        "jobs_async": True,
        "outputs": ["glb", "manifest.json", "job.log"],
        "pricing_hook": {"sinapi_code": True, "saturno_bridge": "stub"},
    }

app.include_router(families_router, prefix="/families", tags=["families"])
app.include_router(jobs_router, prefix="/jobs", tags=["jobs"])
