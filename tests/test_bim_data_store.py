from apps.analytics.bim_data_store import BIMDataStore

def test_store_and_load_metrics(tmp_path):
    store = BIMDataStore(base_dir=str(tmp_path))
    metrics = {"walls": 10, "area_total": 100}
    store.store_revision_metrics("P1", "r1", metrics)
    loaded = store.load_project_metrics("P1", "r1")
    assert loaded == metrics

def test_compare_revisions(tmp_path):
    store = BIMDataStore(base_dir=str(tmp_path))
    store.store_revision_metrics("P1", "r1", {"walls": 10})
    store.store_revision_metrics("P1", "r2", {"walls": 15})
    diff = store.compare_revisions("P1", "r1", "r2")
    assert diff["walls"] == 5
