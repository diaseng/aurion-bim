#!/usr/bin/env python3
"""Gera pranchas A3 (ensaio) + A1 (formato físico LC 425/2021) com selo Lavras.
Reutiliza o padrão folha/carimbo das rodadas R66/R78 (matplotlib, A3 paisagem).
A3 NÃO é formato de protocolo físico em Lavras (LC 425/2021: A1/A0) — declarado
na própria prancha. Interface congelada: nada aqui toca a tela."""
import json, os, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.backends.backend_pdf import PdfPages
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aurion_prancha_lavras import (golden_case, areas, validar, selo_campos,
                                   ESPACO_PREFEITURA, FORMATOS_MM, hash_modelo)

BASE = os.path.dirname(os.path.abspath(__file__))
GRAF, ACO, AMB, VERDE, VERM, CLARO = "#23282e", "#46525f", "#b45309", "#2e7d4f", "#a63a2e", "#eef1f3"
m = golden_case(); erros = validar(m)
assert not erros, erros
A = areas(m)

def folha(cod, titulo, formato, n, total):
    W, H = FORMATOS_MM[formato]
    fig = plt.figure(figsize=(W / 25.4, H / 25.4)); fig.patch.set_facecolor("white")
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, H)
    ax.axis("off"); ax.set_aspect("equal")
    s = W / 420  # escala tipográfica relativa ao A3
    ax.add_patch(Rectangle((20*s, 10*s), W-30*s, H-20*s, fill=False, ec=GRAF, lw=1.3))
    ax.add_patch(Rectangle((20*s, H-35*s), W-30*s, 25*s, fc=GRAF, ec=GRAF))
    ax.text(26*s, H-18*s, "AURION BIM · PRANCHA P/ PROTOCOLO — LAVRAS (MG)", color="white",
            fontsize=13*s, weight="bold", va="center")
    ax.text(26*s, H-28*s, titulo, color="#c9d2da", fontsize=8.5*s, va="center")
    ax.text(W-16*s, H-18*s, cod, color="#e8a04c", fontsize=13*s, weight="bold",
            ha="right", va="center")
    aviso = ("ANTEPROJETO · 27/12/2026 · A3 = ensaio (protocolo físico LC 425/2021: A1/A0)"
             if formato == "A3" else "ANTEPROJETO · 27/12/2026 · A1 (formato físico LC 425/2021)")
    ax.text(W-16*s, H-28*s, aviso, color="#c9d2da", fontsize=7.5*s, ha="right", va="center")
    # Espaço reservado prefeitura (acima do selo, canto inferior direito)
    campos_tmp = selo_campos(m, n, total)
    pw, ph = 168*s, 40*s; px = W-10*s-pw
    py = 12*s + (len(campos_tmp)*5.9+10)*s + 4*s
    ax.add_patch(Rectangle((px, py), pw, ph, fc="white", ec=VERM, lw=1.4, ls=(0, (5, 3))))
    for i, ln in enumerate(ESPACO_PREFEITURA):
        ax.text(px+4*s, py+ph-(7+i*6.2)*s, ln, fontsize=(7.2 if i in (0, 3) else 6.4)*s,
                color=VERM, weight="bold" if i in (0, 3) else "normal", va="center")
    # Selo/carimbo completo
    campos = selo_campos(m, n, total)
    sh = (len(campos) * 5.9 + 10) * s; sy = 12*s
    ax.add_patch(Rectangle((px, sy), pw, sh, fc=CLARO, ec=ACO, lw=1.0))
    ax.text(px+4*s, sy+sh-5*s, "SELO/CARIMBO (genérico declarado — não é o modelo oficial)",
            fontsize=6.8*s, weight="bold", color=GRAF, va="center")
    for i, (k, val) in enumerate(campos):
        y = sy + sh - (11.5 + i * 5.9) * s
        ax.text(px+4*s, y, k + ":", fontsize=6.2*s, weight="bold", color=ACO, va="center")
        ax.text(px+52*s, y, val, fontsize=6.2*s, color=GRAF, va="center")
    ax.text(26*s, 16*s, "Software é ferramenta; veredito/certificação são do profissional "
            "habilitado e da Prefeitura de Lavras. RT vazio 0/21. Sem cliente, sem protocolo.",
            fontsize=7*s, color=VERM, va="center")
    return fig, ax, s

def desenho_lote(ax, s, ox, oy, escala_mm_por_m):
    """Implantação 10×20 cotada (premissa) + projeção 8×12 + recuo frontal 3 m."""
    k = escala_mm_por_m * s
    ax.add_patch(Rectangle((ox, oy), 10*k, 20*k, fill=False, ec=GRAF, lw=1.6))
    ax.add_patch(Rectangle((ox+1*k, oy+3*k), 8*k, 12*k, fc="#f3e2cf", ec=AMB, lw=1.6))
    ax.text(ox+5*k, oy+9*k, "EDIFICAÇÃO\n8,00 × 12,00 m\n96,00 m²", ha="center", va="center",
            fontsize=8*s, color=GRAF, weight="bold")
    ax.text(ox+5*k, oy+1.5*k, "recuo frontal 3,00 m (premissa)", ha="center",
            fontsize=6.5*s, color=ACO)
    ax.text(ox+5*k, oy+17.5*k, "área livre/permeável\n(premissa 62,00 m²)", ha="center",
            fontsize=6.5*s, color=VERDE)
    ax.text(ox+5*k, oy-4*s, "FRENTE 10,00 m — via pública (a confirmar na certidão)",
            ha="center", fontsize=7*s, color=GRAF)
    ax.annotate("", xy=(ox, oy+21.2*k), xytext=(ox+10*k, oy+21.2*k),
                arrowprops=dict(arrowstyle="<->", color=ACO, lw=1.1))
    ax.text(ox+5*k, oy+22*k, "10,00", ha="center", fontsize=7.5*s, color=ACO)
    ax.annotate("", xy=(ox-1.2*k, oy), xytext=(ox-1.2*k, oy+20*k),
                arrowprops=dict(arrowstyle="<->", color=ACO, lw=1.1))
    ax.text(ox-2.2*k, oy+10*k, "20,00", ha="center", va="center", rotation=90,
            fontsize=7.5*s, color=ACO)
    ax.annotate("N ↑ (a confirmar)", xy=(ox+11.5*k, oy+20*k), fontsize=7*s, color=ACO)

def gerar(formato, pdf_path, png_prefix=None):
    total = 2
    with PdfPages(pdf_path) as pdf:
        fig, ax, s = folha("ARQ-01", "Implantação/locação + planta de situação esquemática "
                           "(PAS — LC 425/2021, Cap. III)", formato, 1, total)
        desenho_lote(ax, s, 55*s, 42*s, 7.2)
        linhas = ["## Golden case Lavras 10×20 (premissa declarada)",
                  f"Terreno {A['terreno_m2']:.2f} m² · projeção {A['projecao_m2']:.2f} m² · "
                  f"construída {A['construida_m2']:.2f} m² (1 pav.)",
                  f"Taxa de ocupação (premissa) {A['taxa_ocupacao_pct']:.1f}% · "
                  f"CA {A['coef_aproveitamento']:.3f} — índices oficiais só com certidão",
                  "Uso: residencial unifamiliar (200 m²/10 m — LC 156/2008 Anexo III).",
                  "Multifamiliar/misto neste lote: NÃO cabe (300 m²/12 m).",
                  "", "## O que o PAS exige e esta folha endereça",
                  "✓ implantação cotada · pavimentos/níveis (1 pav., pé-direito 2,80 m premissa)",
                  "✓ área permeável indicada · acessos/via na frente (a confirmar)",
                  "○ faixas non aedificandi/servidão: desconhecidas — certidão antes do protocolo",
                  "○ planta de situação real (esquina, vias): exige endereço/certificado — vazio",
                  "○ corte esquemático: dispensável p/ 1 pavimento (exigido 2+ pav.)",
                  "", "Nenhum parâmetro municipal foi inventado: recuos/índices são",
                  "premissa do modelo até a certidão de zoneamento/informações básicas."]
        y = 248*s
        for ln in linhas:
            ax.text(175*s, y, ln.replace("## ", ""), fontsize=8.6*s, color=GRAF, va="center",
                    weight="bold" if ln.startswith("##") else "normal"); y -= 9.5*s
        pdf.savefig(fig)
        if png_prefix: fig.savefig(png_prefix + "-ARQ01.png", dpi=130)
        plt.close(fig)

        fig, ax, s = folha("ARQ-02", "Quadro de áreas / memória de cálculo (PAS) + identificação",
                           formato, 2, total)
        y = 248*s
        ax.text(30*s, y, "QUADRO DE ÁREAS (premissa do modelo — fecha com a construída)",
                fontsize=10*s, weight="bold", color=GRAF); y -= 11*s
        for amb in m["ambientes"]:
            ax.text(34*s, y, amb["nome"], fontsize=9*s, color=GRAF, va="center")
            ax.text(120*s, y, f"{amb['area_m2']:.2f} m²", fontsize=9*s, color=GRAF,
                    ha="right", va="center"); y -= 9*s
        ax.plot([30*s, 122*s], [y+4*s, y+4*s], color=ACO, lw=1)
        ax.text(34*s, y-2*s, "TOTAL construída", fontsize=9.5*s, weight="bold", color=GRAF)
        ax.text(120*s, y-2*s, f"{A['soma_ambientes_m2']:.2f} m²", fontsize=9.5*s,
                weight="bold", ha="right", color=GRAF); y -= 20*s
        for ln in [f"Terreno {A['terreno_m2']:.2f} m² · projeção {A['projecao_m2']:.2f} m² · "
                   f"permeável {A['permeavel_m2']:.2f} m² (premissa)",
                   "Memória PAS: áreas computáveis/não computáveis e índices oficiais",
                   "dependem das informações básicas da Prefeitura — não inventados.",
                   "", "Processo (LC 425/2021): título/matrícula ≤365 dias + peças com",
                   "selo municipal + assinatura proprietário/RT + informações básicas →",
                   "análise (taxa por área/UFML) → DAP eletrônico → alvará (2 anos),",
                   "com ART/RRT de execução. Prazo de pronunciamento: até 30 dias.",
                   "", f"Hash do modelo: {hash_modelo(m)}"]:
            ax.text(30*s, y, ln, fontsize=8.4*s, color=GRAF, va="center"); y -= 9.5*s
        pdf.savefig(fig)
        if png_prefix: fig.savefig(png_prefix + "-ARQ02.png", dpi=130)
        plt.close(fig)

if __name__ == "__main__":
    os.makedirs(os.path.join(BASE, "pranchas"), exist_ok=True)
    os.makedirs(os.path.join(BASE, "screenshots"), exist_ok=True)
    gerar("A3", os.path.join(BASE, "pranchas", "pranchas-selo-lavras-A3-ensaio.pdf"),
          os.path.join(BASE, "screenshots", "prancha"))
    gerar("A1", os.path.join(BASE, "pranchas", "pranchas-selo-lavras-A1-protocolo.pdf"))
    estado = {"modelo": m, "areas": A, "erros_validacao": erros,
              "hash_modelo_sha256": hash_modelo(m),
              "selo_oficial_localizado": False,
              "status": m["prefeitura"]["status"], "rt_assinados": "0/21"}
    json.dump(estado, open(os.path.join(BASE, "estado.json"), "w"),
              ensure_ascii=False, indent=1)
    print("pranchas ok · hash", hash_modelo(m)[:16], "· áreas", A)
