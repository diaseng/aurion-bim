# clone_and_scan_legal_repo.py
"""
Clona repositório GitLab privado e faz varredura dos assets visuais.
Salva um relatório JSON e TXT com localização de logos, cores e arquivos gráficos.
"""

import os, sys, subprocess
from pathlib import Path
import json

# CONFIGURAÇÃO
REPO_URL = "https://gitlab.com/engcleber10/aurion-bim-legal.git"
# Se usar token: https://oauth2:TOKEN@gitlab.com/engcleber10/aurion-bim-legal.git
TOKEN = os.environ.get("GITLAB_TOKEN", None)

# Onde clonar
DEST = Path(__file__).resolve().parents[1] / "aurion-bim-legal-clone"

REPORT_DIR = Path(__file__).resolve().parents[1] / "out" / "legal_repo_scan"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

def clone_repo():
    if DEST.exists():
        print(f"[! Alerta] Diretório já existe: {DEST}")
        print("[i] Pulando clone...")
        return

    # Monta URL autenticada se houver token
    url = REPO_URL
    if TOKEN:
        url = url.replace("https://", f"https://oauth2:{TOKEN}@")

    print(f"[+] Clonando {url}")
    subprocess.run(["git", "clone", url, str(DEST)], check=True)
    print(f"[+] Clone concluído")

def scan_files():
    data = {
        "images": [],
        "css_files": [],
        "svgs": [],
        "palettes": [],
        "logos": []
    }

    for p in DEST.rglob("*"):
        # arquivos de imagem
        if p.suffix.lower() in [".png", ".jpg", ".jpeg", ".webp", ".gif"]:
            data["images"].append(str(p))
            # Identifica logos por nome
            if "logo" in p.name.lower():
                data["logos"].append(str(p))

        # arquivos vetoriais
        if p.suffix.lower() in [".svg"]:
            data["svgs"].append(str(p))
            if "logo" in p.name.lower():
                data["logos"].append(str(p))

        # CSS / SCSS
        if p.suffix.lower() in [".css", ".scss"]:
            data["css_files"].append(str(p))

        # Paletas de cor JSON / CONFIG (procura por keys padrão)
        if p.suffix.lower() in [".json"]:
            txt = p.read_text(encoding="utf-8", errors="ignore")
            if '"color"' in txt or '"palette"' in txt or "#"+p.name.lower() in txt:
                data["palettes"].append(str(p))

    return data

def save_reports(data):
    json_path = REPORT_DIR / "legal_repo_assets.json"
    txt_path = REPORT_DIR / "legal_repo_assets.txt"

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    with open(txt_path, "w", encoding="utf-8") as f:
        for key, items in data.items():
            f.write(f"== {key.upper()} ==\n")
            for i in items:
                f.write(i + "\n")
            f.write("\n")

    print(f"[+] Relatório JSON: {json_path}")
    print(f"[+] Relatório TXT: {txt_path}")


def main():
    try:
        clone_repo()
    except Exception as e:
        print("[! Erro no clone]", e)
        sys.exit(1)

    print("[+] Escaneando arquivos...")
    results = scan_files()

    save_reports(results)
    print("[✔] Varredura concluída.")

if __name__ == "__main__":
    main()