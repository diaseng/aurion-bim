from __future__ import annotations

from copy import deepcopy
from typing import Any, Dict, Iterable, List

from fastapi import APIRouter

from .compliance_registry import build_compliance_summary


router = APIRouter(tags=["system"])


def _module(
    module_id: str,
    *,
    name: str,
    layer: str,
    status: str,
    description: str,
    legacy: bool = False,
    deprecated: bool = False,
    replacement: str | None = None,
    backed_by: Iterable[str] | None = None,
    public_name: str | None = None,
    canonical_product_name: str | None = None,
    implementation_names: Iterable[str] | None = None,
    compatibility_aliases: Iterable[str] | None = None,
    apis: Iterable[str] | None = None,
) -> Dict[str, Any]:
    return {
        "module_id": module_id,
        "name": name,
        "public_name": public_name or name,
        "canonical_product_name": canonical_product_name or public_name or name,
        "layer": layer,
        "status": status,
        "description": description,
        "legacy": legacy,
        "deprecated": deprecated,
        "replacement": replacement,
        "backed_by": [str(item) for item in (backed_by or []) if str(item).strip()],
        "implementation_names": [str(item) for item in (implementation_names or [module_id]) if str(item).strip()],
        "compatibility_aliases": [str(item) for item in (compatibility_aliases or []) if str(item).strip()],
        "apis": [str(item) for item in (apis or []) if str(item).strip()],
        "navigation_primary": layer == "product" and not legacy,
    }


PRODUCT_MODULES: List[Dict[str, Any]] = [
    _module("vesta", name="Vesta", layer="product", status="active", description="Arquitetura BIM autoral."),
    _module("vulcano", name="Vulcano", public_name="Vulcano", canonical_product_name="Vulcano", implementation_names=["vulcano", "structural"], compatibility_aliases=["structural"], layer="product", status="active", description="Camada estrutural revision-aware."),
    _module("netuno", name="Netuno", public_name="Netuno", canonical_product_name="Netuno", implementation_names=["netuno", "hydraulic"], compatibility_aliases=["hydraulic"], layer="product", status="active", description="Camada hidraulica revision-aware."),
    _module("jupiter", name="Jupiter", public_name="Jupiter", canonical_product_name="Jupiter", implementation_names=["jupiter", "electrical"], compatibility_aliases=["electrical"], layer="product", status="active", description="Camada eletrica revision-aware."),
    _module("lares", name="Lares", public_name="Lares", canonical_product_name="Lares", implementation_names=["lares", "interior"], compatibility_aliases=["interior"], layer="product", status="active", description="Camada de interiores revision-aware."),
    _module("naiade", name="Naiade", layer="product", status="active", description="Piscinas, lagos e areas molhadas."),
    _module("topos", name="Topos", layer="product", status="active", description="Terreno, topografia e escavacao."),
    _module("flora", name="Flora", layer="product", status="active", description="Paisagismo, vegetacao e irrigacao."),
    _module("stadium", name="Stadium", layer="product", status="active", description="Quadras, apoio esportivo, equipamentos e iluminacao."),
    _module("apolo", name="Apolo", layer="product", status="active", description="Solar fotovoltaico e handoff energetico para a stack tecnica."),
    _module("saturno", name="Saturno", layer="product", status="active", description="Custo, SINAPI e orcamento 5D."),
    _module("mercurio", name="Mercurio", layer="product", status="active", description="Federacao IFC, interoperabilidade e coordenacao BIM."),
    _module("catalog", name="Catalog", layer="product", status="active", description="Catalogo unificado de familias, assets e presets."),
]

PLATFORM_MODULES: List[Dict[str, Any]] = [
    _module("core", name="Core", public_name="Core", canonical_product_name="Core", implementation_names=["core", "orchestrator"], compatibility_aliases=["admin"], layer="platform", status="active", description="Projetos, autenticacao, autorizacao, readiness e fundacao operacional."),
    _module("kernel", name="Kernel BIM", public_name="Kernel BIM", canonical_product_name="Kernel BIM", implementation_names=["kernel", "kernel bim"], layer="platform", status="active", description="Geometria parametrica, families e constraints compartilhados."),
    _module("editor", name="Editor", public_name="Editor", canonical_product_name="Editor", implementation_names=["editor"], layer="platform", status="active", description="Camada de authoring, viewer editing e inspector contextual."),
    _module("orchestrator", name="Orchestrator", layer="platform", status="active", description="Gateway canonico de projetos e modulos."),
    _module("ifc", name="IFC", public_name="Mercurio IFC", canonical_product_name="Mercurio", implementation_names=["ifc", "mercurio"], layer="platform", status="active", description="Interoperabilidade IFC e manifests revision-aware."),
    _module("knowledge", name="Knowledge", layer="platform", status="active", description="Camada de conhecimento e presets."),
    _module("urban", name="Urban", public_name="Urban", canonical_product_name="Urban", implementation_names=["urban"], layer="platform", status="active", description="Superficie de analise urbana e contexto territorial apoiada por Hermes/Gaia.", backed_by=["hermes", "gaia"]),
    _module("plugins", name="Plugins", public_name="Plugins", canonical_product_name="Plugins", implementation_names=["plugins", "marketplace"], compatibility_aliases=["marketplace"], layer="platform", status="active", description="Marketplace, sandbox e extensoes operacionais com fallback seguro."),
    _module("ai", name="AI", public_name="AI", canonical_product_name="AI", implementation_names=["ai"], layer="platform", status="active", description="Camada AI com Minerva como assistente contextual e Athena como engine complementar.", backed_by=["athena", "minerva"]),
]

LEGACY_MODULES: List[Dict[str, Any]] = [
    _module(
        "structural",
        name="Structural",
        layer="legacy",
        status="partial",
        description="Alias estrutural legado mantido por compatibilidade com contratos antigos.",
        legacy=True,
        deprecated=True,
        replacement="vulcano",
        public_name="Vulcano",
        canonical_product_name="Vulcano",
        implementation_names=["structural"],
    ),
    _module(
        "hydraulic",
        name="Hydraulic",
        layer="legacy",
        status="partial",
        description="Alias hidraulico legado mantido por compatibilidade com contratos antigos.",
        legacy=True,
        deprecated=True,
        replacement="netuno",
        public_name="Netuno",
        canonical_product_name="Netuno",
        implementation_names=["hydraulic"],
    ),
    _module(
        "electrical",
        name="Electrical",
        layer="legacy",
        status="partial",
        description="Alias eletrico legado mantido por compatibilidade com contratos antigos.",
        legacy=True,
        deprecated=True,
        replacement="jupiter",
        public_name="Jupiter",
        canonical_product_name="Jupiter",
        implementation_names=["electrical"],
    ),
    _module(
        "interior",
        name="Interior",
        layer="legacy",
        status="partial",
        description="Alias de interiores legado mantido por compatibilidade com contratos antigos.",
        legacy=True,
        deprecated=True,
        replacement="lares",
        public_name="Lares",
        canonical_product_name="Lares",
        implementation_names=["interior"],
    ),
]

INTERNAL_MODULES: List[Dict[str, Any]] = [
    _module(
        "atlas",
        name="Atlas",
        layer="internal",
        status="active",
        description="Fila operacional de jobs, status e artifacts; funcional para execucao interna, agora exposta como API de execucao.",
        apis=["/atlas/jobs/submit", "/atlas/jobs/{job_id}", "/atlas/jobs/queue", "/atlas/artifacts/{filename}"],
    ),
    _module(
        "chronos",
        name="Chronos",
        layer="internal",
        status="active",
        description="Agendamento tecnico e coordenacao temporal de rotinas; scheduler de plataforma exposto como API.",
        apis=["/chronos/jobs/submit", "/chronos/jobs/{job_id}", "/chronos/jobs/queue", "/chronos/artifacts/{filename}"],
    ),
    _module(
        "hermes",
        name="Hermes",
        layer="internal",
        status="active",
        description="Mensageria, notificacoes e handoff interno entre modulos; camada de eventos de plataforma exposta.",
        apis=["/hermes/jobs/submit", "/hermes/jobs/{job_id}", "/hermes/jobs/queue", "/hermes/artifacts/{filename}"],
    ),
    _module(
        "gaia",
        name="Gaia",
        layer="internal",
        status="active",
        description="Processamento geografico e contexto territorial interno; modulado com datasets e jobs.",
        apis=["/gaia/jobs/submit", "/gaia/jobs/{job_id}", "/gaia/jobs/queue", "/gaia/artifacts/{filename}"],
    ),
    _module("athena", name="Athena", layer="internal", status="active", description="Orquestracao AI de jobs e artifacts."),
    _module("minerva", name="Minerva", layer="internal", status="active", description="Sugestoes AI e review assistido."),
    _module("apollo", name="Apollo", layer="internal", status="partial", description="Engine tecnico/render experimental."),
    _module("poseidon", name="Poseidon", layer="internal", status="partial", description="Engine estrutural interno por jobs."),
    _module(
        "hephaestus",
        name="Hephaestus",
        layer="internal",
        status="active",
        description="Engine construtivo interno por jobs com detailing real de saida; interface de processamento e artefatos.",
        apis=["/hephaestus/jobs/submit", "/hephaestus/jobs/{job_id}", "/hephaestus/jobs/queue", "/hephaestus/artifacts/{filename}"],
    ),
]


def build_module_registry() -> Dict[str, Any]:
    product_modules = deepcopy(PRODUCT_MODULES)
    platform_modules = deepcopy(PLATFORM_MODULES)
    legacy_modules = deepcopy(LEGACY_MODULES)
    internal_modules = deepcopy(INTERNAL_MODULES)
    all_modules = product_modules + platform_modules + legacy_modules + internal_modules
    for item in all_modules:
        compliance = build_compliance_summary(item.get("module_id"))
        item.update({key: value for key, value in compliance.items() if key != "module_id"})
    return {
        "product_modules": product_modules,
        "platform_modules": platform_modules,
        "legacy_modules": legacy_modules,
        "internal_modules": internal_modules,
        "all_modules": all_modules,
        "counts": {
            "product": len(product_modules),
            "platform": len(platform_modules),
            "legacy": len(legacy_modules),
            "internal": len(internal_modules),
            "total": len(all_modules),
        },
    }


def get_module_definition(module_id: str) -> Dict[str, Any]:
    normalized = str(module_id or "").strip().lower()
    registry = build_module_registry()
    for item in registry["all_modules"]:
        if str(item.get("module_id") or "").strip().lower() == normalized:
            return item
        if str(item.get("public_name") or "").strip().lower() == normalized:
            return item
        if str(item.get("canonical_product_name") or "").strip().lower() == normalized:
            return item
    for item in registry["all_modules"]:
        aliases = [str(alias).strip().lower() for alias in item.get("compatibility_aliases") or []]
        implementation_names = [str(alias).strip().lower() for alias in item.get("implementation_names") or []]
        if normalized in aliases or normalized in implementation_names:
            return item
    raise ValueError(f"Module {module_id} not found")


@router.get("/system/modules")
def system_modules_get():
    registry = build_module_registry()
    legacy_frontend_view: list[Dict[str, Any]] = []
    for legacy_item in registry["legacy_modules"]:
        replacement_id = str(legacy_item.get("replacement") or "").strip().lower()
        if not replacement_id:
            legacy_frontend_view.append(deepcopy(legacy_item))
            continue
        replacement = deepcopy(get_module_definition(replacement_id))
        replacement["legacy_alias"] = legacy_item["module_id"]
        replacement["legacy"] = True
        replacement["deprecated"] = bool(legacy_item.get("deprecated"))
        replacement["replacement"] = replacement_id
        legacy_frontend_view.append(replacement)
    return {
        **registry,
        "legacy_modules": legacy_frontend_view,
        "primary_navigation": [
            item["module_id"]
            for item in registry["product_modules"]
            if not bool(item.get("legacy"))
        ],
    }


@router.get("/system/modules/{module_id}/compliance")
def system_module_compliance(module_id: str):
    definition = get_module_definition(module_id)
    return {
        "ok": True,
        "module": definition,
        "compliance": build_compliance_summary(module_id),
    }
