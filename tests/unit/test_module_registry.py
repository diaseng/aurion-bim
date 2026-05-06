from __future__ import annotations

from apps.core.module_registry import build_module_registry, get_module_definition


def test_module_registry_exposes_canonical_layers_and_legacy_replacements():
    registry = build_module_registry()

    assert registry["counts"]["product"] == 13
    assert registry["counts"]["platform"] == 9
    assert registry["counts"]["legacy"] == 4
    assert registry["counts"]["internal"] == 9

    product_ids = {item["module_id"] for item in registry["product_modules"]}
    platform_ids = {item["module_id"] for item in registry["platform_modules"]}
    legacy_ids = {item["module_id"] for item in registry["legacy_modules"]}
    internal_ids = {item["module_id"] for item in registry["internal_modules"]}

    assert {"vesta", "vulcano", "netuno", "jupiter", "lares", "saturno", "catalog", "stadium", "apolo"}.issubset(product_ids)
    assert {"core", "kernel", "editor", "orchestrator", "ifc", "knowledge", "urban", "plugins", "ai"}.issubset(platform_ids)
    assert legacy_ids == {"structural", "hydraulic", "electrical", "interior"}
    assert {"atlas", "chronos", "hermes", "gaia", "athena", "minerva", "apollo", "poseidon", "hephaestus"}.issubset(internal_ids)

    vulcano = get_module_definition("vulcano")
    assert vulcano["navigation_primary"] is True
    assert vulcano["legacy"] is False
    assert "structural" in vulcano["compatibility_aliases"]

    structural = get_module_definition("structural")
    assert structural["legacy"] is True
    assert structural["deprecated"] is True
    assert structural["replacement"] == "vulcano"

    atlas = get_module_definition("atlas")
    assert atlas["status"] == "active"
    assert "/atlas/jobs/submit" in atlas["apis"]

    chronos = get_module_definition("chronos")
    assert chronos["status"] == "active"
    assert "/chronos/jobs/queue" in chronos["apis"]

    hermes = get_module_definition("hermes")
    assert hermes["status"] == "active"
    assert "/hermes/jobs/{job_id}" in hermes["apis"]

    gaia = get_module_definition("gaia")
    assert gaia["status"] == "active"
    assert "/gaia/artifacts/{filename}" in gaia["apis"]

    hephaestus = get_module_definition("hephaestus")
    assert hephaestus["status"] == "active"
    assert "/hephaestus/jobs/queue" in hephaestus["apis"]

    vulcano_by_public = get_module_definition("Vulcano")
    assert vulcano_by_public["module_id"] == "vulcano"
    mercurio_by_canonical = get_module_definition("Mercurio")
    assert mercurio_by_canonical["module_id"] == "mercurio"
