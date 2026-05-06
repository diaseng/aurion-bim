from apps.core.contracts import DisciplineDelta, DisciplineLoadRequest, DisciplinePublishRequest, DeltaOperation, Element
from apps.core.federation import build_federation_surface, load_discipline_data, publish_discipline_delta
from apps.core.project_model import create_project
from apps.core.revisions import get_latest_revision, list_revisions


def test_publish_creates_revision_and_preserves_state(monkeypatch, tmp_path):
  monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
  project = create_project("REVISION_SYSTEM", "Revision System")

  wall = Element(
    id="W1",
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

  vesta_response = publish_discipline_delta(
    DisciplinePublishRequest(
      project_id=project.project_id,
      discipline="vesta",
      delta=DisciplineDelta(
        discipline="vesta",
        revision_id="",
        operations=[DeltaOperation(operation="upsert", element_id="W1", element=wall)],
        created_at="2026-03-16T10:00:00Z",
        created_by="vesta",
        delta_payload={"source": "unit"},
      ),
    )
  )
  assert vesta_response.success is True
  assert vesta_response.revision_id == "r0001"

  saturno_snapshot = {
    "totals": {"cost_subtotal": 1800.0, "currency": "BRL"},
    "items": [{"id": "budget_walls", "sinapi_code": "SINAPI_001", "total": 1800.0}],
  }
  saturno_response = publish_discipline_delta(
    DisciplinePublishRequest(
      project_id=project.project_id,
      discipline="saturno",
      delta=DisciplineDelta(
        discipline="saturno",
        revision_id="",
        operations=[],
        created_at="2026-03-16T10:05:00Z",
        created_by="saturno",
        delta_payload={
          "budget_snapshot": saturno_snapshot,
          "quantities": {"walls": {"area_m2": 12.0}},
          "sinapi_refs": ["SINAPI_001"],
          "total_cost": 1800.0,
        },
      ),
    )
  )
  assert saturno_response.success is True
  assert saturno_response.revision_id == "r0002"

  latest = get_latest_revision(project.project_id)
  assert latest is not None
  assert latest.revision_id == "r0002"
  assert latest.discipline == "saturno"
  assert latest.timestamp == "2026-03-16T10:05:00Z"
  assert latest.budget_snapshot == saturno_snapshot
  assert latest.quantities["walls"]["area_m2"] == 12.0
  assert latest.sinapi_refs == ["SINAPI_001"]
  assert latest.total_cost == 1800.0

  revisions = list_revisions(project.project_id)
  assert [revision.revision_id for revision in revisions] == ["r0001", "r0002"]
  assert revisions[0].discipline == "vesta"
  assert revisions[1].discipline == "saturno"

  load_response = load_discipline_data(
    DisciplineLoadRequest(
      project_id=project.project_id,
      discipline="vesta",
      include_geometry=True,
    )
  )
  assert load_response.revision_id == "r0002"
  assert len(load_response.discipline_elements) == 1
  assert load_response.discipline_elements[0].id == "W1"

  federation = build_federation_surface(project.project_id)
  assert federation.revision_id == "r0002"
  assert federation.merged_elements == 1
  assert federation.disciplines == ["saturno", "vesta"]
  assert federation.discipline_states[0].discipline == "saturno"
  assert federation.discipline_states[1].discipline == "vesta"
