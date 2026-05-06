from apps.core.contracts import DisciplineDelta, DisciplinePublishRequest, DeltaOperation, Element
from apps.core.federation import publish_discipline_delta
from apps.core.project_model import create_project
from apps.core.review_state import create_or_update_review_comment, get_review_summary


def test_review_comment_tracks_revision_discipline_and_element(monkeypatch, tmp_path):
  monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
  project = create_project("REVIEW_COMMENT_UNIT", "Review Comment Unit")

  wall = Element(
    id="W_REVIEW_001",
    discipline="vesta",
    element_type="wall",
    ifc_class="IfcWall",
    params={"x1": 0, "y1": 0, "x2": 4, "y2": 0, "height": 2.8, "thickness": 0.15},
    geometry_ref=None,
    sinapi_code=None,
    level_id="L1",
    phase_id=None,
    created_at="2026-03-16T10:00:00Z",
    updated_by="vesta",
  )

  publish_response = publish_discipline_delta(
    DisciplinePublishRequest(
      project_id=project.project_id,
      discipline="vesta",
      delta=DisciplineDelta(
        discipline="vesta",
        revision_id="",
        operations=[DeltaOperation(operation="upsert", element_id=wall.id, element=wall)],
        created_at="2026-03-16T10:00:00Z",
        created_by="vesta",
        delta_payload={"source": "unit"},
      ),
    )
  )
  assert publish_response.success is True
  assert publish_response.revision_id == "r0001"

  payload = create_or_update_review_comment(
    project.project_id,
    revision_id=publish_response.revision_id,
    discipline="vesta",
    element_id=wall.id,
    author="alice",
    author_name="Alice",
    message="Verificar alinhamento desta parede.",
  )
  assert payload["ok"] is True
  assert payload["comment"]["discipline"] == "vesta"
  assert payload["comment"]["revision_id"] == "r0001"
  assert payload["comment"]["element_id"] == wall.id
  assert payload["comment"]["highlightable"] is True

  summary = get_review_summary(project.project_id)
  assert summary["latest_revision_id"] == "r0001"
  assert summary["review_count"] == 1
  assert summary["comment_count"] == 1
  assert summary["reviews"][0]["review_id"] == "r0001:vesta"
  assert summary["reviews"][0]["highlighted_element_ids"] == [wall.id]
