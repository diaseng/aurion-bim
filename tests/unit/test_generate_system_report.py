from __future__ import annotations

from tools.generate_system_report import generate_system_report


def test_generate_system_report_returns_canonical_modules_and_endpoint_metrics():
    report = generate_system_report()

    assert "vesta" in report["canonical_modules"]
    assert "saturno" in report["canonical_modules"]
    assert "athena" in report["canonical_modules"]
    assert "hephaestus" in report["canonical_modules"]
    assert report["canonical_modules"]["catalog"]["status"] == "product"
    assert report["canonical_modules"]["vulcano"]["status"] == "legacy"
    assert report["canonical_modules"]["orchestrator"]["status"] == "platform"
    assert report["canonical_modules"]["apollo"]["status"] == "internal"
    assert len(report["canonical_modules"]) == 26
    assert report["endpoint_metrics"]["code_endpoint_count"] > 0
    assert report["endpoint_metrics"]["coverage_ratio"] >= 0.0
