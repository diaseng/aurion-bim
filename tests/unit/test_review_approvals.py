from apps.core.contracts import DisciplineDelta, DisciplinePublishRequest, DeltaOperation, Element
from apps.core.federation import publish_discipline_delta
from apps.core.project_model import create_project
from apps.core.review_state import (
  approve_review,
  assign_review,
  create_or_update_review_comment,
  get_review_summary,
  request_review_changes,
)


def test_review_assignment_request_changes_and_approval(monkeypatch, tmp_path):
  monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
  project = create_project("REVIEW_APPROVAL_UNIT", "Review Approval Unit")

  beam = Element(
    id="B_REVIEW_001",
    discipline="vesta",
    element_type="beam",
    ifc_class="IfcBeam",
    params={"x": 0, "y": 0, "z": 3, "scale_x": 3, "scale_y": 0.3, "scale_z": 0.5},
    geometry_ref=None,
    sinapi_code=None,
    level_id="L1",
    phase_id=None,
    created_at="2026-03-16T10:15:00Z",
    updated_by="vesta",
  )

  publish_response = publish_discipline_delta(
    DisciplinePublishRequest(
      project_id=project.project_id,
      discipline="vesta",
      delta=DisciplineDelta(
        discipline="vesta",
        revision_id="",
        operations=[DeltaOperation(operation="upsert", element_id=beam.id, element=beam)],
        created_at="2026-03-16T10:15:00Z",
        created_by="vesta",
      ),
    )
  )
  assert publish_response.success is True

  comment_payload = create_or_update_review_comment(
    project.project_id,
    revision_id=publish_response.revision_id,
    discipline="vesta",
    element_id=beam.id,
    author="alice",
    message="Checar interferencia com a instalacao.",
  )
  comment_id = comment_payload["comment"]["comment_id"]

  assignment_payload = assign_review(
    project.project_id,
    revision_id=publish_response.revision_id,
    discipline="vesta",
    assigned_to="bob",
    reviewer="carol",
  )
  assert assignment_payload["review"]["assigned_to"] == "bob"
  assert assignment_payload["review"]["reviewer"] == "carol"

  requested_payload = request_review_changes(
    project.project_id,
    revision_id=publish_response.revision_id,
    discipline="vesta",
    reviewer="carol",
    message="Ajustar a posicao do beam.",
  )
  assert requested_payload["review"]["status"] == "changes_requested"
  assert requested_payload["review"]["latest_decision"]["action"] == "request_changes"

  resolved_payload = create_or_update_review_comment(
    project.project_id,
    revision_id=publish_response.revision_id,
    discipline="vesta",
    author="alice",
    action="resolve",
    comment_id=comment_id,
    message="Interferencia tratada no modelo.",
  )
  assert resolved_payload["comment"]["status"] == "resolved"
  assert resolved_payload["comment"]["resolution_note"] == "Interferencia tratada no modelo."

  approved_payload = approve_review(
    project.project_id,
    revision_id=publish_response.revision_id,
    discipline="vesta",
    reviewer="carol",
    message="Conferencia final aprovada.",
  )
  assert approved_payload["review"]["status"] == "approved"
  assert approved_payload["review"]["latest_decision"]["action"] == "approve"

  summary = get_review_summary(project.project_id)
  assert summary["status_counts"]["approved"] == 1
  assert summary["open_comment_count"] == 0
  assert summary["reviews"][0]["resolved_comment_count"] == 1
