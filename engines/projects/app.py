from __future__ import annotations
from fastapi import FastAPI

app = FastAPI(title="Aurion BIM - Engine projects", version="0.1")

@app.get("/health")
def health():
    return {"status":"ok"}

@app.get("/capabilities")
def capabilities():
    return {"service":"engine","routes":["/health","/capabilities"]}
