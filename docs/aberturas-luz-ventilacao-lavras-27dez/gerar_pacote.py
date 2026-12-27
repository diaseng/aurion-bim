#!/usr/bin/env python3
"""Gera pacote/ (quadro MD+CSV, PDF A4 ensaio, manifesto) do golden case."""
import csv, hashlib, io, json, os
import aurion_aberturas_lavras as A

BASE = os.path.dirname(os.path.abspath(__file__))
PAC = os.path.join(BASE, "pacote")
os.makedirs(PAC, exist_ok=True)
m = A.golden_case()
v, linhas = A.veredito(m), A.avaliar(m)

arquivos = {}
def gravar(nome, dados):
    caminho = os.path.join(PAC, nome)
    modo = "wb" if isinstance(dados, bytes) else "w"
    with open(caminho, modo) as f:
        f.write(dados)
    bruto = dados if isinstance(dados, bytes) else dados.encode()
    arquivos[nome] = hashlib.sha256(bruto).hexdigest()

gravar("quadro-aberturas-luz-ventilacao.md", A.quadro_markdown(m))

buf = io.StringIO()
w = csv.writer(buf, delimiter=";")
w.writerow(["ambiente", "classe", "piso_m2", "aberturas_declaradas",
            "area_bruta_exterior_m2", "area_efetiva_declarada_m2",
            "razao_premissa", "area_exigida_premissa_m2", "deficit_m2", "estado"])
for l in linhas:
    w.writerow([l["ambiente"], l["classe"], l["piso_m2"], l["aberturas_declaradas"],
                l["area_bruta_exterior_m2"], l["area_efetiva_declarada_m2"],
                l["razao_premissa"], l["area_exigida_premissa_m2"],
                l["deficit_m2"], l["estado"]])
gravar("quadro-aberturas-luz-ventilacao.csv", buf.getvalue())

# PDF A4 de ensaio (A4 não é protocolo físico em Lavras — físico é A1/A0).
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

rot = {"atende_premissa": "atende premissa", "abaixo_premissa": "ABAIXO",
       "sem_criterio": "SEM CRITÉRIO", "nao_aplicavel": "não aplicável",
       "parcial_mecanica_declarada": "parcial (mec. declarada)"}
pdf_path = os.path.join(PAC, "aberturas-luz-ventilacao-ensaio-A4.pdf")
with PdfPages(pdf_path) as pdf:
    fig, ax = plt.subplots(figsize=(8.27, 11.69))
    ax.axis("off")
    ax.text(0.06, 0.96, "Aberturas / luz-ventilação por ambiente — ensaio",
            fontsize=14, weight="bold", va="top")
    ax.text(0.06, 0.925,
            f"{m['titulo']} · {m['municipio']} · {m['data']} · rev. {m['revisao']}\n"
            f"Status: {m['prefeitura']['status']} · RT assinados: {m['rt']['assinados']}\n"
            f"Hash do modelo: {v['hash_modelo_sha256'][:16]}…\n"
            f"Veredito: {v['veredito']}",
            fontsize=8.5, va="top")
    celulas = [[l["ambiente"], f"{l['piso_m2']:.2f}", str(l["aberturas_declaradas"]),
                f"{l['area_efetiva_declarada_m2']:.2f}",
                "—" if l["area_exigida_premissa_m2"] is None
                else f"{l['area_exigida_premissa_m2']:.2f}",
                "—" if l["deficit_m2"] is None else f"{l['deficit_m2']:.2f}",
                rot[l["estado"]]] for l in linhas]
    tab = ax.table(cellText=celulas,
                   colLabels=["Ambiente", "Piso m²", "Abert.", "Efetiva m²",
                              "Exigida prem. m²", "Déficit m²", "Estado"],
                   loc="upper center", bbox=[0.04, 0.42, 0.92, 0.42],
                   colWidths=[0.22,0.11,0.09,0.13,0.16,0.11,0.18], cellLoc="center")
    tab.auto_set_font_size(False); tab.set_fontsize(8)
    notas = [f"- {l['ambiente']}: {n}." for l in linhas for n in l["notas"]]
    ax.text(0.06, 0.40,
            "Critério: premissa de ensaio declarada (portfólio Unilavras 2023, fonte\nsecundária; LC 425/2021 sem razão numérica localizada).\n\n" + "\n".join(notas) +
            "\n\nLC 425/2021 (PAS) exige indicar as aberturas; razão numérica não "
            "localizada\nno texto oficial consultado em 27/12/2026 — premissa "
            "declarada, não lei.\nSem preço: SINAPI confirmado 0/147. Software é "
            "ferramenta; veredito é do RT\nhabilitado e da autoridade competente. "
            "A4 é ensaio — protocolo físico é A1/A0.",
            fontsize=8, va="top")
    pdf.savefig(fig); plt.close(fig)
with open(pdf_path, "rb") as f:
    arquivos[os.path.basename(pdf_path)] = hashlib.sha256(f.read()).hexdigest()

manifesto = {"modelo_hash_sha256": v["hash_modelo_sha256"], "veredito": v,
             "arquivos_sha256": arquivos,
             "sinapi_confirmado": "0/147", "rt_assinados": "0/21",
             "preco_no_pacote": None}
gravar("manifesto.json", json.dumps(manifesto, ensure_ascii=False, indent=2) + "\n")
with open(os.path.join(BASE, "estado.json"), "w") as f:
    json.dump({"veredito": v, "linhas": linhas}, f, ensure_ascii=False, indent=2)
print(json.dumps({"veredito": v["veredito"], "bloqueantes": v["bloqueantes"],
                  "parciais": v["parciais"], "arquivos": sorted(arquivos)},
                 ensure_ascii=False))
