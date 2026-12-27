#!/usr/bin/env python3
"""Gera pacote/ (DXF + quadro MD + PDF A4 ensaio relendo o DXF + manifesto)."""
import hashlib, json, os
import aurion_dxf_lavras as D

BASE = os.path.dirname(os.path.abspath(__file__))
PAC = os.path.join(BASE, "pacote")
os.makedirs(PAC, exist_ok=True)
m = D.golden_case()
v = D.veredito(m)
dxf, rec = D.gerar_dxf(m)
assert dxf and not rec, rec

arquivos = {}
def gravar(nome, dados):
    with open(os.path.join(PAC, nome), "wb" if isinstance(dados, bytes) else "w") as f:
        f.write(dados)
    bruto = dados if isinstance(dados, bytes) else dados.encode()
    arquivos[nome] = hashlib.sha256(bruto).hexdigest()

gravar("aurion-implantacao-lavras-ensaio.dxf", dxf)
gravar("quadro-exportacao-dxf.md", D.quadro_markdown(m))

# PDF A4 de ensaio desenhado a partir do DXF RELIDO (prova round-trip visual;
# A4 não é protocolo físico em Lavras — físico é A1/A0, LC 425/2021).
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Polygon as MplPolygon

info = D.analisar_dxf(dxf)
CORES = {"LOTE": "black", "EDIFICACAO": "#666666", "VAGA": "#c55a11",
         "CONFLITO": "#c00000", "ACESSO_REBAIXAMENTO": "#c00000",
         "COTAS": "#548235", "SELO_GENERICO": "black",
         "PREFEITURA_NAO_APROVADO": "#c00000", "TEXTO": "black"}

pdf_path = os.path.join(PAC, "dxf-exportacao-ensaio-A4.pdf")
with PdfPages(pdf_path) as pdf:
    fig, ax = plt.subplots(figsize=(8.27, 11.69)); ax.axis("off")
    d = v["dxf"]
    ax.text(0.06, 0.96, "Exportação DXF das peças — ensaio relido",
            fontsize=14, weight="bold", va="top")
    ax.text(0.06, 0.925,
            f"{m['titulo']} · {m['municipio']} · {m['data']} · rev. {m['revisao']}\n"
            f"Status: {m['prefeitura']['status']} · RT assinados: {m['rt']['assinados']}\n"
            f"Hash do modelo: {v['hash_modelo_sha256'][:16]}…\n"
            f"Veredito: {v['veredito']}\n"
            f"DXF {d['versao']} · metros (INSUNITS {d['insunits_metros']}) · "
            f"escala {m['escala_digital']} · {d['n_entidades']} entidades · "
            f"{d['n_polilinhas_fechadas']} polilinhas fechadas · {d['bytes']} bytes\n"
            f"SHA-256 do DXF: {d['sha256'][:32]}…\n"
            "Camadas: LOTE, EDIFICACAO, VAGA, CONFLITO,\n"
            "ACESSO_REBAIXAMENTO, COTAS, SELO_GENERICO,\n"
            "PREFEITURA_NAO_APROVADO, TEXTO",
            fontsize=8.5, va="top")
    ax.text(0.06, 0.72,
            "O que isto é — e o que não é:\n"
            "- DXF ASCII R12 real, gerado atrás da tela e relido pelo parser\n"
            "  próprio (round-trip); a página 2 é desenhada do DXF relido.\n"
            "- LC 425/2021 (FORM-03) pede cópia DWG: o CAD do RT converte\n"
            "  este DXF; DWG binário não foi gerado nem fingido.\n"
            "- Selo genérico declarado (modelo oficial não localizado);\n"
            "  caixa da prefeitura vazia, NÃO APROVADO; RT vazio 0/21.\n"
            "- Conflito da vaga V-01 (invade projeção em 4,00 m²) vai\n"
            "  desenhado na camada CONFLITO — exportar não esconde.\n"
            "- Cotas LINE+TEXT declaradas, sem DIMENSION associativa.\n"
            "- Sem preço: SINAPI confirmado 0/147.\n"
            "- Software é ferramenta; veredito é do RT e da autoridade.\n"
            "- A4 é ensaio — protocolo físico é A1/A0.",
            fontsize=9, va="top")
    pdf.savefig(fig); plt.close(fig)

    fig, ax = plt.subplots(figsize=(11.69, 8.27))  # paisagem p/ selo ao lado
    for e in info["entidades"]:
        cor = CORES.get(e["camada"], "black")
        if e["tipo"] == "POLYLINE" and len(e["pontos"]) >= 3:
            ax.add_patch(MplPolygon(e["pontos"], closed=True, fill=False,
                                    edgecolor=cor, lw=1.6,
                                    hatch="//" if e["camada"] == "CONFLITO" else None))
        elif e["tipo"] == "LINE" and len(e["pontos"]) == 2:
            (x1, y1), (x2, y2) = e["pontos"]
            ax.plot([x1, x2], [y1, y2], color=cor, lw=2.5
                    if e["camada"] == "ACESSO_REBAIXAMENTO" else 1)
        elif e["tipo"] == "TEXT" and e["pontos"]:
            t = e["texto"]
            # desfaz escape \U+XXXX só p/ exibição no ensaio
            import re
            t = re.sub(r"\\U\+([0-9A-Fa-f]{4})",
                       lambda g: chr(int(g.group(1), 16)), t)
            ax.text(e["pontos"][0][0], e["pontos"][0][1], t, fontsize=5.2,
                    color=cor, va="bottom")
    ax.set_xlim(-2.5, 30.5); ax.set_ylim(-3.5, 22.5); ax.set_aspect("equal")
    ax.set_xlabel("metros — model space 1:1 (desenhado do DXF relido)")
    ax.set_title("Implantação + selo genérico no DXF — lote-base 10x20 Lavras\n"
                 "AGUARDANDO PROTOCOLO — NÃO APROVADO · RT vazio 0/21",
                 fontsize=11)
    ax.grid(alpha=0.25)
    pdf.savefig(fig); plt.close(fig)

with open(pdf_path, "rb") as f:
    arquivos[os.path.basename(pdf_path)] = hashlib.sha256(f.read()).hexdigest()

manifesto = {"modelo_hash_sha256": v["hash_modelo_sha256"], "veredito": v,
             "arquivos_sha256": arquivos, "sinapi_confirmado": "0/147",
             "rt_assinados": "0/21", "preco_no_pacote": None,
             "dwg_gerado": False}
gravar("manifesto.json", json.dumps(manifesto, ensure_ascii=False, indent=2) + "\n")
with open(os.path.join(BASE, "estado.json"), "w") as f:
    json.dump({"veredito": v}, f, ensure_ascii=False, indent=2)
print(json.dumps({"veredito": v["veredito"], "dxf": v["dxf"],
                  "conflitos": v["conflitos_desenhados"],
                  "arquivos": sorted(arquivos)}, ensure_ascii=False))
