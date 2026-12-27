#!/usr/bin/env python3
"""Gera pacote/ (quadro MD+CSV, PDF A4 ensaio c/ implantação, manifesto)."""
import csv, hashlib, io, json, os, textwrap
import aurion_vagas_vias_lavras as V

BASE = os.path.dirname(os.path.abspath(__file__))
PAC = os.path.join(BASE, "pacote")
os.makedirs(PAC, exist_ok=True)
m = V.golden_case()
v, a = V.veredito(m), V.avaliar(m)

arquivos = {}
def gravar(nome, dados):
    caminho = os.path.join(PAC, nome)
    with open(caminho, "wb" if isinstance(dados, bytes) else "w") as f:
        f.write(dados)
    bruto = dados if isinstance(dados, bytes) else dados.encode()
    arquivos[nome] = hashlib.sha256(bruto).hexdigest()

gravar("quadro-vagas-vias.md", V.quadro_markdown(m))

buf = io.StringIO()
w = csv.writer(buf, delimiter=";")
w.writerow(["vaga", "dimensoes_m", "angulo_graus", "computa", "problemas"])
for l in a["linhas"]:
    w.writerow([l["numero"], l["dimensoes_m"], l["angulo_graus"],
                "sim" if l["computa"] else "nao", "; ".join(l["problemas"])])
w.writerow(["exigidas_anexo_iv_v", a["exigidas"], "", "", ""])
w.writerow(["computaveis", a["computaveis"], "", "", ""])
w.writerow(["rebaixamento_total_m", a["total_rebaixamento_m"],
            "teto_art40_iv_m", a["teto_rebaixamento_m"], ""])
gravar("quadro-vagas-vias.csv", buf.getvalue())

# PDF A4 de ensaio (A4 não é protocolo físico em Lavras — físico é A1/A0).
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Rectangle

pdf_path = os.path.join(PAC, "vagas-vias-ensaio-A4.pdf")
with PdfPages(pdf_path) as pdf:
    # Página 1: quadro
    fig, ax = plt.subplots(figsize=(8.27, 11.69)); ax.axis("off")
    ax.text(0.06, 0.96, "Vagas numeradas + vias/rebaixamento — ensaio",
            fontsize=14, weight="bold", va="top")
    ax.text(0.06, 0.925,
            f"{m['titulo']} · {m['municipio']} · {m['data']} · rev. {m['revisao']}\n"
            f"Status: {m['prefeitura']['status']} · RT assinados: {m['rt']['assinados']}\n"
            f"Hash do modelo: {v['hash_modelo_sha256'][:16]}…\n"
            f"Veredito: {v['veredito']}\n"
            f"Exigidas: {a['exigidas']} (art. 39 §1º isenta unifamiliar) · "
            f"declaradas: {a['declaradas']} · computáveis: {a['computaveis']}\n"
            f"Rebaixamento: {a['total_rebaixamento_m']:.2f} m de teto "
            f"{a['teto_rebaixamento_m']:.2f} m (art. 40 IV)",
            fontsize=8.5, va="top")
    celulas = [[l["numero"], l["dimensoes_m"], f"{l['angulo_graus']}°",
                "sim" if l["computa"] else "NÃO",
                textwrap.fill("; ".join(l["problemas"]) or "—", 42)]
               for l in a["linhas"]]
    tab = ax.table(cellText=celulas,
                   colLabels=["Vaga", "Dimensões m", "Ângulo", "Computa", "Problemas"],
                   loc="upper center", bbox=[0.04, 0.62, 0.92, 0.16],
                   colWidths=[0.12, 0.16, 0.12, 0.12, 0.48], cellLoc="center")
    tab.auto_set_font_size(False); tab.set_fontsize(8)
    ax.text(0.06, 0.58,
            "Notas e ausências declaradas:\n" +
            "\n".join(textwrap.fill(f"- {n}.", 92, subsequent_indent="  ")
                      for n in a["notas"]) +
            "\n\nLC 425/2021 (PAS): vias/rebaixamento cotados e vagas demarcadas\n"
            "com dimensões e numeração. Quantidade/dimensões: LC 156/2008\n"
            "arts. 39-40 e Anexos IV/V/VI (cópia consultada 27/12/2026 em\n"
            "hospedagem secundária — confirmar consolidado e certidão).\n"
            "Anexo V só nas linhas legíveis; carga/descarga e demais\n"
            "atividades aguardam texto oficial — ausência declarada.\n"
            "Sem preço: SINAPI confirmado 0/147. Software é ferramenta;\n"
            "veredito é do RT habilitado e da autoridade competente.\n"
            "A4 é ensaio — protocolo físico é A1/A0.",
            fontsize=8, va="top")
    pdf.savefig(fig); plt.close(fig)

    # Página 2: implantação esquemática cotada (premissa declarada)
    fig, ax = plt.subplots(figsize=(8.27, 11.69))
    ed, lote = m["edificacao"], m["lote"]
    ax.add_patch(Rectangle((0, 0), lote["frente_m"], lote["fundo_m"],
                           fill=False, lw=2))
    ax.add_patch(Rectangle((ed["recuo_lateral_esq_m"], ed["recuo_frontal_m"]),
                           ed["largura_m"], ed["profundidade_m"],
                           facecolor="#d9d9d9", edgecolor="black"))
    ax.text(5, ed["recuo_frontal_m"] + ed["profundidade_m"] / 2,
            "projeção declarada\n8,00 x 12,00 m", ha="center", fontsize=9)
    for vaga in m["vagas"]:
        ax.add_patch(Rectangle((vaga["x_m"], vaga["y_m"]), vaga["largura_m"],
                               vaga["comprimento_m"], facecolor="#f4b183",
                               edgecolor="#c00000", lw=2, hatch="//"))
        ax.text(vaga["x_m"] + vaga["largura_m"] / 2, vaga["y_m"] + 2.5,
                f"{vaga['numero']}\n{vaga['largura_m']:.2f}x{vaga['comprimento_m']:.2f}\n"
                "NÃO COMPUTA:\ninvade projeção",
                ha="center", fontsize=8, color="#c00000", weight="bold")
    ac = m["acessos"][0]
    ax.plot([ac["posicao_testada_m"] - ac["rebaixamento_m"] / 2,
             ac["posicao_testada_m"] + ac["rebaixamento_m"] / 2], [0, 0],
            color="#c00000", lw=6)
    ax.annotate("", xy=(10.6, 0), xytext=(10.6, ed["recuo_frontal_m"]),
                arrowprops={"arrowstyle": "<->"})
    ax.text(10.8, 1.5, "recuo frontal\npremissa 3,00 m", fontsize=8, va="center")
    ax.set_xlim(-1, 14); ax.set_ylim(-2.5, 21.5); ax.set_aspect("equal")
    ax.set_xlabel("testada 10,00 m — rebaixamento cotado 3,00 m (teto 4,80 m, "
                  "art. 40 IV), rampa 0,50 m perpendicular")
    ax.set_ylabel("fundo 20,00 m")
    ax.set_title("Implantação esquemática do ensaio — lote-base 10x20, via local\n"
                 "(premissa declarada, sem endereço) · NÃO APROVADO · RT vazio",
                 fontsize=11)
    ax.grid(alpha=0.3)
    pdf.savefig(fig); plt.close(fig)

with open(pdf_path, "rb") as f:
    arquivos[os.path.basename(pdf_path)] = hashlib.sha256(f.read()).hexdigest()

manifesto = {"modelo_hash_sha256": v["hash_modelo_sha256"], "veredito": v,
             "avaliacao": a, "arquivos_sha256": arquivos,
             "sinapi_confirmado": "0/147", "rt_assinados": "0/21",
             "preco_no_pacote": None}
gravar("manifesto.json", json.dumps(manifesto, ensure_ascii=False, indent=2) + "\n")
with open(os.path.join(BASE, "estado.json"), "w") as f:
    json.dump({"veredito": v, "avaliacao": a}, f, ensure_ascii=False, indent=2)
print(json.dumps({"veredito": v["veredito"], "bloqueantes": v["bloqueantes"],
                  "exigidas": v["exigidas"], "computaveis": v["computaveis"],
                  "arquivos": sorted(arquivos)}, ensure_ascii=False))
