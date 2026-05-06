from apps.core.clash_detection import classify_clash_severity


def test_clash_classification_escalates_linear_structural_overlap_to_high():
  severity = classify_clash_severity(
    source_type="conduit",
    target_type="beam",
    overlap_volume=0.09,
    overlap_ratio=0.3,
  )
  assert severity == "high"


def test_clash_classification_marks_structural_mep_partial_overlap_as_medium():
  severity = classify_clash_severity(
    source_type="pipe",
    target_type="column",
    overlap_volume=0.03,
    overlap_ratio=0.14,
  )
  assert severity == "medium"


def test_clash_classification_keeps_small_overlap_as_low():
  severity = classify_clash_severity(
    source_type="furniture",
    target_type="beam",
    overlap_volume=0.005,
    overlap_ratio=0.04,
  )
  assert severity == "low"
