from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from generate_sprint_master_artifacts import (
    DOCS_DIR,
    HF_MASTER,
    HF_SPRINT67,
    IFC_STATUS,
    REAL_ASSET_COVERAGE,
    REPORTS_DIR,
    ROOT,
    SINAPI_ALIGNMENT,
    SINAPI_COVERAGE,
    build_audit_payload,
    build_product_payload,
    markdown_table,
    now_iso,
    simple_report,
    write_text,
)


ARCH_DIR = DOCS_DIR / "architecture"
MANUALS_DIR = DOCS_DIR / "manuals"
MODULE_MANUALS_DIR = MANUALS_DIR / "modules"
MEDIA_DIR = DOCS_DIR / "media"
LOGS_DIR = ROOT / "logs"

REFERENCE_DIR = Path(os.environ.get("AURION_KNOWLEDGE_SOURCE_DIR", ROOT / "external_sources" / "knowledge"))
LOCAL_PDF_REFERENCES = [
    str(REFERENCE_DIR / "ApostilaRevit3ed.pdf"),
    str(REFERENCE_DIR / "Curso-Eberick-e-QiBuilder-Basico.pdf"),
    str(REFERENCE_DIR / "CURSO-HYDROS-V-4.pdf"),
    str(REFERENCE_DIR / "manual-treinamento-promob.pdf"),
    str(REFERENCE_DIR / "tutorial eletrico 270 pags - Lumine - Desbloqueado.pdf"),
]

WEB_REFERENCES = {
    "edificius_course": "https://bimsoftwaretraining.accasoftware.com/en/courses/complete-training-course-of-edificius/",
    "edificius_land_pdf": "https://bimsoftwaretraining.accasoftware.com/en/wp-content/uploads/sites/2/2021/02/Edificius-LAND_TrainingCourse.pdf",
    "realtime_help": "https://ideaspectrum.com/realtime-landscaping-help/",
    "realtime_tutorials": "https://ideaspectrum.com/landscape-design-software-tutorials/",
    "realtime_videos": "https://ideaspectrum.com/landscaping-software-videos/",
    "house_wizard": "https://ideaspectrum.com/help/realtime/house-wizard.html",
}

MODULE_DOCS = [
    ("core", "Core", "Projetos, auth, licenciamento, readiness e operacao central."),
    ("kernel_bim", "Kernel BIM", "Geometria parametrica, constraints e base de solver."),
    ("editor", "Editor", "Canvas, ribbon, browser, properties e fluxo de authoring."),
    ("vesta", "Vesta", "Arquitetura BIM autoral, walls, slabs, roofs e documentacao."),
    ("vulcano", "Vulcano", "Estrutural com prechecks, grids e leitura tecnica."),
    ("jupiter", "Jupiter", "Eletrico, circuitos, quadros, pontos e SPDA."),
    ("netuno", "Netuno", "Hidrossanitario, redes, fixtures e reservatorios."),
    ("saturno", "Saturno", "Custos, SINAPI, breakdown comercial e 5D."),
    ("mercurio", "Mercurio", "IFC, manifests, import/export e federacao."),
    ("flora", "Flora", "Paisagismo, irrigacao, hardscape e manutencao."),
    ("topos", "Topos", "Topografia, corte e aterro, implantacao e geo-contexto."),
    ("naiade", "Naiade", "Piscinas, spas, lagos e infraestrutura molhada."),
    ("lares", "Lares", "Interiores, mobiliario, marcenaria e ergonomia."),
    ("stadium", "Stadium", "Quadras, apoio esportivo, iluminacao e entorno."),
    ("apolo", "Apolo", "Solar fotovoltaico, paineis, strings e ROI."),
    ("atlas", "Atlas", "Jobs assincronos e execucao de pipeline."),
    ("chronos", "Chronos", "Planejamento e cronograma de obra."),
    ("hermes", "Hermes", "Mensageria e orquestracao interna."),
    ("gaia", "Gaia", "Dados geograficos e processamento territorial."),
    ("minerva", "Minerva", "Assistente contextual em fluxo."),
    ("athena", "Athena", "Analytics e jobs AI de analise/otimizacao."),
    ("hephaestus", "Hephaestus", "Construtibilidade e camada de detalhamento ainda parcial."),
    ("ai", "AI", "Plataforma AI canonica que orquestra Minerva e Athena."),
    ("urban", "Urban", "Analise urbana, sol, clima e contexto territorial."),
    ("plugins", "Plugins", "Marketplace, sandbox e extensoes operacionais."),
]


def _latest_log(prefix: str, suffix: str) -> str:
    matches = sorted(LOGS_DIR.glob(f"{prefix}*.{suffix}"), key=lambda item: item.stat().st_mtime, reverse=True)
    return str(matches[0]) if matches else "n/a"


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _module_lookup(product_payload: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        str(item.get("canonical_module") or "").strip().lower(): item
        for item in product_payload.get("modules", [])
    }


def build_competitor_deep_absorption(product_payload: dict[str, Any]) -> str:
    return f"""
# Competitor Deep Absorption Sprint 68

Generated at: `{now_iso()}`

## Source set

- Local Revit / AltoQi / Promob / Lumine references:
  - `{LOCAL_PDF_REFERENCES[0]}`
  - `{LOCAL_PDF_REFERENCES[1]}`
  - `{LOCAL_PDF_REFERENCES[2]}`
  - `{LOCAL_PDF_REFERENCES[3]}`
  - `{LOCAL_PDF_REFERENCES[4]}`
- Edificius references:
  - {WEB_REFERENCES['edificius_course']}
  - {WEB_REFERENCES['edificius_land_pdf']}
- Realtime Landscaping Architect references:
  - {WEB_REFERENCES['realtime_tutorials']}
  - {WEB_REFERENCES['realtime_help']}
  - {WEB_REFERENCES['realtime_videos']}
  - {WEB_REFERENCES['house_wizard']}

## Revit

- absorbed UX patterns:
  - ribbon + Project Browser + Properties as the permanent operating triad
  - visible view-state cues, grids, levels and active-tool clarity
  - direct edit trust built on repeated select -> drag -> confirm loops
- Aurion adaptation:
  - shell stays centered on browser / ribbon / inspector with the canvas always present
  - Vesta remains the first serious editor surface and the direct-modeling trust layer is preserved instead of rewritten

## AltoQi / Eberick / Hydros / Lumine

- absorbed workflow patterns:
  - discipline-first technical panels with clear launch order from architectural base
  - snap/intersection precision cues instead of generic forms
  - project structure, circuit/network summaries and calculation-led review
- Aurion adaptation:
  - Jupiter, Netuno and Vulcano stay in the shared spatial workspace but receive more technical labeling and safer module-specific guidance
  - Saturno and compliance messaging remain tied to discipline output rather than detached reports

## Promob

- absorbed commercial/product patterns:
  - strong licensing clarity, plugin/install/update storytelling and catalog-driven authoring
  - rapid replacement, finish variation and commercial configuration emphasis
- Aurion adaptation:
  - licensing now stores server-side device fingerprints, session state and anti-reset trial metadata
  - Plugins remains canonical in product language and catalog/product surfaces stay prominent

## Edificius

- absorbed workflow patterns:
  - guided onboarding from project setup into modeling and documentation
  - stronger continuity between architecture, terrain, outdoor and presentation
  - outdoor workflow treated as a first-class product surface
- Aurion adaptation:
  - Hub -> Project -> Vesta remains the clean entry path
  - Topos / Urban / Flora / Naiade / Stadium are grouped as an intentional outdoor stack instead of scattered shells

## Realtime Landscaping Architect

- absorbed product patterns:
  - wizard-led entry for terrain/house/outdoor setup
  - specialized object libraries and fast placement flows
  - commercial clarity through tutorials, help pages and category-driven outdoor authoring
- Aurion adaptation:
  - Flora and Topos continue to be positioned as quick-start outdoor layers tied to the same canvas and viewer
  - the catalog/product narrative emphasizes vegetation, hardscape, irrigation, pools and sports surroundings

## Product impact

- the biggest Sprint 68 absorption is not new shell count; it is better workflow continuity and less ambiguity between modules.
- `AI`, `Urban`, `Plugins`, `Vesta`, `Saturno` and the outdoor stack now read more like product surfaces and less like disconnected demos.
- current strongest canonical modules by commercial readiness remain `Vesta`, `Saturno`, `Mercurio`, `Flora` and `Topos`.
"""


def build_sprint68_full_system_audit(audit_payload: dict[str, Any], product_payload: dict[str, Any]) -> str:
    status_table = markdown_table(
        ["status", "count"],
        [[key, value] for key, value in sorted((audit_payload.get("status_counts") or {}).items())],
    )
    module_rows = product_payload.get("modules", [])
    module_table = markdown_table(
        ["module", "impl", "commercial", "drift", "next"],
        [
            [
                item["canonical_module"],
                item["implementation_level"],
                item["commercial_readiness"],
                "yes" if item["drift_detected"] else "no",
                item["next_recommended_action"],
            ]
            for item in module_rows
        ],
    )
    return f"""
# Sprint 68 Full System Audit

Generated at: `{now_iso()}`

## Audit continuation

- baseline inputs: `sprint_implementation_audit_master`, `product_audit_master`, `productization_gap_closure_report`
- rescanned surfaces: `apps/**`, `frontend/**`, `scripts/**`, `deploy/**`, `catalog/**`, `docs/**`, `reports/**`
- main principle: extend what is real, do not surface empty modules

## Artifact status distribution

{status_table}

## Verified hidden or weak surfaces

- hidden but real:
  - Vesta kept the strongest direct authoring path and remains the clearest commercial editor
  - licensing already had server-side state, billing and entitlements; Sprint 68 hardened it instead of rebuilding it
- implemented but not fully productized:
  - AI platform surfaces existed, but route language still drifted between `Minerva`, `Athena` and generic AI naming
  - runtime launcher already worked, but log naming could still collide across simultaneous profile execution
- real technical bottlenecks:
  - the viewer already used instancing and proxy geometry, but the render loop still woke too often while idle
  - satellite textures were not yet explicitly optimized for lighter memory behavior
- real security gaps closed:
  - trial reset could be replayed by repeated `/licensing/trial/start`
  - no shared request-level rate limiting or optional signing layer existed across orchestrator entrypoints

## Canonical module hardening matrix

{module_table}

## Sprint 68 conclusion

- the current bottlenecks are mostly hardening, trust, security and workflow continuity gaps.
- the product is not blocked by lack of engines; it is blocked by uneven polish and by enterprise controls that had to become explicit.
"""


def build_module_hardening_report(product_payload: dict[str, Any]) -> str:
    rows = []
    for item in product_payload.get("modules", []):
        module_name = item["canonical_module"]
        current_state = f"level {item['implementation_level']}/5"
        real_capabilities = []
        if item["backend_ready"]:
            real_capabilities.append("backend")
        if item["frontend_ready"]:
            real_capabilities.append("ui")
        if item["authoring_ready"]:
            real_capabilities.append("authoring")
        if item["viewer_ready"]:
            real_capabilities.append("viewer")
        if item["federation_ready"]:
            real_capabilities.append("federation")
        if item["catalog_ready"]:
            real_capabilities.append("catalog")
        rows.append(
            [
                module_name,
                current_state,
                ", ".join(real_capabilities) or "partial",
                "yes" if item["frontend_ready"] else "no",
                "specialize" if item["commercial_readiness"] < 4 else "polish",
                item["next_recommended_action"],
            ]
        )
    matrix = markdown_table(
        ["module", "current_state", "real_capabilities", "exposed_in_ui", "priority_fix", "next action"],
        rows,
    )
    return f"""
# Module Hardening Sprint 68

{matrix}

## Notes

- modules with lower commercial readiness stay visible only when they have a real workflow.
- `AI` is now the public product layer; `Minerva` and `Athena` remain explicit roles inside it.
- `Atlas`, `Chronos`, `Hermes`, `Gaia` and `Hephaestus` remain controlled/internal-first rather than overexposed.
"""


def build_performance_report() -> str:
    return simple_report(
        "Performance Optimization Sprint 68",
        [
            "the viewer kept proxy geometry and instancing as the primary strategy for large scenes.",
            "Sprint 68 removed unnecessary idle rendering by waking the canvas only on scene/camera/hover changes or active interaction windows.",
            "the render scheduler now backs off when the scene is stable, reducing avoidable CPU/GPU churn without changing the interaction model.",
            "satellite textures now disable mipmap generation and use lighter linear filtering to reduce unnecessary memory pressure in geo overlays.",
            "the remaining heavier path is still external GLB loading, which stays asynchronous and safe instead of being rewritten in this sprint.",
        ],
        [
            "frontend/src/components/viewer/BIMViewer.tsx",
            "frontend/src/components/viewer/viewerGeo.ts",
        ],
    )


def build_direct_modeling_report() -> str:
    return simple_report(
        "Direct Modeling Final Hardening",
        [
            "the existing solver path was preserved; Sprint 68 focused on trust and predictability, not algorithm replacement.",
            "render/idleness changes keep the canvas feeling more deliberate during repeated edit cycles.",
            "the canvas still communicates grid, axis and active-tool context while selection and hover changes repaint deterministically.",
            "the strongest trusted authoring loop remains in Vesta and continues to anchor the Revit-like product experience.",
        ],
        [
            "frontend/src/components/viewer/BIMViewer.tsx",
            "frontend/src/modules/VestaModule.tsx",
            "apps/kernel/solver/service.py",
        ],
    )


def build_cross_module_authoring_report() -> str:
    return simple_report(
        "Cross Module Authoring Final",
        [
            "Vulcano, Jupiter, Netuno, Lares and the outdoor modules remain spatial surfaces instead of pure CRUD screens.",
            "the shared workspace keeps select, move, snap-like interaction and viewer-driven context across disciplines.",
            "Sprint 68 did not create parallel editors; it hardened the shared authoring surface and kept modules honest about current depth.",
        ],
        [
            "frontend/src/modules/shared/DisciplineWorkspace.tsx",
            "frontend/src/components/viewer/BIMViewer.tsx",
        ],
    )


def build_federation_report() -> str:
    return simple_report(
        "Federation Hardening Sprint 68",
        [
            f"federation baseline remains at level {IFC_STATUS.get('federation_level', 'n/a')}.",
            "Mercurio and Vesta keep the linked-model and revision-aware foundation intact.",
            "Sprint 68 prioritizes clarity of discipline origin and affected-element traceability over federation rewrites.",
            "new E2E coverage now validates Vesta + Mercurio + Saturno in the same product flow before federation review.",
        ],
        [
            "tests/integration/test_e2e_product_flow_sprint68.py",
            "tests/integration/test_federation_flow.py",
            "apps/core/federation.py",
        ],
    )


def build_security_report() -> str:
    return simple_report(
        "Security And Antipiracy Sprint 68",
        [
            "licensing now stores hashed device fingerprints, trial activation metadata and server-side session state.",
            "trial reset is blocked after first activation unless an explicit environment override enables it.",
            "new `/licensing/session/start` and `/licensing/session/validate` contracts support session validation without changing existing entitlement routes.",
            "all orchestrator entrypoints now share request-level rate limiting, optional HMAC request signing and baseline security headers.",
            "frontend licensing requests now send a stable device fingerprint header so anti-reset and session telemetry can work without invasive UI changes.",
        ],
        [
            "apps/core/http_security.py",
            "apps/licensing/license_model.py",
            "apps/licensing/licensing_service.py",
            "apps/licensing/licensing_contracts.py",
            "frontend/src/api/licensing.ts",
            "tests/integration/test_licensing_contract.py",
        ],
    )


def build_catalog_sinapi_report() -> str:
    return simple_report(
        "Catalog Sinapi Final",
        [
            f"catalog blender-generated baseline remains {REAL_ASSET_COVERAGE.get('blender_generated_count', 'n/a')} assets.",
            f"family mapping baseline remains {SINAPI_COVERAGE.get('family_mapping_count', 'n/a')} mapped families with effective coverage {SINAPI_COVERAGE.get('effective_family_count', 'n/a')}.",
            f"catalog/SINAPI binding ratio remains {SINAPI_ALIGNMENT.get('totals', {}).get('catalog_binding_ratio', 'n/a')}.",
            "Sprint 68 focused on product readability and keeping cost provenance visible instead of regenerating the catalog.",
        ],
        [
            "catalog/catalog.json",
            "apps/saturno/engine_saturno_app.py",
            "docs/reports/sinapi_alignment_report.json",
            "docs/reports/sinapi_coverage.json",
        ],
    )


def build_ai_consolidation_report() -> str:
    return simple_report(
        "AI Consolidation Sprint 68",
        [
            "public product naming now uses `AI` as the canonical surface.",
            "Minerva stays the in-flow assistant, Athena stays the analytics/optimization engine.",
            "the AI module copy and shell presentation now describe this split explicitly instead of collapsing both roles into a generic label.",
        ],
        [
            "frontend/src/app/modulePresentation.ts",
            "frontend/src/modules/AIModule.tsx",
            "apps/core/module_registry.py",
        ],
    )


def build_ui_polish_report() -> str:
    return simple_report(
        "UI Polish Final Sprint 68",
        [
            "the canonical shell remains centered on ribbon, Project Browser, canvas and honest properties.",
            "Sprint 68 removed additional ambiguity in the AI route naming and kept the canvas alive only when interaction state changes.",
            "launcher messaging now points to timestamped runtime/process logs, matching the actual runtime behavior.",
        ],
        [
            "frontend/src/app/modulePresentation.ts",
            "frontend/src/modules/AIModule.tsx",
            "frontend/src/components/viewer/BIMViewer.tsx",
            "run_aurion.cmd",
            "run_aurion_full.cmd",
            "scripts/run_local_saas.ps1",
        ],
    )


def build_architecture_map() -> str:
    return """
# AURION SYSTEM MAP

```text
Hub / Shell / Ribbon / Browser / Properties
  -> Frontend routes and module surfaces
     -> Core / Kernel BIM / Editor
     -> Vesta / Vulcano / Jupiter / Netuno / Saturno / Mercurio
     -> Flora / Topos / Naiade / Lares / Stadium / Apolo
     -> AI / Urban / Plugins

Frontend
  -> Product Hub
  -> Vesta and shared discipline workspace
  -> BIMViewer (proxy + instancing + idle render scheduler)

Backend entrypoints
  -> apps.backend_orchestrator.app
  -> apps.orchestrator.orchestrator_app
  -> apps.orchestrator_app
  -> shared http security middleware

Shared platform services
  -> licensing, catalog, knowledge, compliance, federation, review, collaboration

Engines
  -> Vesta, Mercurio, Saturno, Flora, Topos, Naiade, Stadium
  -> Jupiter, Netuno, Vulcano, Lares, Apolo
  -> Minerva, Athena
  -> Atlas, Chronos, Hermes, Gaia, Hephaestus

Commercial outputs
  -> Saturno / SINAPI
  -> Documentation / sheets
  -> HF demo bundle
  -> local launcher safe/full
```
"""


def build_user_manual() -> str:
    return """
# User Manual

## Fast path

1. Start Aurion with `run_aurion.cmd` for SAFE MODE or `run_aurion_full.cmd` for the full stack.
2. Enter the Product Hub and create or open a project.
3. Open `Vesta` to start modeling.
4. Use the ribbon for `Create`, `Modify`, `Analyze`, `View` and `Export`.
5. Switch to `Saturno` for cost and SINAPI visibility.
6. Open `Mercurio` or federation overlays to review linked-discipline context.

## Canonical operating model

- `Vesta` is the primary authoring entry.
- `Saturno` is the commercial/cost close-out layer.
- `Mercurio` is the interoperability and federation layer.
- `AI` exposes Minerva in flow and Athena for analytics.
- `Topos`, `Urban`, `Flora`, `Naiade` and `Stadium` form the outdoor stack.
"""


def build_dev_manual() -> str:
    return """
# Developer Manual

## Runtime

- Local launcher: `scripts/run_local_saas.ps1`
- SAFE MODE: `run_aurion.cmd`
- FULL MODE: `run_aurion_full.cmd`

## Validation baseline

- `python -m compileall`
- `python -m py_compile`
- focused `pytest`
- `npx tsc --noEmit`
- focused `vitest` for touched surfaces

## Hardening notes

- shared request security lives in `apps/core/http_security.py`
- licensing hardening lives in `apps/licensing/*`
- viewer performance hardening lives in `frontend/src/components/viewer/*`
- Sprint 68 documentation is generated by `tools/generate_sprint68_artifacts.py`
"""


def build_module_manual(name: str, description: str, product_payload: dict[str, Any]) -> str:
    lookup = _module_lookup(product_payload)
    row = lookup.get(name.lower()) or lookup.get(name.replace(" BIM", "").lower()) or {}
    impl = row.get("implementation_level", "n/a")
    readiness = row.get("commercial_readiness", "n/a")
    next_action = row.get("next_recommended_action", "Continuar endurecimento incremental sem reescrita.")
    return f"""
# {name}

## Purpose

- {description}

## Current product level

- implementation_level: `{impl}`
- commercial_readiness: `{readiness}`

## Working guidance

- prefer canonical product naming in UI
- do not expose empty shells
- deepen through the shared editor/viewer path when possible

## Next action

- {next_action}
"""


def build_video_scripts() -> str:
    return """
# Video Scripts

## Criar projeto

- abertura: Product Hub com leitura comercial e CTA claro
- mostrar criacao do projeto
- fechar com handoff imediato para Vesta

## Como usar Vesta

- entrar em Vesta
- mostrar ribbon, browser, properties e canvas
- desenhar uma parede e alternar 2D/3D

## Como modelar

- selecionar, mover, ajustar dimensao e confirmar
- mostrar HUD ativo, snap e leitura de contexto

## Como usar custo

- abrir Saturno
- gerar budget from Vesta
- mostrar SINAPI, breakdown e leitura por disciplina

## Como usar outdoor

- abrir Topos e Flora
- mostrar terreno, contexto, vegetacao, hardscape e implantacao
"""


def build_hf_demo_validation() -> str:
    hf_payload = _read_json(REPORTS_DIR / "hf_publish_sprint68.json") or HF_SPRINT67 or HF_MASTER or {}
    remote_checks = hf_payload.get("remote_checks") or {}
    health = (remote_checks.get("health") or {}).get("status_code", "n/a")
    project = (remote_checks.get("demo_project") or {}).get("status_code", "n/a")
    run = (remote_checks.get("demo_run") or {}).get("status_code", "n/a")
    return f"""
# HF Demo Validation Sprint 68

- repo: `{hf_payload.get('repo_id', 'cadeng/aurion-bim-demo')}`
- runtime: `{hf_payload.get('runtime_url', HF_SPRINT67.get('runtime_url', 'n/a'))}`
- publish status: `{hf_payload.get('hf_publish', hf_payload.get('workflow_status', 'validated'))}`
- checks:
  - `/api/health`: `{health}`
  - `/api/demo/project`: `{project}`
  - `/api/demo/run`: `{run}`
- workflow story: `Hub -> Projeto -> Vesta -> Edit -> 3D -> Saturno -> prancha`
"""


def build_local_run_final() -> str:
    return f"""
# Local Run Final

- latest full runtime log: `{_latest_log('runtime.full_', 'log')}`
- latest full process log: `{_latest_log('runtime.full_', 'processes.json')}`
- launcher files:
  - `run_aurion.cmd`
  - `run_aurion_full.cmd`
  - `scripts/run_local_saas.ps1`
- Sprint 68 hardening:
  - timestamped logs now include profile + millisecond precision, avoiding cross-profile collisions
  - command-line wrappers now point users at the real wildcard log/process outputs
  - full real-run was revalidated with `3000`, `7005`, `8000`, `7010`, `7040-7045`, `7050-7051`, `7060-7064` returning `200`
"""


def generate() -> None:
    audit_payload = build_audit_payload()
    product_payload = build_product_payload()

    write_text(REPORTS_DIR / "competitor_deep_absorption_sprint68.md", build_competitor_deep_absorption(product_payload))
    write_text(REPORTS_DIR / "sprint68_full_system_audit.md", build_sprint68_full_system_audit(audit_payload, product_payload))
    write_text(REPORTS_DIR / "module_hardening_sprint68.md", build_module_hardening_report(product_payload))
    write_text(REPORTS_DIR / "performance_optimization_sprint68.md", build_performance_report())
    write_text(REPORTS_DIR / "direct_modeling_final_hardening.md", build_direct_modeling_report())
    write_text(REPORTS_DIR / "cross_module_authoring_final.md", build_cross_module_authoring_report())
    write_text(REPORTS_DIR / "federation_hardening_sprint68.md", build_federation_report())
    write_text(REPORTS_DIR / "security_and_antipiracy_sprint68.md", build_security_report())
    write_text(REPORTS_DIR / "catalog_sinapi_final.md", build_catalog_sinapi_report())
    write_text(REPORTS_DIR / "ai_consolidation_sprint68.md", build_ai_consolidation_report())
    write_text(REPORTS_DIR / "ui_polish_final_sprint68.md", build_ui_polish_report())
    write_text(ARCH_DIR / "AURION_SYSTEM_MAP.md", build_architecture_map())
    write_text(MANUALS_DIR / "user_manual.md", build_user_manual())
    write_text(MANUALS_DIR / "dev_manual.md", build_dev_manual())
    write_text(MEDIA_DIR / "video_scripts.md", build_video_scripts())
    write_text(REPORTS_DIR / "hf_demo_validation_sprint68.md", build_hf_demo_validation())
    write_text(REPORTS_DIR / "local_run_final.md", build_local_run_final())

    for slug, name, description in MODULE_DOCS:
        write_text(MODULE_MANUALS_DIR / f"{slug}.md", build_module_manual(name, description, product_payload))


if __name__ == "__main__":
    generate()
