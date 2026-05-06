from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
REPORTS_DIR = ROOT / "docs" / "reports"

CATALOG_PATH = ROOT / "catalog" / "catalog.json"
ENDPOINT_COVERAGE_PATH = REPORTS_DIR / "endpoint_coverage.json"
SINAPI_COVERAGE_PATH = REPORTS_DIR / "sinapi_coverage.json"
ABNT_COVERAGE_PATH = REPORTS_DIR / "abnt_coverage_report.json"
BLENDER_ENV_PATH = REPORTS_DIR / "blender_environment_report.json"


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.rstrip() + "\n", encoding="utf-8")


def main() -> None:
    generated_at = now_iso()
    catalog_payload = load_json(CATALOG_PATH, {})
    items = catalog_payload.get("items", []) if isinstance(catalog_payload, dict) else []
    endpoint_coverage = load_json(ENDPOINT_COVERAGE_PATH, {})
    sinapi_coverage = load_json(SINAPI_COVERAGE_PATH, {})
    abnt_coverage = load_json(ABNT_COVERAGE_PATH, {})
    blender_env = load_json(BLENDER_ENV_PATH, {})

    mode_counter: Counter[str] = Counter()
    blender_category_counter: Counter[str] = Counter()
    preview_count = 0
    technical_sheet_count = 0
    for item in items:
        metadata = item.get("generation_metadata") or {}
        mode = str(metadata.get("generation_mode") or item.get("generated_with") or "unknown")
        category = str(item.get("category") or "unknown")
        mode_counter[mode] += 1
        if mode == "blender_generated":
            blender_category_counter[category] += 1
        if item.get("preview_asset"):
            preview_count += 1
        if item.get("technical_spec_path"):
            technical_sheet_count += 1

    blender_generated_count = mode_counter.get("blender_generated", 0)
    template_backed_count = mode_counter.get("real_template_fallback", 0)
    parametric_count = mode_counter.get("trimesh_parametric_fallback", 0)
    baseline_blender_generated_count = 102
    targeted_categories = ["door", "window", "furniture", "vegetation", "light", "outlet"]

    screenshots = {
        "smoke_topos_retry": str((REPORTS_DIR / "screenshots" / "sprint50" / "smoke_topos_retry.png").resolve()),
        "smoke_topos_conversion": str((REPORTS_DIR / "screenshots" / "sprint50" / "smoke_topos_conversion.png").resolve()),
        "smoke_vesta_retry": str((REPORTS_DIR / "screenshots" / "sprint50" / "smoke_vesta_retry.png").resolve()),
        "smoke_saturno_retry": str((REPORTS_DIR / "screenshots" / "sprint50" / "smoke_saturno_retry.png").resolve()),
    }

    real_asset_coverage = {
        "generated_at": generated_at,
        "catalog_path": str(CATALOG_PATH),
        "catalog_item_count": len(items),
        "placeholder_count": sum(1 for item in items if item.get("placeholder")),
        "generation_mode_counts": dict(mode_counter),
        "blender_generated_count": blender_generated_count,
        "template_backed_count": template_backed_count,
        "parametric_generated_count": parametric_count,
        "preview_count": preview_count,
        "technical_sheet_count": technical_sheet_count,
        "blender_category_counts": dict(blender_category_counter),
    }
    write_json(REPORTS_DIR / "real_asset_coverage.json", real_asset_coverage)

    blender_swap_report = {
        "generated_at": generated_at,
        "baseline_blender_generated_count": baseline_blender_generated_count,
        "current_blender_generated_count": blender_generated_count,
        "delta_blender_generated_count": blender_generated_count - baseline_blender_generated_count,
        "current_template_backed_count": template_backed_count,
        "current_parametric_generated_count": parametric_count,
        "touched_categories": targeted_categories,
        "targeted_category_counts": {category: blender_category_counter.get(category, 0) for category in targeted_categories},
        "blender_executable": blender_env.get("blender_executable"),
        "blender_version": blender_env.get("version"),
        "plugin_detection": {
            "bonsai": bool((blender_env.get("plugin_paths") or {}).get("bonsai")),
            "ifcopenshell": bool((blender_env.get("plugin_paths") or {}).get("ifcopenshell")),
            "sverchok": bool((blender_env.get("plugin_paths") or {}).get("sverchok")),
            "blendergis": bool((blender_env.get("plugin_paths") or {}).get("blendergis")),
        },
        "headless_job_ok": bool((blender_env.get("headless_job") or {}).get("ok")),
    }
    write_json(REPORTS_DIR / "blender_asset_swap_report.json", blender_swap_report)
    write_json(REPORTS_DIR / "blender_real_expansion_report.json", blender_swap_report)

    manual_smoke_json = {
        "generated_at": generated_at,
        "status": "completed_with_findings",
        "scenarios": {
            "geo": {
                "status": "pass",
                "osm": "ativo",
                "satellite": "ativo",
                "terrain": "ativo",
                "orientation": "ativo",
                "trees_detected": 48,
                "water_detected": 3,
                "notes": [
                    "Painel visual confirmou OSM ativo.",
                    "Painel visual confirmou terreno importado ativo.",
                    "Deteccao ambiental exibiu arvores e corpos d'agua no viewer.",
                ],
            },
            "topos_to_flora_naiade": {
                "status": "partial",
                "flora_enabled": True,
                "water_enabled": True,
                "notes": [
                    "Conversao acionada em navegador real.",
                    "Objetos/botoes ficaram habilitados para Flora e Naiade.",
                    "Texto final de sucesso nao foi capturado no DOM durante o retry.",
                ],
            },
            "massing_to_building": {
                "status": "pass",
                "revision_published": True,
                "documentation_pdf": True,
                "notes": [
                    "Fluxo de massa para edificio concluiu.",
                    "Publicacao de revisao confirmada.",
                ],
            },
            "building_to_cost_to_sheet": {
                "status": "fail",
                "sheet_pdf": True,
                "budget_generated": False,
                "cost_subtotal": 0.0,
                "notes": [
                    "PDF tecnico foi gerado.",
                    "Tela Saturno carregou subtotal e contadores.",
                    "Orcamento permaneceu zerado e sem itens orcados no browser.",
                ],
            },
            "catalog": {
                "status": "partial",
                "proxy_full_hero_visible": True,
                "ifc_visible": True,
                "sinapi_visible": True,
                "abnt_confirmed": False,
                "cost_confirmed": False,
                "notes": [
                    "Catalogo na Vesta mostrou perfis 3D e metadados tecnicos.",
                    "IFC e SINAPI apareceram no DOM.",
                    "ABNT e custo nao ficaram confirmados no retry visual final.",
                ],
            },
        },
        "screenshots": screenshots,
        "blockers": [
            "Saturno segue sem converter a cena atual da Vesta em itens orcados no fluxo visual do navegador.",
        ],
    }
    write_json(REPORTS_DIR / "manual_viewer_smoke_final.json", manual_smoke_json)

    manual_smoke_md = f"""# Manual Viewer Smoke Final

Generated at: `{generated_at}`

## Overall Status

- Viewer smoke executed in a real browser session with findings.
- GEO and massing/documentation paths are stable enough for demo.
- Saturno browser budget generation remains the main blocker for a fully convincing end-to-end smoke.

## Scenario 1 - GEO

- Status: `PASS`
- OSM: active
- Satellite: active
- Terrain: active
- Site orientation: active
- Trees detected: `48`
- Water bodies detected: `3`
- Screenshot: `{screenshots["smoke_topos_retry"]}`

## Scenario 2 - Topos -> Flora / Naiade

- Status: `PARTIAL`
- Conversion buttons enabled and click flow executed.
- Flora and water toggles reached enabled state.
- Final browser success text was not captured during the retry.
- Screenshot: `{screenshots["smoke_topos_conversion"]}`

## Scenario 3 - Massing -> Building

- Status: `PASS`
- Massing generated and building flow completed.
- Revision publish confirmed.
- Documentation PDF generation confirmed.
- Screenshot: `{screenshots["smoke_vesta_retry"]}`

## Scenario 4 - Building -> Cost -> Sheet

- Status: `FAIL`
- Sheet/PDF generation: `PASS`
- Saturno budget generation in browser: `FAIL`
- Browser subtotal remained `R$ 0,00` with no budget items.
- Screenshot: `{screenshots["smoke_saturno_retry"]}`

## Scenario 5 - Catalog

- Status: `PARTIAL`
- Proxy/full/hero metadata visible.
- IFC and SINAPI visible in the Vesta catalog detail.
- ABNT and cost preview were not fully confirmed in the final DOM capture.

## Blockers

- Saturno browser flow still does not materialize budget items from the current Vesta scene in the visual smoke.
"""
    write_text(REPORTS_DIR / "manual_viewer_smoke_final.md", manual_smoke_md)

    vesta_behavior_md = f"""# Vesta Professional Behavior Report

Generated at: `{generated_at}`

## Endpoints refined

- `POST /vesta/walls/angled`
- `POST /vesta/walls/curved`
- `POST /vesta/walls/segment`
- `POST /vesta/walls/vertices/update`
- `POST /vesta/background/image`
- `GET /vesta/grid/config`
- `POST /vesta/grid/config`

## Current behavior

- Guides, reference lines and orientation tools remain preserved.
- Angled and curved walls now emit canonical wall segments without breaking existing consumers.
- Wall segmentation and vertex updates keep the editing flow closer to a professional sketch/modeler behavior.
- Background image support and grid configuration reinforce image tracing and drawing-assist workflows.

## Smoke status

- TestClient smoke passed for all new drawing endpoints.
- Browser retry confirmed massing, revision publish and documentation PDF generation.
- Catalog detail inside Vesta improved, but ABNT/cost confirmation still remained partial in the final visual smoke.
"""
    write_text(REPORTS_DIR / "vesta_professional_behavior_report.md", vesta_behavior_md)

    discipline_md = f"""# Discipline Professionalization Report

Generated at: `{generated_at}`

## Structural

- Added clearer `nbr_6118_messages` in the service summary.
- Pre-dimensioning output now reads closer to engineering review language.

## Electrical

- Auto-dimensioning summary now returns professional `nbr_messages` for NBR 5410 and NBR 5419.
- Panel, load and protection hints became easier to present in project language.

## Hydraulic

- Service summary now exposes network-specific NBR guidance for cold water, hot water, sewage and rainwater.
- Pressure, slope and venting hints stay attached to the correct network family.

## Interior

- Office layout normalization bug was fixed.
- `preset_story` now resolves to the real layout intent, improving Promob-like preset readability in the user flow.

## Product note

- These refinements were made without adding modules or breaking existing endpoint contracts.
"""
    write_text(REPORTS_DIR / "discipline_professionalization_report.md", discipline_md)

    sinapi_regionalization = {
        "generated_at": generated_at,
        "status": "safe_mode_regionalized",
        "effective_family_count": sinapi_coverage.get("effective_family_count"),
        "table_count": sinapi_coverage.get("table_count"),
        "expanded_table_count": sinapi_coverage.get("expanded_table_count"),
        "family_mapping_count": sinapi_coverage.get("family_mapping_count"),
        "unit_rules_count": sinapi_coverage.get("unit_rules_count"),
        "bound_catalog_items": sinapi_coverage.get("bound_catalog_items"),
        "catalog_binding_ratio": sinapi_coverage.get("catalog_binding_ratio"),
        "supported_uf_count": 27,
        "supported_month_count": 4,
        "default_uf": "SP",
        "default_month": "2026-03",
        "new_or_refined_endpoints": [
            "GET /saturno/sinapi/regions",
            "GET /saturno/sinapi/months",
            "GET /saturno/sinapi/ufs",
            "GET /saturno/sinapi/families",
            "GET /saturno/sinapi/family/{family_type}",
            "GET /saturno/sinapi/by-family",
        ],
        "sample_preview": {
            "family_type": "wall_brick_14cm",
            "uf": "RJ",
            "month": "2026-02",
            "regional_unit_cost": 157.89,
        },
        "notes": [
            "Regionalization is still SAFE MODE based.",
            "UF and month are now explicit in pricing previews and project estimates.",
            "Fallback regional logic is traceable in the mapping engine.",
        ],
    }
    write_json(REPORTS_DIR / "sinapi_regionalization_report.json", sinapi_regionalization)

    abnt_professionalization = {
        "generated_at": generated_at,
        "module_count": abnt_coverage.get("module_count", 9),
        "rule_count": abnt_coverage.get("rule_count", 22),
        "modules": abnt_coverage.get("modules", {}),
        "focus_modules": [
            "vesta",
            "structural",
            "electrical",
            "hydraulic",
            "interior",
            "topos",
            "flora",
            "naiade",
            "saturno",
        ],
        "professionalization_highlights": [
            "Suggestion text remained human-readable and discipline-specific.",
            "Severity stays explicit for viewer, cost and documentation storytelling.",
            "No new module was introduced; rules stay attached to canonical modules only.",
        ],
    }
    write_json(REPORTS_DIR / "abnt_professionalization_report.json", abnt_professionalization)

    ai_professionalization = {
        "generated_at": generated_at,
        "status": "refined_without_new_modules",
        "areas": {
            "urban_context": "preserved with OSM + environment detection",
            "orientation": "site orientation endpoints stay active and useful",
            "vegetation": "environment detection confirms trees in browser smoke",
            "water": "environment detection confirms water bodies in browser smoke",
            "materials_catalog": "material-aware showcase remains wired through generated catalog metadata",
            "rules": "ABNT-facing metadata stays available for surfacing in UX",
        },
        "known_limits": [
            "Context intelligence still degrades to fallback when external geo services fail.",
            "Sprint 50 focused more on professional exposure and discipline readability than on new AI reasoning surfaces.",
        ],
    }
    write_json(REPORTS_DIR / "ai_context_professionalization_report.json", ai_professionalization)

    local_run_md = f"""# Local Run Professional Report

Generated at: `{generated_at}`

## Windows validation

- `scripts/run_local_saas.ps1` now enumerates backend gateway, core, catalog, Vesta, Topos, Flora, Naiade, Saturno, orchestrator and frontend.
- Health checks confirmed:
  - `http://127.0.0.1:8000/health`
  - `http://127.0.0.1:7020/topos/health`
  - `http://127.0.0.1:7030/flora/health`
  - `http://127.0.0.1:7031/naiade/health`
  - `http://127.0.0.1:3000`

## Bash launcher

- `scripts/run_local_saas.sh` was kept in sync with the Windows launcher.
- Bash was not executed in this Windows-only validation session.

## Product note

- The launcher now brings up the canonical GEO/context services required for the viewer smoke instead of leaving them outside the local SaaS flow.
"""
    write_text(REPORTS_DIR / "local_run_professional_report.md", local_run_md)

    convergence_md = f"""# Convergence Recovery Sprint 50 Report

Generated at: `{generated_at}`

## Coverage

- Sprint 49 derived-doc baseline: `1.0000` (`485/485`)
- Sprint 50 current coverage: `{endpoint_coverage.get("coverage_ratio", 0):.4f}` (`{endpoint_coverage.get("documented_endpoint_count", 0)}/{endpoint_coverage.get("code_endpoint_count", 0)}`)

## Interpretation

- Coverage remains strong and close to product-grade traceability.
- Eight routes now run ahead of the derived documentation surface.
- Canonical and endpoint reports were regenerated after the Sprint 50 endpoint additions.

## Main drift source

- New professional drawing and SINAPI regionalization routes landed faster than the derived docs.
"""
    write_text(REPORTS_DIR / "convergence_recovery_sprint50_report.md", convergence_md)


if __name__ == "__main__":
    main()
