# tools/pipeline_audit.py

import os
import re
import json
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parents[1]

REPORT = {
    "timestamp": datetime.now().isoformat(),
    "root": str(ROOT),
    "violations": [],
    "warnings": [],
    "structure": {},
    "summary": {}
}

# -------------------------
# CONFIGURAÇÕES DO PIPELINE
# -------------------------

EXPECTED_ENGINES = ["vesta", "saturno", "minerva", "topos"]
EXPECTED_CORE = [
    "apps/backend_orchestrator",
    "shared/registry.json"
]

ENGINE_PORTS = {
    "vesta": "7011",
    "saturno": "7012",
    "topos": "7013",
    "minerva": "7000"
}

# -------------------------
# UTIL
# -------------------------

def record_violation(msg, path=None):
    REPORT["violations"].append({
        "message": msg,
        "file": str(path) if path else None
    })

def record_warning(msg, path=None):
    REPORT["warnings"].append({
        "message": msg,
        "file": str(path) if path else None
    })

# -------------------------
# 1) Estrutura obrigatória
# -------------------------

for engine in EXPECTED_ENGINES:
    path = ROOT / "engines" / engine
    REPORT["structure"][engine] = path.exists()
    if not path.exists():
        record_violation(f"Engine ausente: {engine}")

for core in EXPECTED_CORE:
    path = ROOT / core
    if not path.exists():
        record_violation(f"Componente obrigatório ausente: {core}")

# -------------------------
# 2) Escanear arquivos
# -------------------------

py_files = list(ROOT.rglob("*.py"))

for file in py_files:
    try:
        content = file.read_text(encoding="utf-8", errors="ignore")
    except:
        continue

    # FRONTEND chamando engine direto
    if "apps/frontend" in str(file):
        for engine, port in ENGINE_PORTS.items():
            if port in content:
                record_violation(
                    f"Frontend chamando engine direto na porta {port} (deveria usar backend_orchestrator)",
                    file
                )

    # Engines chamando outras engines
    if "engines" in str(file):
        for engine in EXPECTED_ENGINES:
            if f"engines.{engine}" in content and engine not in str(file):
                record_warning(
                    f"Engine pode estar chamando outra engine diretamente: {engine}",
                    file
                )

    # Hardcoded localhost
    if "127.0.0.1" in content:
        record_warning("Uso de localhost hardcoded detectado", file)

    # Escrita fora de out/
    write_patterns = re.findall(r"open\((.*?)\,", content)
    for w in write_patterns:
        if "out" not in w and "specs" not in w:
            record_warning("Possível escrita fora da pasta out/", file)

# -------------------------
# 3) Checar specs
# -------------------------

for engine in EXPECTED_ENGINES:
    spec_path = ROOT / "engines" / engine / "specs"
    if spec_path.exists():
        files = list(spec_path.glob("*"))
        REPORT["structure"][f"{engine}_spec_count"] = len(files)
    else:
        record_warning(f"{engine} não possui pasta specs")

# -------------------------
# 4) Checar registry
# -------------------------

registry = ROOT / "shared" / "registry.json"
if registry.exists():
    try:
        data = json.loads(registry.read_text())
        REPORT["structure"]["registry_entries"] = len(data.get("entries", []))
    except:
        record_warning("registry.json inválido")

# -------------------------
# RESUMO
# -------------------------

REPORT["summary"] = {
    "violations_count": len(REPORT["violations"]),
    "warnings_count": len(REPORT["warnings"]),
    "files_scanned": len(py_files)
}

# -------------------------
# GERAR RELATÓRIO
# -------------------------

out_dir = ROOT / "out" / "audit"
out_dir.mkdir(parents=True, exist_ok=True)

json_path = out_dir / "pipeline_audit.json"
txt_path = out_dir / "pipeline_audit.txt"

json_path.write_text(json.dumps(REPORT, indent=2, ensure_ascii=False))

with open(txt_path, "w", encoding="utf-8") as f:
    f.write("=== AURION BIM PIPELINE AUDIT ===\n\n")
    f.write(json.dumps(REPORT["summary"], indent=2))
    f.write("\n\nVIOLAÇÕES:\n")
    for v in REPORT["violations"]:
        f.write(f"- {v}\n")
    f.write("\nWARNINGS:\n")
    for w in REPORT["warnings"]:
        f.write(f"- {w}\n")

print("\n✔ Auditoria concluída.")
print("Relatórios gerados em:")
print("  ", json_path)
print("  ", txt_path)