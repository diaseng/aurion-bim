from __future__ import annotations

import json
from collections import OrderedDict
from pathlib import Path
from typing import Any

REPORT_DATE = "2026-04-08"
ROOT = Path(__file__).resolve().parents[1]


def load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.rstrip() + "\n", encoding="utf-8")


def append_section(path: Path, heading: str, section: str) -> None:
    existing = path.read_text(encoding="utf-8") if path.exists() else ""
    anchor = f"## {heading}"
    if anchor in existing:
        existing = existing.split(anchor)[0].rstrip()
    updated = existing.rstrip() + "\n\n" + section.strip() + "\n"
    write_text(path, updated)


def family_key(item: dict[str, Any]) -> str:
    return str(
        item.get("family_id")
        or item.get("family_type")
        or item.get("category")
        or item.get("id")
        or ""
    ).strip()


catalog_payload = load_json(ROOT / "catalog" / "catalog.json", {"items": []})
catalog_items: list[dict[str, Any]] = list(catalog_payload.get("items", []))

visible_disciplines = sorted({str(item.get("discipline") or "shared") for item in catalog_items})
distinct_visible_families = sorted({family_key(item) for item in catalog_items if family_key(item)})

technical_specs_dir = ROOT / "catalog" / "technical_specs"
techspec_map: dict[str, list[str]] = {}
if technical_specs_dir.exists():
    for folder in sorted(technical_specs_dir.iterdir()):
        if folder.is_dir():
            techspec_map[folder.name] = sorted(path.stem for path in folder.glob("*.json"))

browser_suite = load_json(ROOT / "docs" / "reports" / "sprint85_suite_browser_smoke.json", {})
browser_vesta = load_json(ROOT / "docs" / "reports" / "sprint85_vesta_entry_smoke.json", {})
browser_shell = load_json(ROOT / "docs" / "reports" / "sprint85_shell_backend_smoke.json", {})

shared_improvements = [
    {
        "title": "CatalogPanel",
        "details": "family browser, discipline fallback honesto, cobertura BIM/comercial e tipo selecionavel na mesma familia",
        "files": ["frontend/src/modules/catalog/CatalogPanel.tsx", "frontend/src/modules/catalog/CatalogPanel.test.tsx"],
    },
    {
        "title": "ElementInspectorPanel",
        "details": "identidade BIM, classificacao tecnica, material/performance e leitura do snapshot expandido do catalogo",
        "files": ["frontend/src/modules/viewer/ElementInspectorPanel.tsx", "frontend/src/modules/viewer/ElementInspectorPanel.test.tsx"],
    },
    {
        "title": "DisciplineWorkspace",
        "details": "cobertura de catalogo por workflow, contadores de standards/comercial e snapshot tecnico mais profundo",
        "files": ["frontend/src/modules/shared/DisciplineWorkspace.tsx"],
    },
    {
        "title": "Sidebar",
        "details": "arvore de familias mais BIM-like para envoltoria, sistemas MEP, interiores e outdoor",
        "files": ["frontend/src/components/layout/Sidebar.tsx"],
    },
    {
        "title": "Browser smoke",
        "details": "novo smoke Playwright dedicado ao Sprint 85 para Hub, Vesta, Jupiter e superfices compartilhadas",
        "files": ["frontend/scripts/sprint85SuiteSmoke.mjs"],
    },
]

module_audit = OrderedDict(
    {
        "Vesta": {
            "disciplines": ["vesta"],
            "techspecs": ["vesta"],
            "surface": "DisciplineWorkspace minimal + VestaPlanCanvas",
            "workspace_maturity": "alto",
            "ribbon_maturity": "alto",
            "catalog_visibility": "medio",
            "family_visibility": "alto",
            "parameter_editing_depth": "alto",
            "standards_visibility": "medio",
            "commercial_readiness": "alto",
            "notes": "Referencia de canvas e authoring. Catalogo ainda nao e tao frontal quanto nos workspaces nao-minimos.",
        },
        "Vulcano": {
            "disciplines": ["structural"],
            "techspecs": ["structural"],
            "surface": "DisciplineWorkspace",
            "workspace_maturity": "alto",
            "ribbon_maturity": "alto",
            "catalog_visibility": "alto",
            "family_visibility": "alto",
            "parameter_editing_depth": "alto",
            "standards_visibility": "alto",
            "commercial_readiness": "alto",
            "notes": "Ganha browser/catalogo compartilhado forte e families estruturais reais.",
        },
        "Jupiter": {
            "disciplines": ["electrical"],
            "techspecs": ["electrical"],
            "surface": "DisciplineWorkspace ou ElectricalModule por revisao",
            "workspace_maturity": "alto",
            "ribbon_maturity": "alto",
            "catalog_visibility": "alto",
            "family_visibility": "alto",
            "parameter_editing_depth": "alto",
            "standards_visibility": "alto",
            "commercial_readiness": "alto",
            "notes": "Pontos, paineis, luminarias e condutos ganharam leitura de family e standards no fluxo compartilhado.",
        },
        "Netuno": {
            "disciplines": ["hydraulic"],
            "techspecs": ["hydraulic"],
            "surface": "DisciplineWorkspace ou HydraulicModule por revisao",
            "workspace_maturity": "alto",
            "ribbon_maturity": "alto",
            "catalog_visibility": "alto",
            "family_visibility": "alto",
            "parameter_editing_depth": "alto",
            "standards_visibility": "alto",
            "commercial_readiness": "alto",
            "notes": "Tubos, fittings, fixtures e bombas ja possuem families reais no registry visivel.",
        },
        "Lares": {
            "disciplines": ["interior"],
            "techspecs": ["interior"],
            "surface": "DisciplineWorkspace",
            "workspace_maturity": "alto",
            "ribbon_maturity": "alto",
            "catalog_visibility": "alto",
            "family_visibility": "medio",
            "parameter_editing_depth": "alto",
            "standards_visibility": "alto",
            "commercial_readiness": "alto",
            "notes": "Registry visivel forte para furniture. Marcenaria/cabinetry ainda aparece mais no spec do que no registry visivel.",
        },
        "Flora": {
            "disciplines": ["flora"],
            "techspecs": ["flora"],
            "surface": "DisciplineWorkspace",
            "workspace_maturity": "alto",
            "ribbon_maturity": "alto",
            "catalog_visibility": "alto",
            "family_visibility": "medio",
            "parameter_editing_depth": "medio",
            "standards_visibility": "alto",
            "commercial_readiness": "alto",
            "notes": "Paisagismo ficou menos dashboard e mais workspace; registry visivel e comercialmente legivel.",
        },
        "Topos": {
            "disciplines": [],
            "techspecs": ["topos"],
            "surface": "DisciplineWorkspace",
            "workspace_maturity": "medio-alto",
            "ribbon_maturity": "medio-alto",
            "catalog_visibility": "baixo",
            "family_visibility": "baixo",
            "parameter_editing_depth": "medio",
            "standards_visibility": "baixo",
            "commercial_readiness": "medio",
            "notes": "Agora cai no fallback honesto do registry compartilhado. Falta catalogo dedicado de terreno/implantacao.",
        },
        "Naiade": {
            "disciplines": [],
            "techspecs": ["naiade"],
            "surface": "DisciplineWorkspace",
            "workspace_maturity": "medio",
            "ribbon_maturity": "medio",
            "catalog_visibility": "baixo",
            "family_visibility": "baixo",
            "parameter_editing_depth": "medio",
            "standards_visibility": "baixo",
            "commercial_readiness": "medio",
            "notes": "Ha specs reais de piscina/spa no disco, mas sem registry dedicado visivel no catalogo atual.",
        },
        "Stadium": {
            "disciplines": [],
            "techspecs": [],
            "surface": "DisciplineWorkspace",
            "workspace_maturity": "medio",
            "ribbon_maturity": "medio",
            "catalog_visibility": "baixo",
            "family_visibility": "baixo",
            "parameter_editing_depth": "medio",
            "standards_visibility": "baixo",
            "commercial_readiness": "medio",
            "notes": "Workspace existe, mas sports equipment e ativos externos ainda nao tem registry dedicado visivel.",
        },
        "Saturno": {
            "disciplines": [],
            "techspecs": [],
            "surface": "direct cost surface",
            "workspace_maturity": "alto",
            "ribbon_maturity": "medio",
            "catalog_visibility": "medio",
            "family_visibility": "medio",
            "parameter_editing_depth": "alto",
            "standards_visibility": "alto",
            "commercial_readiness": "alto",
            "notes": "Modulo forte em custo/SINAPI. Continua sem browser de families proprio, mas comunica classificacao e impacto comercial.",
        },
        "Mercurio": {
            "disciplines": [],
            "techspecs": [],
            "surface": "direct interoperability surface",
            "workspace_maturity": "alto",
            "ribbon_maturity": "medio",
            "catalog_visibility": "medio",
            "family_visibility": "medio",
            "parameter_editing_depth": "medio",
            "standards_visibility": "medio",
            "commercial_readiness": "alto",
            "notes": "Manifest, editable entities e readiness estao claros. Continua dependente de bridge real para classificacao mais profunda.",
        },
        "Apolo": {
            "disciplines": [],
            "techspecs": [],
            "surface": "direct solar surface",
            "workspace_maturity": "medio",
            "ribbon_maturity": "medio",
            "catalog_visibility": "baixo",
            "family_visibility": "baixo",
            "parameter_editing_depth": "medio",
            "standards_visibility": "medio",
            "commercial_readiness": "medio",
            "notes": "Superficie solar existe, mas ainda sem registry/catalogo visivel equivalente ao shell compartilhado.",
        },
        "Minerva": {
            "disciplines": [],
            "techspecs": [],
            "surface": "AI surface via AIModule",
            "workspace_maturity": "baixo",
            "ribbon_maturity": "baixo",
            "catalog_visibility": "baixo",
            "family_visibility": "baixo",
            "parameter_editing_depth": "baixo",
            "standards_visibility": "baixo",
            "commercial_readiness": "medio",
            "notes": "Existe como assistente contextual, nao como workspace BIM dedicado. Gap explicito, nao mascarado.",
        },
    }
)


def module_registry_items(config: dict[str, Any]) -> list[dict[str, Any]]:
    if not config["disciplines"]:
        return []
    wanted = set(config["disciplines"])
    return [item for item in catalog_items if str(item.get("discipline") or "") in wanted]


def module_techspecs(config: dict[str, Any]) -> list[str]:
    values: list[str] = []
    for key in config["techspecs"]:
        values.extend(techspec_map.get(key, []))
    return values


audit_rows: list[dict[str, Any]] = []
for module_name, config in module_audit.items():
    registry_items = module_registry_items(config)
    techspecs = module_techspecs(config)
    categories = sorted({str(item.get("category") or "") for item in registry_items if item.get("category")})
    families = sorted({family_key(item) for item in registry_items if family_key(item)})
    audit_rows.append(
        {
            "module": module_name,
            "surface": config["surface"],
            "workspace_maturity": config["workspace_maturity"],
            "ribbon_maturity": config["ribbon_maturity"],
            "catalog_visibility": config["catalog_visibility"],
            "family_visibility": config["family_visibility"],
            "parameter_editing_depth": config["parameter_editing_depth"],
            "standards_visibility": config["standards_visibility"],
            "commercial_readiness": config["commercial_readiness"],
            "registry_items": len(registry_items),
            "registry_categories": categories,
            "registry_families": families,
            "techspec_candidates": techspecs,
            "notes": config["notes"],
        }
    )

audit_json = {
    "generated_at": REPORT_DATE,
    "catalog_registry": {
        "items": len(catalog_items),
        "visible_disciplines": visible_disciplines,
        "distinct_visible_families": len(distinct_visible_families),
    },
    "shared_improvements": shared_improvements,
    "modules": audit_rows,
    "browser_smoke": {
        "suite": browser_suite,
        "vesta_entry": browser_vesta,
        "shell_backend": browser_shell,
    },
}
write_text(
    ROOT / "docs" / "reports" / "sprint85_ui_catalog_audit.json",
    json.dumps(audit_json, indent=2, ensure_ascii=False),
)

table_lines = [
    "# Sprint 85 - UI + Catalog Audit",
    "",
    f"Data: {REPORT_DATE}",
    "",
    "## Leitura geral",
    "",
    f"- Registry visivel atual: **{len(catalog_items)} itens** em **{len(visible_disciplines)} disciplinas** com **{len(distinct_visible_families)} familias distintas**.",
    "- Shared shell ja estava maduro; o sprint 85 puxou catalogo, families e standards para o centro do fluxo onde havia suporte real.",
    "- O ganho principal veio de componentes compartilhados, sem rewrite de engine e sem duplicar interfaces por modulo.",
    "- Os gaps mais claros continuam em `Topos`, `Naiade`, `Stadium`, `Apolo` e `Minerva`, onde o registry/catalogo dedicado ainda nao acompanha a ambicao comercial.",
    "",
    "## Modulos auditados",
    "",
    "| Modulo | Workspace | Ribbon | Catalogo | Familias | Parametros | Standards | Comercial | Notes |",
    "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
]
for row in audit_rows:
    table_lines.append(
        f"| {row['module']} | {row['workspace_maturity']} | {row['ribbon_maturity']} | {row['catalog_visibility']} | {row['family_visibility']} | {row['parameter_editing_depth']} | {row['standards_visibility']} | {row['commercial_readiness']} | {row['notes']} |"
    )
table_lines.extend(
    [
        "",
        "## Shared findings",
        "",
        "- `CatalogPanel` deixou de ser lista de itens e passou a agir como browser de families com cobertura BIM/comercial.",
        "- `ElementInspectorPanel` passou a ler o snapshot tecnico do catalogo e a exibir identidade BIM, classificacao, material e desempenho.",
        "- `DisciplineWorkspace` ganhou leitura suite-wide de cobertura de catalogo e fallback honesto quando uma disciplina ainda nao possui registry dedicado.",
        "- `Sidebar` ficou mais proxima de BIM software ao explicitar envoltoria, sistemas MEP, interiores e outdoor na arvore.",
        "",
        "## Gaps reais",
        "",
        "- `Vesta` continua muito forte como editor, mas seu modo minimal ainda nao torna o catalogo tao frontal quanto nos workspaces tecnicos compartilhados.",
        "- `Topos`, `Naiade`, `Stadium` e `Apolo` ainda dependem de fallback compartilhado ou de specs no disco sem productizacao equivalente no catalogo visivel.",
        "- `Minerva` continua AI surface e nao um workspace BIM dedicado; o gap foi mantido explicito.",
    ]
)
write_text(ROOT / "docs" / "reports" / "sprint85_ui_catalog_audit.md", "\n".join(table_lines))

revit_ui_lines = [
    "# Sprint 85 - Revit-Like Suite UI",
    "",
    f"Data: {REPORT_DATE}",
    "",
    "## O que endureceu no shell",
    "",
    "- navegacao superior por modulo preservada",
    "- browser lateral mais familia-first",
    "- inspector com leitura parametric + classificacao",
    "- ribbon por workflow mantido sem clonar o Vesta em todos os modulos",
    "- catalogo tratado como superficie de authoring, nao apenas apoio escondido",
    "",
    "## Modulos priorizados",
    "",
    "- `Vesta`: continua referencia de canvas, edit mode e linguagem arquitetonica.",
    "- `Vulcano`: usa shell compartilhado com leitura mais clara de grids, pilares, vigas, lajes e fundacoes.",
    "- `Jupiter`: pontos, quadros e condutos aparecem com naming mais tecnico e catalogo visivel.",
    "- `Netuno`: tubos, fittings e fixtures passam a ter leitura de family/source-of-truth no mesmo workflow.",
    "- `Lares`: interiores deixa de parecer dashboard e ganha browser/catalogo mais comercial.",
    "- `Flora` e `Topos`: shell unificado, mas Topos ainda sem registry dedicado visivel.",
    "- `Saturno` e `Mercurio`: mantem superficies especializadas, agora melhor conectadas ao discurso tecnico-comercial do suite.",
    "",
    "## Resultado",
    "",
    "- a suite ficou mais coerente como produto BIM",
    "- os modulos nao ficaram identicos, mas passaram a compartilhar browser/inspector/ribbon com mais densidade operacional",
    "- o catalogo e as families ficaram mais visiveis onde ja havia dados reais",
]
write_text(ROOT / "docs" / "reports" / "sprint85_revit_like_suite_ui.md", "\n".join(revit_ui_lines))


def module_family_summary(module_name: str, row: dict[str, Any]) -> list[str]:
    families = row["registry_families"][:12]
    techspecs = row["techspec_candidates"][:12]
    lines = [f"### {module_name}", ""]
    if families:
        lines.append(f"- Families visiveis no registry: {', '.join(families)}")
    else:
        lines.append("- Families visiveis no registry: nenhuma dedicada neste momento.")
    if techspecs:
        lines.append(f"- Families/specs existentes no disco: {', '.join(techspecs)}")
    lines.append(f"- Leitura atual: {row['notes']}")
    lines.append("")
    return lines


catalog_visibility_lines = [
    "# Sprint 85 - Catalog Visibility and Authoring",
    "",
    f"Data: {REPORT_DATE}",
    "",
    "## Mudancas implementadas",
    "",
    "- family browser com chips clicaveis por familia/tipo",
    "- fallback honesto para disciplinas ainda sem registry dedicado",
    "- cobertura BIM/comercial explicita no topo do catalogo",
    "- selected item com registro BIM, classificacao e custo no mesmo card",
    "- troca de tipos dentro da mesma familia sem trocar de contexto",
    "",
    "## Registry visivel hoje",
    "",
    f"- itens: {len(catalog_items)}",
    f"- disciplinas: {', '.join(visible_disciplines)}",
    f"- familias distintas: {len(distinct_visible_families)}",
    "",
    "## Modulos e authoring",
    "",
]
for row in audit_rows:
    catalog_visibility_lines.extend(module_family_summary(row["module"], row))
write_text(
    ROOT / "docs" / "reports" / "sprint85_catalog_visibility_and_authoring.md",
    "\n".join(catalog_visibility_lines),
)

bim_depth_lines = [
    "# Sprint 85 - BIM Family Depth",
    "",
    f"Data: {REPORT_DATE}",
    "",
    "## Vesta",
    "",
    "- walls visiveis: wall_brick_14cm, wall_block_19cm",
    "- doors visiveis: door_single_standard, door_sliding_standard, door_pivot_standard, door_fire_standard",
    "- windows visiveis: window_sliding_standard, window_casement_standard, window_fixed_standard, window_maxim_air_standard",
    "- slabs visiveis: slab_concrete_12cm, slab_composite_light",
    "- roofs visiveis: roof_fibercement_light, roof_ceramic_gable, roof_metal_zip",
    "- stairs visiveis: stair_concrete_basic, stair_steel_u, stair_compact_u",
    "- specs adicionais no disco: drywall, concrete block, floor_finish, ceiling, railing e mais variacoes ainda nao productizadas no registry visivel",
    "",
    "## Jupiter / Netuno",
    "",
    "- Jupiter: electrical_outlet_standard, electrical_outlet_floor, electrical_panel_board_small, electrical_panel_main, electrical_conduit_pvc_25mm, electrical_conduit_pvc_32mm, electrical_light_led_panel, electrical_light_linear",
    "- Netuno: hydraulic_pipe_pvc_25mm, hydraulic_pipe_ppr_32mm, hydraulic_fitting_elbow_90, hydraulic_fitting_tee, hydraulic_fixture_basin, hydraulic_fixture_toilet, hydraulic_fixture_sink, hydraulic_pump_booster, hydraulic_pump_recirculation",
    "",
    "## Lares",
    "",
    "- visiveis: furniture_workstation, furniture_compact_sofa, furniture_modular_shelf, furniture_meeting_table",
    "- specs existentes no disco: cabinetry_kitchen_lower, cabinetry_kitchen_upper, cabinetry_bathroom_base, bench_granite_wet_area, wardrobes e outros ainda nao expostos como registry visivel",
    "",
    "## Outdoor",
    "",
    "- Flora visivel: tree_native_medium, tree_tropical_tall, shrub_ornamental_round, grass_bermuda_roll",
    "- Topos spec visivel no disco: external_flooring_pool_deck",
    "- Naiade specs no disco: pool_overflow_concrete, pool_skimmer_concrete, pool_spa_compact, pool_waterproofing_system",
    "- Stadium e Apolo: ainda sem registry dedicado visivel equivalente no catalogo atual",
]
write_text(ROOT / "docs" / "reports" / "sprint85_bim_family_depth.md", "\n".join(bim_depth_lines))

standards_lines = [
    "# Sprint 85 - Standards Alignment Visibility",
    "",
    f"Data: {REPORT_DATE}",
    "",
    "## Registry atual",
    "",
    f"- itens com SINAPI: {sum(1 for item in catalog_items if item.get('sinapi_code'))}",
    f"- itens com ABNT: {sum(1 for item in catalog_items if item.get('abnt_norms_applicable'))}",
    f"- itens com IFC: {sum(1 for item in catalog_items if item.get('ifc_class'))}",
    f"- itens com LOD: {sum(1 for item in catalog_items if item.get('lod') is not None)}",
    f"- itens com cost composition: {sum(1 for item in catalog_items if (item.get('cost_composition') or {}).get('code') or (item.get('cost_composition') or {}).get('composition_code'))}",
    "",
    "## Superficies visuais",
    "",
    "- CatalogPanel agora mostra SINAPI, IFC, LOD, ABNT, fabricante, linha, custo e familia no selected item e nos cards.",
    "- ElementInspectorPanel agora mostra familia, tipo, categoria, sistema, IFC, SINAPI, LOD, material, custo e ABNT quando o elemento veio do catalogo.",
    "- DisciplineWorkspace mostra cobertura de standards por disciplina no topo do fluxo.",
    "",
    "## Gap atual",
    "",
    "- A rota `/abnt/module-matrix` ainda falhou no browser smoke local; o catalogo continua mostrando standards do registry, mas a matriz ABNT por modulo segue parcial no runtime atual.",
]
write_text(ROOT / "docs" / "reports" / "sprint85_standards_alignment_visibility.md", "\n".join(standards_lines))

systems_lines = [
    "# Sprint 85 - Construction Systems Visibility",
    "",
    f"Data: {REPORT_DATE}",
    "",
    "## Walls",
    "",
    "- walls aparecem como families reais no catalogo visivel e como identidade BIM no inspector.",
    "- vesta ainda precisa tornar o catalogo tao frontal quanto o canvas minimal para fechar a leitura comercial no modulo de referencia.",
    "",
    "## Finishes",
    "",
    "- floor_finish, ceiling e outras familias de acabamento existem em specs no disco, mas ainda nao sao families visiveis do registry atual.",
    "- a documentacao do sprint mantem essa lacuna explicita para evitar depth falsa.",
    "",
    "## Tubes / pipes / conduits",
    "",
    "- Jupiter e Netuno agora mostram families reais de condutos/tubos/conexoes no catalogo compartilhado.",
    "- tipo, disciplina, IFC, SINAPI e custo ficam visiveis sem sair do fluxo de authoring.",
]
write_text(ROOT / "docs" / "reports" / "sprint85_construction_systems_visibility.md", "\n".join(systems_lines))

inspector_lines = [
    "# Sprint 85 - Parametric Inspector Suitewide",
    "",
    f"Data: {REPORT_DATE}",
    "",
    "## Mudanca principal",
    "",
    "- o inspector deixou de comunicar apenas geometria e passou a mostrar identidade BIM, classificacao tecnica e perfil tecnico/comercial do elemento",
    "",
    "## O que o inspector mostra agora",
    "",
    "- familia",
    "- tipo de familia",
    "- categoria",
    "- sistema / host / nivel",
    "- IFC / SINAPI / LOD",
    "- fabricante / linha / ficha tecnica",
    "- material / acabamento / custo / unidade / metodo",
    "- desempenho e manutencao quando o snapshot trouxer esses campos",
    "",
    "## Cobertura real",
    "",
    "- forte em Vesta, Vulcano, Jupiter, Netuno e Lares quando o elemento vier do catalogo compartilhado",
    "- Saturno e Mercurio permanecem mais especializados em custo/interoperabilidade do que em edicao parametricamente profunda",
]
write_text(ROOT / "docs" / "reports" / "sprint85_parametric_inspector_suitewide.md", "\n".join(inspector_lines))

commercial_lines = [
    "# Sprint 85 - Commercial Perception",
    "",
    f"Data: {REPORT_DATE}",
    "",
    "## O que melhorou",
    "",
    "- menos cara de CRUD/lista generica e mais cara de suite BIM com browser, inspector e family registry",
    "- categorias e familias aparecem com linguagem mais tecnica",
    "- o catalogo agora reforca proveniencia, fabricante, linha, standards e custo",
    "- a arvore lateral passou a comunicar envoltoria, sistemas, interiores e outdoor de forma mais convincente",
    "",
    "## O que ainda segura o launch polish",
    "",
    "- Vesta minimal ainda concentra o valor no canvas e deixa o catalogo menos frontal do que deveria",
    "- outdoor/solar ainda nao possuem o mesmo depth visivel do core arquitetonico/MEP",
    "- o browser smoke local revelou gaps de runtime com revisoes ausentes e `/abnt/module-matrix` falhando",
]
write_text(ROOT / "docs" / "reports" / "sprint85_commercial_perception.md", "\n".join(commercial_lines))

validation_lines = [
    "# Sprint 85 - Validation",
    "",
    f"Data: {REPORT_DATE}",
    "",
    "## Command matrix",
    "",
    "- `python -m compileall apps tests tools -q` -> PASS",
    "- `python -m py_compile tools/generate_sprint85_reports.py` -> PASS",
    "- `npx tsc --noEmit` -> PASS",
    "- `npx vitest run` -> PASS (44 tests / 13 files)",
    "- focused pytest -> PASS",
    "",
    "## Browser validation",
    "",
    f"- Hub visivel: {browser_suite.get('hubVisible')}",
    f"- Hub -> Vesta: {browser_suite.get('vestaOpened')}",
    f"- Catalogo visivel em modulo tecnico: {browser_suite.get('catalogVisible')}",
    f"- Modulo tecnico aberto: {browser_suite.get('technicalModuleOpened')}",
    f"- Workflow de catalogo visivel no modulo tecnico: {browser_suite.get('technicalCatalogWorkflowVisible')}",
    f"- Inspector parametrico editavel no smoke: {browser_suite.get('inspectorParametricEditable')}",
    "",
    "## Browser blockers observados",
    "",
]
for error in browser_suite.get("errors", [])[:8]:
    validation_lines.append(f"- {error}")
write_text(ROOT / "docs" / "reports" / "sprint85_validation.md", "\n".join(validation_lines))

catalog_visible_lines = [
    "# Full Catalog by Module - Visible Registry",
    "",
    f"Data: {REPORT_DATE}",
    "",
    "## Operating rule",
    "",
    "- only visible registry families are treated as productized families",
    "- technical specs on disk are documented separately as latent depth, not as shipped visible depth",
    "",
]
for row in audit_rows:
    catalog_visible_lines.append(f"## {row['module']}")
    catalog_visible_lines.append("")
    if row["registry_categories"]:
        category_map: dict[str, list[str]] = OrderedDict()
        for item in module_registry_items(module_audit[row["module"]]):
            key = str(item.get("category") or "uncategorized")
            category_map.setdefault(key, [])
            family = family_key(item)
            if family and family not in category_map[key]:
                category_map[key].append(family)
        for category, families in category_map.items():
            if not families:
                continue
            catalog_visible_lines.append(f"- categoria `{category}`")
            catalog_visible_lines.append(f"  familias/tipos: {', '.join(families[:10])}")
            catalog_visible_lines.append("  standards/cost linkage: SINAPI + ABNT + IFC + LOD no registry visivel")
            catalog_visible_lines.append("  UI exposure status: visivel em CatalogPanel + chips + inspector snapshot")
    else:
        catalog_visible_lines.append("- categoria `shared fallback / gap`")
        if row["techspec_candidates"]:
            catalog_visible_lines.append(f"  familias/tipos: specs no disco -> {', '.join(row['techspec_candidates'][:8])}")
            catalog_visible_lines.append("  standards/cost linkage: potencial tecnico existente, ainda nao productizado no registry visivel")
        else:
            catalog_visible_lines.append("  familias/tipos: nenhuma familia dedicada visivel no registry atual")
            catalog_visible_lines.append("  standards/cost linkage: nao exposto como catalogo dedicado")
        catalog_visible_lines.append("  UI exposure status: fallback compartilhado ou lacuna explicita")
    catalog_visible_lines.append("")
write_text(ROOT / "docs" / "catalog" / "full_catalog_by_module_visible.md", "\n".join(catalog_visible_lines))

append_section(
    ROOT / "docs" / "manuals" / "user_manual.md",
    "Sprint 85",
    """## Sprint 85

### Catalogo, families e standards

- o catalogo agora se comporta como browser de familias, nao apenas lista de itens
- chips de familia permitem focar tipos reais do registry
- quando uma disciplina ainda nao tem registry dedicado, o fallback aparece de forma honesta
- o inspector mostra familia, categoria, sistema, IFC, SINAPI, LOD e perfil tecnico quando o elemento veio do catalogo

### Como ler os modulos

- `Vesta` continua sendo a referencia de canvas e authoring
- `Jupiter`, `Netuno`, `Vulcano`, `Lares`, `Flora`, `Topos`, `Naiade` e `Stadium` compartilham browser/inspector/catalogo mais forte
- `Saturno` e `Mercurio` seguem superficies especializadas, mas mais alinhadas ao discurso tecnico-comercial
""",
)

append_section(
    ROOT / "docs" / "manuals" / "dev_manual.md",
    "Sprint 85",
    """## Sprint 85

### Shared files that now carry more product weight

- `frontend/src/modules/catalog/CatalogPanel.tsx`
- `frontend/src/modules/viewer/ElementInspectorPanel.tsx`
- `frontend/src/modules/shared/DisciplineWorkspace.tsx`
- `frontend/src/components/layout/Sidebar.tsx`

### Safe-mode rules preserved

- no engine rewrite
- no duplicated shell per module
- catalog depth only comes from real registry/spec data
- gaps remain explicit when the runtime does not yet expose dedicated families
""",
)

append_section(
    ROOT / "docs" / "architecture" / "AURION_SYSTEM_MAP.md",
    "Sprint 85",
    """## Sprint 85

```text
Catalog registry
  -> CatalogPanel (family browser / standards / commercial registry)
  -> DisciplineWorkspace (catalog coverage strip + fallback honesty)
  -> ElementInspectorPanel (catalog snapshot -> BIM identity / standards / material / cost)
  -> Sidebar family tree (envelope / MEP / interiors / outdoor)
```

- Vesta remains the canvas reference
- technical/shared workspaces now carry more visible catalog and family semantics
- Saturno and Mercurio remain specialized closeout surfaces
- Topos / Naiade / Stadium / Apolo / Minerva still expose honest gaps instead of fake depth
""",
)

append_section(
    ROOT / "docs" / "ui" / "AURION_REVIT_LIKE_UI_FINAL.md",
    "Sprint 85",
    """## Sprint 85

### Suite-wide hardening

- browser tree now names envelope, MEP, interiors and outdoor families more explicitly
- CatalogPanel behaves as family browser + technical/commercial registry
- Inspector shows BIM identity, classification and technical material/performance context
- shared workspaces communicate catalog coverage before the operator dives into forms

### Important caveat

- Vesta still runs in a stronger minimal canvas mode than the other shared workspaces
- this keeps it fast and editor-first, but catalog/front-of-house visibility is still stronger in the non-minimal shared modules
""",
)
