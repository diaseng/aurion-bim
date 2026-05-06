#!/usr/bin/env python3
"""
Extract FastAPI endpoints from source code and generate canonical Codex artifacts.

This script performs static AST-based extraction. It does not import app modules,
so it is safe to run offline and in CI.
"""

from __future__ import annotations

import argparse
import ast
import json
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import DefaultDict

HTTP_METHODS = {"get", "post", "put", "delete", "patch", "options", "head"}
DOMAIN_ORDER = [
    "runtime",
    "admin",
    "plugins",
    "simulation",
    "projects",
    "registry",
    "ai",
    "urban",
    "engines",
]
DOMAIN_FILES = {
    "runtime": "runtime_endpoints.md",
    "admin": "admin_endpoints.md",
    "plugins": "plugins_endpoints.md",
    "simulation": "simulation_endpoints.md",
    "projects": "projects_endpoints.md",
    "registry": "registry_endpoints.md",
    "ai": "ai_endpoints.md",
    "urban": "urban_endpoints.md",
    "engines": "engines_endpoints.md",
}

ENGINE_MODULE_HINTS = {
    "apollo",
    "apolo",
    "athena",
    "atlas",
    "chronos",
    "flora",
    "gaia",
    "hephaestus",
    "hermes",
    "jupiter",
    "lares",
    "mercurio",
    "minerva",
    "naiade",
    "netuno",
    "poseidon",
    "saturno",
    "stadium",
    "topos",
    "vesta",
    "vulcano",
    "_engine_template",
    "_template",
}


@dataclass
class RawEndpoint:
    method: str
    path: str
    file: str
    line: int
    source_target: str
    source_module: str
    domain: str


class FastAPIFileExtractor(ast.NodeVisitor):
    def __init__(self, file_path: Path, repo_root: Path) -> None:
        self.file_path = file_path
        self.repo_root = repo_root
        self.rel_file = file_path.relative_to(repo_root).as_posix()
        self.module_name = self._infer_module_name()

        self.constants: dict[str, str] = {}
        self.router_prefix: dict[str, str] = {}
        self.app_vars: set[str] = set()
        self.includes: DefaultDict[str, list[tuple[str, str]]] = defaultdict(list)
        self.route_specs: list[dict[str, object]] = []

    def _infer_module_name(self) -> str:
        rel_parts = self.file_path.relative_to(self.repo_root).parts
        if len(rel_parts) >= 2 and rel_parts[0] == "apps":
            return rel_parts[1]
        return "unknown"

    def extract(self) -> list[RawEndpoint]:
        source = self.file_path.read_text(encoding="utf-8", errors="replace")
        tree = ast.parse(source, filename=str(self.file_path))
        self.visit(tree)

        full_prefixes = self._compute_target_prefixes()
        extracted: list[RawEndpoint] = []
        for spec in self.route_specs:
            target = str(spec["target"])
            base_path = _join_paths(self.router_prefix.get(target, ""), str(spec["path"]))
            target_prefixes = full_prefixes.get(target, {""})
            for target_prefix in target_prefixes:
                full_path = _join_paths(target_prefix, base_path)
                if not full_path:
                    continue
                extracted.append(
                    RawEndpoint(
                        method=str(spec["method"]),
                        path=full_path,
                        file=self.rel_file,
                        line=int(spec["line"]),
                        source_target=target,
                        source_module=self.module_name,
                        domain=classify_domain(full_path, self.module_name, self.rel_file),
                    )
                )
        return extracted

    def visit_Assign(self, node: ast.Assign) -> None:
        value = node.value
        for target in node.targets:
            if not isinstance(target, ast.Name):
                continue
            maybe_string = self._resolve_string(value)
            if maybe_string is not None:
                self.constants[target.id] = maybe_string

            if isinstance(value, ast.Call):
                func_name = _call_name(value.func)
                if func_name == "FastAPI":
                    self.app_vars.add(target.id)
                elif func_name == "APIRouter":
                    prefix = self._extract_keyword_string(value.keywords, "prefix") or ""
                    self.router_prefix[target.id] = _normalize_path(prefix)
        self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        target = node.target
        value = node.value
        if isinstance(target, ast.Name) and value is not None:
            maybe_string = self._resolve_string(value)
            if maybe_string is not None:
                self.constants[target.id] = maybe_string

            if isinstance(value, ast.Call):
                func_name = _call_name(value.func)
                if func_name == "FastAPI":
                    self.app_vars.add(target.id)
                elif func_name == "APIRouter":
                    prefix = self._extract_keyword_string(value.keywords, "prefix") or ""
                    self.router_prefix[target.id] = _normalize_path(prefix)
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        if isinstance(node.func, ast.Attribute) and node.func.attr == "include_router":
            parent_name = _name_of(node.func.value)
            child_name = _name_of(node.args[0]) if node.args else ""
            include_prefix = self._extract_keyword_string(node.keywords, "prefix") or ""
            if parent_name and child_name:
                self.includes[parent_name].append((child_name, _normalize_path(include_prefix)))
        self.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._extract_routes_from_decorators(node.decorator_list, node.lineno)
        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._extract_routes_from_decorators(node.decorator_list, node.lineno)
        self.generic_visit(node)

    def _extract_routes_from_decorators(
        self, decorators: list[ast.expr], lineno: int
    ) -> None:
        for decorator in decorators:
            if not isinstance(decorator, ast.Call):
                continue
            if not isinstance(decorator.func, ast.Attribute):
                continue

            decorator_name = decorator.func.attr.lower()
            target = _name_of(decorator.func.value)
            if not target:
                continue

            methods: list[str] = []
            if decorator_name in HTTP_METHODS:
                methods = [decorator_name.upper()]
            elif decorator_name == "api_route":
                methods = self._extract_api_route_methods(decorator) or ["GET"]
            else:
                continue

            route_path = self._extract_route_path(decorator)
            if not route_path:
                continue

            for method in methods:
                self.route_specs.append(
                    {
                        "target": target,
                        "method": method,
                        "path": _normalize_path(route_path),
                        "line": lineno,
                    }
                )

    def _extract_api_route_methods(self, decorator: ast.Call) -> list[str]:
        for keyword in decorator.keywords:
            if keyword.arg != "methods":
                continue
            value = keyword.value
            if isinstance(value, (ast.List, ast.Tuple, ast.Set)):
                methods: list[str] = []
                for item in value.elts:
                    method = self._resolve_string(item)
                    if method:
                        methods.append(method.upper())
                return methods
        return []

    def _extract_route_path(self, decorator: ast.Call) -> str:
        if decorator.args:
            path = self._resolve_string(decorator.args[0])
            if path is not None:
                return path
        for keyword in decorator.keywords:
            if keyword.arg == "path":
                path = self._resolve_string(keyword.value)
                if path is not None:
                    return path
        return ""

    def _extract_keyword_string(
        self, keywords: list[ast.keyword], key: str
    ) -> str | None:
        for keyword in keywords:
            if keyword.arg == key:
                return self._resolve_string(keyword.value)
        return None

    def _resolve_string(self, node: ast.AST | None) -> str | None:
        if node is None:
            return None
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return node.value
        if isinstance(node, ast.Name):
            return self.constants.get(node.id, f"{{{node.id}}}")
        if isinstance(node, ast.JoinedStr):
            parts: list[str] = []
            for value in node.values:
                if isinstance(value, ast.Constant) and isinstance(value.value, str):
                    parts.append(value.value)
                elif isinstance(value, ast.FormattedValue):
                    parts.append(self._resolve_formatted_value(value.value))
            return "".join(parts)
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            left = self._resolve_string(node.left)
            right = self._resolve_string(node.right)
            if left is not None and right is not None:
                return left + right
        return None

    def _resolve_formatted_value(self, node: ast.AST) -> str:
        if isinstance(node, ast.Name):
            return self.constants.get(node.id, f"{{{node.id}}}")
        if isinstance(node, ast.Constant):
            return str(node.value)
        if isinstance(node, ast.Attribute):
            base = _name_of(node.value) or "value"
            return f"{{{base}.{node.attr}}}"
        fallback = ast.dump(node, annotate_fields=False)
        return f"{{{fallback}}}"

    def _compute_target_prefixes(self) -> dict[str, set[str]]:
        targets: set[str] = set(self.router_prefix)
        targets.update(self.includes.keys())
        targets.update(self.app_vars)
        for include_list in self.includes.values():
            for child, _ in include_list:
                targets.add(child)
        for route in self.route_specs:
            targets.add(str(route["target"]))
        if not targets:
            return {}

        roots = set(self.app_vars) or {"app"}
        prefixes: dict[str, set[str]] = {target: set() for target in targets}
        for root in roots:
            if root in prefixes:
                prefixes[root].add("")

        changed = True
        while changed:
            changed = False
            for parent, include_list in self.includes.items():
                if parent not in prefixes:
                    continue
                parent_prefixes = prefixes[parent] or {""}
                for child, include_prefix in include_list:
                    current = prefixes.setdefault(child, set())
                    for parent_prefix in parent_prefixes:
                        candidate = _join_paths(parent_prefix, include_prefix)
                        if candidate not in current:
                            current.add(candidate)
                            changed = True

        for target in targets:
            if not prefixes.get(target):
                prefixes[target] = {""}
        return prefixes


def _name_of(node: ast.AST | None) -> str:
    if node is None:
        return ""
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        left = _name_of(node.value)
        return f"{left}.{node.attr}" if left else node.attr
    return ""


def _call_name(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return ""


def _normalize_path(path: str) -> str:
    cleaned = path.strip()
    if not cleaned:
        return ""
    if not cleaned.startswith("/"):
        cleaned = "/" + cleaned
    while "//" in cleaned:
        cleaned = cleaned.replace("//", "/")
    return cleaned


def _join_paths(prefix: str, path: str) -> str:
    p1 = _normalize_path(prefix)
    p2 = _normalize_path(path)
    if p1 in {"", "/"} and p2 in {"", "/"}:
        return "/"
    if p1 in {"", "/"}:
        return p2 or "/"
    if p2 in {"", "/"}:
        return p1
    return _normalize_path(p1.rstrip("/") + "/" + p2.lstrip("/"))


def classify_domain(path: str, module_name: str, rel_file: str) -> str:
    normalized = _normalize_path(path)
    lowered_path = normalized.lower()
    lowered_module = module_name.lower()
    lowered_file = rel_file.lower()

    if lowered_path.startswith("/admin"):
        return "admin"
    if lowered_path.startswith("/plugins"):
        return "plugins"
    if lowered_path.startswith("/simulation"):
        return "simulation"
    if lowered_path.startswith("/projects"):
        return "projects"
    if lowered_path.startswith("/registry") or lowered_path.startswith("/engines"):
        return "registry"
    if lowered_path.startswith("/api/health/engines"):
        return "registry"
    if lowered_module in {"ai"} or "/minerva/" in lowered_path or lowered_path.startswith("/minerva"):
        return "ai"
    if lowered_module == "urban" or lowered_path.startswith("/urban"):
        return "urban"
    if lowered_module in ENGINE_MODULE_HINTS:
        return "engines"
    if "engine_" in Path(lowered_file).name:
        return "engines"
    return "runtime"


def discover_python_files(apps_dir: Path) -> list[Path]:
    return sorted(apps_dir.rglob("*.py"))


def aggregate_endpoints(raw_endpoints: list[RawEndpoint]) -> list[dict[str, object]]:
    bucket: dict[tuple[str, str], dict[str, object]] = {}
    for endpoint in raw_endpoints:
        key = (endpoint.method, endpoint.path)
        entry = bucket.get(key)
        if entry is None:
            entry = {
                "method": endpoint.method,
                "path": endpoint.path,
                "domain_candidates": Counter([endpoint.domain]),
                "modules": {endpoint.source_module},
                "files": {(endpoint.file, endpoint.line)},
                "sources": [(endpoint.file, endpoint.line, endpoint.source_target)],
            }
            bucket[key] = entry
            continue
        entry["domain_candidates"].update([endpoint.domain])  # type: ignore[arg-type]
        entry["modules"].add(endpoint.source_module)  # type: ignore[call-arg]
        entry["files"].add((endpoint.file, endpoint.line))  # type: ignore[call-arg]
        entry["sources"].append((endpoint.file, endpoint.line, endpoint.source_target))  # type: ignore[call-arg]

    result: list[dict[str, object]] = []
    for _, entry in bucket.items():
        domain_counter: Counter[str] = entry["domain_candidates"]  # type: ignore[assignment]
        top_domain = domain_counter.most_common(1)[0][0]
        files_sorted = sorted(entry["files"], key=lambda item: (item[0], item[1]))  # type: ignore[arg-type]
        primary_file, primary_line = files_sorted[0]
        result.append(
            {
                "method": entry["method"],
                "path": entry["path"],
                "domain": top_domain,
                "module": top_domain,
                "source_module": sorted(entry["modules"])[0],  # type: ignore[arg-type]
                "file": primary_file,
                "line": primary_line,
                "source_files": [f"{f}:{line}" for f, line in files_sorted],
                "occurrences": len(files_sorted),
            }
        )

    result.sort(
        key=lambda item: (
            DOMAIN_ORDER.index(str(item["domain"]))
            if str(item["domain"]) in DOMAIN_ORDER
            else len(DOMAIN_ORDER),
            str(item["path"]),
            str(item["method"]),
        )
    )
    return result


def write_markdown_reports(
    endpoints: list[dict[str, object]], output_dir: Path, generated_at: str
) -> None:
    grouped: DefaultDict[str, list[dict[str, object]]] = defaultdict(list)
    for endpoint in endpoints:
        grouped[str(endpoint["domain"])].append(endpoint)

    output_dir.mkdir(parents=True, exist_ok=True)
    for domain in DOMAIN_ORDER:
        file_name = DOMAIN_FILES[domain]
        domain_endpoints = grouped.get(domain, [])
        lines = [
            f"# {domain.upper()} endpoints",
            "",
            f"Generated at: {generated_at}",
            f"Total unique endpoints: {len(domain_endpoints)}",
            "",
            "| Method | Path | Module | Source file | Occurrences |",
            "|---|---|---|---|---|",
        ]
        for endpoint in domain_endpoints:
            lines.append(
                "| {method} | `{path}` | {module} | `{file}:{line}` | {occ} |".format(
                    method=endpoint["method"],
                    path=endpoint["path"],
                    module=endpoint["module"],
                    file=endpoint["file"],
                    line=endpoint["line"],
                    occ=endpoint["occurrences"],
                )
            )
        if not domain_endpoints:
            lines.append("| - | - | - | - | - |")
        lines.append("")
        lines.append("> Source of truth: code in `apps/**` extracted by `tools/extract_fastapi_endpoints.py`.")
        lines.append("")
        (output_dir / file_name).write_text("\n".join(lines), encoding="utf-8")


def write_summary_markdown(
    endpoints: list[dict[str, object]],
    output_dir: Path,
    generated_at: str,
    apps_dir: Path,
    output_json: Path,
) -> None:
    counts = Counter(str(endpoint["domain"]) for endpoint in endpoints)
    lines = [
        "# CODEX generated endpoints",
        "",
        f"Generated at: {generated_at}",
        f"Source scanned: `{apps_dir.as_posix()}`",
        f"JSON artifact: `{output_json.as_posix()}`",
        "",
        "## Domain counts",
        "",
        "| Domain | Count |",
        "|---|---|",
    ]
    for domain in DOMAIN_ORDER:
        lines.append(f"| {domain} | {counts.get(domain, 0)} |")

    lines.extend(
        [
            "",
            "## Generated files",
            "",
            "- `runtime_endpoints.md`",
            "- `admin_endpoints.md`",
            "- `plugins_endpoints.md`",
            "- `simulation_endpoints.md`",
            "- `projects_endpoints.md`",
            "- `registry_endpoints.md`",
            "- `ai_endpoints.md`",
            "- `urban_endpoints.md`",
            "- `engines_endpoints.md`",
            "",
        ]
    )
    (output_dir / "README.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract FastAPI endpoints from apps/**")
    parser.add_argument(
        "--apps-dir",
        default="apps",
        help="Directory containing FastAPI source files (default: apps)",
    )
    parser.add_argument(
        "--output-json",
        default="docs/codex/GERADO/fastapi_endpoints.json",
        help="Path to output JSON (default: docs/codex/GERADO/fastapi_endpoints.json)",
    )
    parser.add_argument(
        "--output-dir",
        default="docs/codex/GERADO",
        help="Directory for markdown files (default: docs/codex/GERADO)",
    )
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parents[1]
    apps_dir = (repo_root / args.apps_dir).resolve()
    output_json = (repo_root / args.output_json).resolve()
    output_dir = (repo_root / args.output_dir).resolve()

    if not apps_dir.exists():
        raise SystemExit(f"apps directory not found: {apps_dir}")

    raw_endpoints: list[RawEndpoint] = []
    for py_file in discover_python_files(apps_dir):
        extractor = FastAPIFileExtractor(py_file, repo_root)
        try:
            raw_endpoints.extend(extractor.extract())
        except SyntaxError as exc:
            # Keep extraction deterministic and fail-safe for CI visibility.
            raise SystemExit(f"Failed to parse {py_file}: {exc}") from exc

    unique_endpoints = aggregate_endpoints(raw_endpoints)
    counts = Counter(str(item["domain"]) for item in unique_endpoints)
    generated_at = datetime.now(timezone.utc).isoformat()

    payload = {
        "generated_at": generated_at,
        "source_root": apps_dir.relative_to(repo_root).as_posix(),
        "total_unique_endpoints": len(unique_endpoints),
        "domain_counts": {domain: counts.get(domain, 0) for domain in DOMAIN_ORDER},
        "endpoints": unique_endpoints,
    }

    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    write_markdown_reports(unique_endpoints, output_dir, generated_at)
    write_summary_markdown(unique_endpoints, output_dir, generated_at, apps_dir, output_json)

    print(f"[extract] unique_endpoints={len(unique_endpoints)}")
    for domain in DOMAIN_ORDER:
        print(f"[extract] {domain}={counts.get(domain, 0)}")
    print(f"[extract] json={output_json.relative_to(repo_root).as_posix()}")
    print(f"[extract] docs_dir={output_dir.relative_to(repo_root).as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
