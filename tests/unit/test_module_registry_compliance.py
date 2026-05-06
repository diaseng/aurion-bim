from fastapi.testclient import TestClient

from apps.core.core_app import app


def test_module_registry_exposes_canonical_public_names_and_compliance():
    client = TestClient(app)

    registry_response = client.get("/system/modules")
    assert registry_response.status_code == 200
    registry_payload = registry_response.json()

    structural = next(item for item in registry_payload["all_modules"] if item["module_id"] == "structural")
    assert structural["public_name"] == "Vulcano"
    assert structural["canonical_product_name"] == "Vulcano"
    assert structural["compliance_status"] in {"baseline_enforced", "baseline_mapped"}
    assert "NBR 15965" in structural["abnt_rules_applied"]
    assert "ISO 19650" in structural["iso_rules_applied"]

    compliance_response = client.get("/system/modules/structural/compliance")
    assert compliance_response.status_code == 200
    compliance_payload = compliance_response.json()
    assert compliance_payload["ok"] is True
    assert compliance_payload["module"]["public_name"] == "Vulcano"
    assert compliance_payload["compliance"]["module_id"] == "structural"

    detail_response = client.get("/compliance/module/structural")
    assert detail_response.status_code == 200
    detail_payload = detail_response.json()
    assert detail_payload["ok"] is True
    assert detail_payload["module_id"] == "structural"
    assert "abnt" in detail_payload["rules_applied"]
    assert "iso" in detail_payload["rules_applied"]
