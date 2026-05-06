from apps.core.clash_detection import coordination_state_path, load_coordination_state, run_coordination
from apps.core.project_model import create_project
from apps.core.revisions import create_revision
from apps.engines.electrical.service import upsert_electrical_conduit
from apps.engines.structural.service import upsert_structural_analysis


def test_run_coordination_generates_and_persists_clashes(monkeypatch, tmp_path):
  monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
  project = create_project("CLASH_UNIT_001", "Clash Unit 001")
  revision = create_revision(project.project_id, description="coordination base", created_by="unit-test")

  upsert_structural_analysis(
    project.project_id,
    revision.revision_id,
    {
      "id": "STR_UNIT",
      "floor": "L1",
      "columns": [{"id": "COL_UNIT", "position": [0, 0, 0], "width_m": 0.3, "depth_m": 0.3, "height_m": 3}],
      "beams": [{"id": "BEAM_UNIT", "start": [0, 0, 2.6], "end": [4, 0, 2.6], "width_m": 0.3, "height_m": 0.4}],
      "foundations": [],
    },
  )
  upsert_electrical_conduit(
    project.project_id,
    revision.revision_id,
    {
      "id": "CDT_UNIT",
      "floor": "L1",
      "start": [0, 0, 2.6],
      "end": [4, 0, 2.6],
      "diameter_mm": 32,
      "circuit_id": "CIR_UNIT",
    },
  )

  state = run_coordination(project.project_id, revision.revision_id, requested_by="unit-test")

  assert state.project_id == project.project_id
  assert state.revision_id == revision.revision_id
  assert state.clash_count >= 1
  assert state.snapshot_counts["electrical"] >= 1
  assert state.snapshot_counts["structural"] >= 1

  clash = next(
    item
    for item in state.clashes
    if item.source_element_id == "CDT_UNIT" and item.target_element_id == "BEAM_UNIT"
  )
  assert clash.source_discipline == "electrical"
  assert clash.target_discipline == "structural"
  assert clash.message
  assert clash.severity in {"low", "medium", "high"}
  assert clash.focus_bounds is not None

  persisted_path = coordination_state_path(project.project_id, revision.revision_id)
  assert persisted_path.exists()

  persisted = load_coordination_state(project.project_id, revision.revision_id)
  persisted_clash = next(item for item in persisted.clashes if item.clash_id == clash.clash_id)
  assert persisted_clash.source_element_id == "CDT_UNIT"
  assert persisted_clash.target_element_id == "BEAM_UNIT"
