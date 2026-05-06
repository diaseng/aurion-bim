from __future__ import annotations

import os
from typing import Dict, Iterable, Tuple

import httpx
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware


def _prefixes() -> Iterable[Tuple[str, str]]:
    return (
        ("/catalog", os.getenv("AURION_SMOKE_CATALOG_BASE", "http://127.0.0.1:7081")),
        ("/templates", os.getenv("AURION_SMOKE_CORE_BASE", "http://127.0.0.1:7080")),
        ("/abnt", os.getenv("AURION_SMOKE_CORE_BASE", "http://127.0.0.1:7080")),
        ("/docs", os.getenv("AURION_SMOKE_CORE_BASE", "http://127.0.0.1:7080")),
        ("/projects", os.getenv("AURION_SMOKE_ORCHESTRATOR_BASE", "http://127.0.0.1:7006")),
        ("/system", os.getenv("AURION_SMOKE_CORE_BASE", "http://127.0.0.1:7080")),
        ("/licensing", os.getenv("AURION_SMOKE_ORCHESTRATOR_BASE", "http://127.0.0.1:7006")),
        ("/billing", os.getenv("AURION_SMOKE_ORCHESTRATOR_BASE", "http://127.0.0.1:7006")),
        ("/flora", os.getenv("AURION_SMOKE_FLORA_BASE", "http://127.0.0.1:7030")),
        ("/naiade", os.getenv("AURION_SMOKE_NAIADE_BASE", "http://127.0.0.1:7031")),
        ("/stadium", os.getenv("AURION_SMOKE_STADIUM_BASE", "http://127.0.0.1:7032")),
        ("/topos", os.getenv("AURION_SMOKE_TOPOS_BASE", "http://127.0.0.1:7020")),
        ("/vesta", os.getenv("AURION_SMOKE_VESTA_BASE", "http://127.0.0.1:7010")),
        ("/saturno", os.getenv("AURION_SMOKE_SATURNO_BASE", "http://127.0.0.1:8001")),
    )


ROUTE_PREFIXES: Dict[str, str] = dict(_prefixes())
app = FastAPI(title="Aurion Professional Shell Smoke Gateway", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:3000",
        "http://localhost:3000",
        "http://127.0.0.1:3100",
        "http://localhost:3100",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _resolve_target(path: str) -> str | None:
    core_base = os.getenv("AURION_SMOKE_CORE_BASE", "http://127.0.0.1:7080")
    orchestrator_base = os.getenv("AURION_SMOKE_ORCHESTRATOR_BASE", "http://127.0.0.1:7006")

    if path == "/projects":
        return f"{orchestrator_base}{path}"

    if path.startswith("/projects/"):
        if "/reviews" in path:
            return f"{core_base}{path}"
        if path.endswith("/revisions") or "/federation" in path:
            return f"{orchestrator_base}{path}"
        if len(path.split("/")) == 3:
            return f"{orchestrator_base}{path}"

    for prefix, base_url in sorted(ROUTE_PREFIXES.items(), key=lambda entry: len(entry[0]), reverse=True):
        if path == prefix or path.startswith(f"{prefix}/"):
            return f"{base_url}{path}"
    return None


@app.get("/health")
async def health() -> Dict[str, object]:
    return {"ok": True, "service": "professional_shell_backend_gateway", "routes": ROUTE_PREFIXES}


@app.api_route("/{full_path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
async def proxy(full_path: str, request: Request) -> Response:
    path = f"/{full_path}"
    target = _resolve_target(path)
    if not target:
        return Response(content=f"No backend route mapped for {path}", status_code=404)

    body = await request.body()
    headers = {
        key: value
        for key, value in request.headers.items()
        if key.lower() not in {"host", "content-length"}
    }

    async with httpx.AsyncClient(follow_redirects=True, timeout=60.0) as client:
        upstream = await client.request(
            request.method,
            target,
            content=body,
            headers=headers,
            params=request.query_params,
        )

    filtered_headers = {
        key: value
        for key, value in upstream.headers.items()
        if key.lower() not in {"content-encoding", "transfer-encoding", "connection"}
    }
    return Response(
        content=upstream.content,
        status_code=upstream.status_code,
        headers=filtered_headers,
        media_type=upstream.headers.get("content-type"),
    )
