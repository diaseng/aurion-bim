from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from apps.core.clash_detection import load_coordination_state, run_coordination
from apps.core.federation import build_federation_surface
from apps.core.project_model import utc_now_iso
from apps.core.revisions import get_latest_revision
from .models import IFCClashReviewRequest, IFCFederationImportRequest, IFCFederationSyncRequest, IFCImportRequest
from .service import (
    import_ifc_federation,
    import_ifc_revision,
    load_federation_clash_report,
    load_federation_linked_models,
    review_federation_clashes,
    sync_federation_roundtrip,
)


router = APIRouter(tags=["ifc"])


class IFCFederationMergeRequest(BaseModel):
    project_id: str = Field(..., min_length=1)
    revision_id: str | None = None
    requested_by: str | None = None
    run_clash_detection: bool = True


IFCFederationMergeRequest.model_rebuild()


def _handle(action):
    try:
        return action()
    except ValueError as exc:
        detail = str(exc)
        raise HTTPException(status_code=404 if "not found" in detail.lower() else 400, detail=detail) from exc


@router.post("/projects/{project_id}/revisions/{revision_id}/ifc/import")
def ifc_import_post(project_id: str, revision_id: str, req: IFCImportRequest):
    return _handle(lambda: import_ifc_revision(project_id, revision_id, req))


@router.post("/ifc/federation/merge")
def ifc_federation_merge(req: IFCFederationMergeRequest):
    def action():
        federation = build_federation_surface(req.project_id, revision_id=req.revision_id)
        coordination = None
        if req.run_clash_detection:
            coordination = run_coordination(
                req.project_id,
                federation.revision_id,
                requested_by=req.requested_by or "ifc_federation_merge",
            )
            federation = build_federation_surface(req.project_id, revision_id=federation.revision_id)
        return {
            "ok": True,
            "ts": utc_now_iso(),
            "project_id": req.project_id,
            "revision_id": federation.revision_id,
            "merged_elements": federation.merged_elements,
            "disciplines": federation.disciplines,
            "federation": federation,
            "coordination": coordination,
        }

    return _handle(action)


@router.post("/ifc/federation/import")
def ifc_federation_import(req: IFCFederationImportRequest):
    return _handle(lambda: import_ifc_federation(req.project_id, req.revision_id, req.imports))


@router.get("/ifc/federation/linked-models")
def ifc_federation_linked_models(project_id: str, revision_id: str | None = None):
    def action():
        latest_revision = get_latest_revision(project_id) if not revision_id else None
        linked_models = load_federation_linked_models(project_id, revision_id=revision_id)
        resolved_revision_id = revision_id or (latest_revision.revision_id if latest_revision else "")
        return {
            "ok": True,
            "project_id": project_id,
            "revision_id": resolved_revision_id,
            "linked_models": linked_models,
            "count": len(linked_models),
            "ts": utc_now_iso(),
        }

    return _handle(action)


@router.get("/ifc/federation/clash-detection")
def ifc_federation_clash_detection(project_id: str, revision_id: str | None = None, run: bool = False):
    def action():
        federation = build_federation_surface(project_id, revision_id=revision_id)
        if run:
            return run_coordination(project_id, federation.revision_id, requested_by="ifc_federation_clash_detection")
        return load_coordination_state(project_id, federation.revision_id)

    return _handle(action)


@router.post("/ifc/federation/clash-review")
def ifc_federation_clash_review(req: IFCClashReviewRequest):
    def action():
        payload = review_federation_clashes(
            req.project_id,
            req.revision_id,
            requested_by=req.requested_by,
            rerun_detection=req.rerun_detection,
        )
        payload["ok"] = True
        payload["ts"] = utc_now_iso()
        return payload

    return _handle(action)


@router.get("/ifc/federation/clash-report")
def ifc_federation_clash_report(project_id: str, revision_id: str | None = None):
    def action():
        payload = load_federation_clash_report(project_id, revision_id)
        payload["ok"] = True
        payload["ts"] = utc_now_iso()
        return payload

    return _handle(action)


@router.post("/ifc/federation/sync")
def ifc_federation_sync(req: IFCFederationSyncRequest):
    return _handle(
        lambda: sync_federation_roundtrip(
            req.project_id,
            req.revision_id,
            requested_by=req.requested_by,
            target_disciplines=req.target_disciplines,
        )
    )


@router.get("/ifc/federation/{project_id}")
def ifc_federation_get(project_id: str, revision_id: str | None = None):
    return _handle(lambda: build_federation_surface(project_id, revision_id=revision_id))
