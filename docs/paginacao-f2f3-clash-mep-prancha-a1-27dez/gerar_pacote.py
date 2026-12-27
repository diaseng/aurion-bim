"""Gera pacote F2+F3: prancha A1 (elevações 1:100, selo genérico
declarado, caixa prefeitura vazia NÃO APROVADO), quadro clash/cena leve,
modelo JSON e manifesto com hash. Atrás da tela congelada."""
import hashlib
import json
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from aurion_paginacao_f2f3 import fechar_f2f3

BASE = Path(__file__).resolve().parent
PACOTE = BASE / "pacote"
CORES = {"inteiro": "#d8cfc0", "meio": "#b9a888", "canaleta": "#c47b2a",
         "compensador-100": "#7a9e7e"}
A1_W, A1_H = 841.0, 594.0  # mm


def _axes_mm(fig, x_mm, y_mm, w_mm, h_mm):
    return fig.add_axes([x_mm / A1_W, y_mm / A1_H, w_mm / A1_W, h_mm / A1_H])


def desenhar_elevacao(ax, elev, meps, clashes, xlim=None, ylim=None):
    for f in elev["fiadas"]:
        for b in f["blocos"]:
            ax.add_patch(Rectangle(
                (b["posicao_mm"] / 1000, f["cota_mm"] / 1000),
                b["comprimento_mm"] / 1000, 0.2,
                facecolor=CORES.get(b["tipo"], "#a33"),
                edgecolor="#444", lw=0.35))
    for ab in elev["aberturas"]:
        ax.add_patch(Rectangle(
            (ab["posicao_mm"] / 1000, ab["peitoril_mm"] / 1000),
            ab["largura_mm"] / 1000, ab["altura_mm"] / 1000,
            facecolor="white", edgecolor="#222", lw=1.0))
    for m in meps:
        if m["parede_id"] != elev["parede_id"]:
            continue
        ax.add_patch(Rectangle(
            (m["x_mm"] / 1000, m["z_mm"] / 1000),
            m["largura_mm"] / 1000, m["altura_mm"] / 1000,
            facecolor="none", edgecolor="#b00020", lw=1.6))
        ax.plot([(m["x_mm"] + m["largura_mm"] / 2) / 1000],
                [(m["z_mm"] + m["altura_mm"] / 2) / 1000],
                marker="x", color="#b00020", ms=7, mew=1.8)
    ax.set_xlim(*(xlim or (-0.4, elev["comprimento_mm"] / 1000 + 0.4)))
    ax.set_ylim(*(ylim or (-0.1, 2.85)))
    ax.set_aspect("equal")
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_color("#888"); s.set_lw(0.6)


def main():
    PACOTE.mkdir(exist_ok=True)
    (BASE / "screenshots").mkdir(exist_ok=True)
    r = fechar_f2f3()
    folha = r["folha"]

    fig = plt.figure(figsize=(A1_W / 25.4, A1_H / 25.4))  # A1 paisagem
    fig.patch.set_facecolor("white")
    t = lambda x, y, s, **kw: fig.text(x / A1_W, y / A1_H, s, **kw)

    t(15, 572, "AURION BIM — PAGINAÇÃO DE ALVENARIA · ELEVAÇÕES + CLASH MEP",
      fontsize=17, weight="bold", color="#1c1c1c")
    t(15, 558, "Golden Lavras 10×20 m (projeção 8×12) · unifamiliar popular · "
               "LC 156/2008 Anexo III (LC 377/2018) · ESTUDO/ENSAIO DECLARADO — NÃO APROVADO",
      fontsize=10.5, color="#333")
    t(15, 546, f"Total reconciliado: {r['total_blocos']} blocos "
               f"({r['quantitativo_por_tipo']}) — fiadas = elevações = 3D = quantitativo · "
               f"clash MEP: {r['resumo_clash']['interseccoes_mep_bloco']} interseções "
               f"resolvidas declaradas, {r['resumo_clash']['bloqueantes']} bloqueantes, "
               f"{r['resumo_clash']['blocos_furados_contados']} blocos furados contados · "
               f"hash modelo {r['hash_modelo_f1'][:16]}… · hash F2/F3 {r['hash_f2f3'][:16]}…",
      fontsize=9.5, color="#333")

    # Elevações 1:100 físicas: 12,8 m de dados = 128 mm de papel etc.
    y = 500
    for elev in r["elevacoes"]:
        c = Counter(b["tipo"] for f in elev["fiadas"] for b in f["blocos"])
        t(15, y + 34, f"{elev['parede_id']}  GUID {elev['guid'][:8]}…  "
                      f"{elev['comprimento_mm']/1000:.2f}×{elev['altura_mm']/1000:.2f} m  "
                      f"({sum(c.values())} blocos)  escala 1:100",
          fontsize=9, weight="bold")
        largura_dados_m = elev["comprimento_mm"] / 1000 + 0.8
        ax = _axes_mm(fig, 15, y, largura_dados_m * 10, 29.5)  # 1:100
        desenhar_elevacao(ax, elev, r["mep"], r["clashes"])
        y -= 50

    # Detalhe ampliado declarado 1:20 da frontal (MEP + verga janela)
    frontal = r["elevacoes"][0]
    t(230, 534, "DETALHE AMPLIADO 1:20 — P-FRONTAL (clash MEP em vermelho; "
                "canaleta de verga/contraverga em âmbar)", fontsize=9.5,
      weight="bold")
    t(230, 524, "Detalhe de leitura do ensaio; escala de protocolo das "
                "elevações é 1:100 e a digital é 1:1 (JSON).", fontsize=8.5,
      color="#555")
    ax = _axes_mm(fig, 230, 330, 180, 130)  # 3,6 m x 2,6 m a 1:20
    desenhar_elevacao(ax, frontal, r["mep"], r["clashes"],
                      xlim=(2.4, 6.0), ylim=(0, 2.6))
    for m in r["mep"]:
        if m["parede_id"] == "P-FRONTAL":
            ax.annotate(m["id"], ((m["x_mm"] + m["largura_mm"]) / 1000,
                                  (m["z_mm"] + m["altura_mm"] / 2) / 1000),
                        fontsize=8, color="#b00020", weight="bold",
                        xytext=(4, 0), textcoords="offset points")
    ax.text(4.95, 2.32, "JANELA-01\nverga canaleta", fontsize=8, ha="center")
    ax.text(5.0, 1.45, "JANELA-01", fontsize=8, ha="center")
    ax.text(4.95, 0.55, "contraverga canaleta", fontsize=8, ha="center")

    # Quadro clash + cena leve (direita)
    linhas = ["QUADRO CLASH MEP × FIADA (F3)", ""]
    for c in r["clashes"]:
        linhas.append(f"{c['mep_id']} · {c['parede_id']} fiada {c['fiada']} · "
                      f"{c['bloco_tipo']} @{c['bloco_posicao_mm']} mm · "
                      f"{c['area_mm2']} mm² · resolvido declarado")
    linhas += ["", "Bloqueante (recusa o pacote): furo/detalhe não declarado,",
               "canaleta de verga/contraverga, abertura, MEP×MEP,",
               "diâmetro > espessura 140 mm, GUID divergente.", "",
               "CENA LEVE P0 (medido no dado, atrás da tela)",
               f"Instancing/batching: {r['cena_leve']['draw_calls_ingenuo']} → "
               f"{r['cena_leve']['draw_calls_instanciado']} draw calls (3 tipos)",
               f"Proxy LOD caixa: {r['cena_leve']['triangulos_proxy']} triângulos",
               "Culling não muda o quantitativo (1.274 sempre).",
               "FPS: NÃO MEDIDO nesta rodada — sem número sem livro.",
               "DOF/motion blur/bloom: desligados na viewport de projeto."]
    t(445, 534, "\n".join(linhas), fontsize=10, va="top", family="monospace",
      color="#222")

    # Selo genérico declarado + caixa prefeitura vazia
    ax = _axes_mm(fig, 445, 25, 381, 150)
    ax.set_xlim(0, 381); ax.set_ylim(0, 150); ax.axis("off")
    ax.add_patch(Rectangle((0, 0), 381, 150, facecolor="#f4f1ea",
                           edgecolor="#222", lw=1.4))
    selo = [
        "SELO GENÉRICO DECLARADO — modelo oficial da Prefeitura de Lavras",
        "não localizado (busca pública 27/12/2026); trocar pelo oficial",
        "antes de protocolar. Nunca \"aprovado pela prefeitura\".", "",
        "Título: Paginação de alvenaria — elevações + clash MEP (ensaio)",
        "Uso: unifamiliar popular · Lote: 10×20 m (200 m²) · Projeção 8×12 m",
        "Proprietário: ____________________  Endereço: ____________________",
        "Lote/quadra/bairro: ______________  Inscrição cadastral: __________",
        f"Projetista: {folha['projetista']}",
        "RT (CAU/CREA + ART/RRT): ____________________  (vazio, 0/21)",
        f"Folha {folha['folha']} · Revisão {folha['revisao']} · Data {folha['data']} · "
        "Formato A1 · Elevações 1:100 · Digital 1:1",
        "SINAPI MG: candidato, confirmado 0/147, sem preço",
        f"Hash modelo: {r['hash_modelo_f1']}",
        f"Hash F2/F3:   {r['hash_f2f3']}",
    ]
    ax.text(10, 140, "\n".join(selo), fontsize=9.5, va="top", family="monospace")
    ax.add_patch(Rectangle((10, 8), 361, 46, facecolor="white",
                           edgecolor="#b00020", lw=1.6, linestyle="--"))
    ax.text(190, 38, "ESPAÇO PARA CARIMBO/APROVAÇÃO — PREFEITURA DE LAVRAS",
            ha="center", fontsize=10, weight="bold", color="#b00020")
    ax.text(190, 24, "AGUARDANDO PROTOCOLO/APROVAÇÃO — NÃO APROVADO",
            ha="center", fontsize=10, weight="bold", color="#b00020")
    ax.text(190, 12, "Protocolo: __________   DAP: __________   Alvará: __________",
            ha="center", fontsize=9, color="#555")

    # Notas, legenda e quantitativo por parede (metade inferior)
    t(15, 292, "QUANTITATIVO POR PAREDE (reconciliado)", fontsize=10, weight="bold")
    qlinhas = []
    for elev in r["elevacoes"]:
        c = Counter(b["tipo"] for f in elev["fiadas"] for b in f["blocos"])
        qlinhas.append(f"{elev['parede_id']:<12} inteiro {c.get('inteiro',0):>4} · "
                       f"meio {c.get('meio',0):>3} · canaleta {c.get('canaleta',0):>2} · "
                       f"total {sum(c.values()):>4}")
    qlinhas.append(f"{'TOTAL':<12} inteiro 1193 · meio  70 · canaleta 11 · total 1274")
    t(15, 280, "\n".join(qlinhas), fontsize=10, va="top", family="monospace")
    t(230, 292, "LEGENDA", fontsize=10, weight="bold")
    t(230, 280, "■ inteiro      ■ meio\n■ canaleta (verga/contraverga)\n"
                "✕ MEP declarado (clash nomeado)\n□ abertura (porta/janela)",
      fontsize=10, va="top")
    t(15, 232, "NOTAS E PREMISSAS DECLARADAS", fontsize=10, weight="bold")
    t(15, 220, "1. Bloco e MEP são fixture/premissa declarada de ensaio 27/12/2026 —\n"
               "   não é catálogo de fabricante nem projeto do RT (F6 pendente).\n"
               "2. Amarração alternada declarada; encontro L com recuo de 1 módulo\n"
               "   na fiada da outra parede (premissa; detalhe executivo é do RT).\n"
               "3. Bloco furado por MEP continua contado e nomeado; furo sem\n"
               "   detalhe declarado, sobre canaleta ou abertura bloqueia o pacote.\n"
               "4. Parede sem classificação do RT = estudo declarado, nunca\n"
               "   \"estrutural\". Software é ferramenta; veredito é do RT.\n"
               "5. Golden 10×20 só unifamiliar popular (LC 156/2008 Anexo III);\n"
               "   multifamiliar/misto/econômico local pede 300 m²/12 m: recusa.\n"
               "6. SINAPI MG candidato, confirmado 0/147, sem preço. Zero cliente.\n"
               "   Asaas desligado/por último. Nada publicado/contatado/gasto.",
      fontsize=10, va="top")
    t(15, 35, "Catálogo de blocos e MEP: fixture/premissa declarada de ensaio "
              "27/12/2026 (não é catálogo de fabricante nem projeto do RT). "
              "Parede sem classificação do RT = estudo declarado, nunca \"estrutural\".\n"
              "Software é ferramenta; veredito é do profissional habilitado. "
              "Zero cliente · Asaas desligado/por último · nada publicado/contatado.",
      fontsize=9, color="#333", va="top")

    pdf = PACOTE / "prancha-paginacao-clash-A1.pdf"
    fig.savefig(pdf)
    fig.savefig(BASE / "screenshots" / "prancha-A1-pagina-1.png", dpi=90)
    plt.close(fig)

    linhas = [
        "# Quadro F2/F3 — prancha A1 + clash MEP + cena leve (golden Lavras 10×20)",
        "",
        f"- Status: {r['status']}; RT vazio (0/21); prefeitura: {r['prefeitura']}",
        f"- Folha: A1 841×594 mm, {folha['folha']}, revisão {folha['revisao']}, "
        "elevações 1:100, digital 1:1 (JSON)",
        f"- Selo: {folha['selo']}",
        f"- Hash modelo F1: `{r['hash_modelo_f1']}` · Hash F2/F3: `{r['hash_f2f3']}`",
        f"- Total reconciliado: {r['total_blocos']} blocos {r['quantitativo_por_tipo']} "
        "(inalterado pelo clash: bloco furado é contado e nomeado)",
        "- SINAPI MG: candidato, confirmado 0/147, sem preço",
        "",
        "## Clash MEP × bloco (todas as interseções nomeadas)",
        "",
        "| MEP | Parede | Fiada | Bloco | Posição mm | Área mm² | Estado |",
        "|---|---|---|---|---|---|---|",
    ]
    for c in r["clashes"]:
        linhas.append(f"| {c['mep_id']} | {c['parede_id']} | {c['fiada']} | "
                      f"{c['bloco_tipo']} | {c['bloco_posicao_mm']} | "
                      f"{c['area_mm2']} | {c['estado']} |")
    linhas += ["",
               f"Resumo: {r['resumo_clash']['elementos_mep']} elementos MEP, "
               f"{r['resumo_clash']['interseccoes_mep_bloco']} interseções, "
               f"{r['resumo_clash']['bloqueantes']} bloqueantes, "
               f"{r['resumo_clash']['blocos_furados_contados']} blocos furados "
               "contados (CX-ELET-01 e ELET-VERT-01 furam o mesmo inteiro da "
               "fiada 5 frontal, em trechos vizinhos sem se sobrepor).",
               "Bloqueante recusa o pacote nomeando parede/fiada: furo ou "
               "detalhe não declarado, canaleta de verga/contraverga, "
               "abertura, MEP×MEP, diâmetro maior que a espessura declarada, "
               "GUID divergente, MEP fora da parede ou sem fonte/data.",
               "",
               "## Cena leve P0 (atrás da tela, medido no dado)",
               ""]
    for tec in r["cena_leve"]["tecnicas"]:
        linhas.append(f"- **{tec['n']:02d} {tec['nome']}** — onde: {tec['onde']}; "
                      f"parâmetro: {tec['parametro']}; custo medido no dado: "
                      f"{tec['custo_medido_no_dado']}; como desligar: "
                      f"{tec['como_desligar']}.")
    linhas += [f"- FPS: {r['cena_leve']['fps']}.",
               "- DOF/motion blur/bloom desligados na viewport de projeto.",
               "",
               "Classificação: estudo declarado sem RT — nenhuma parede é "
               "chamada de estrutural; veredito é do profissional habilitado."]
    quadro = PACOTE / "quadro-clash-cena-leve.md"
    quadro.write_text("\n".join(linhas) + "\n", encoding="utf-8")

    modelo_json = PACOTE / "modelo-f2f3.json"
    modelo_json.write_text(json.dumps(r, ensure_ascii=False, indent=1),
                           encoding="utf-8")

    manifesto = {"hash_modelo_f1": r["hash_modelo_f1"],
                 "hash_f2f3": r["hash_f2f3"],
                 "total_blocos": r["total_blocos"],
                 "quantitativo_por_tipo": r["quantitativo_por_tipo"],
                 "resumo_clash": r["resumo_clash"],
                 "cena_leve_draw_calls": [r["cena_leve"]["draw_calls_ingenuo"],
                                          r["cena_leve"]["draw_calls_instanciado"]],
                 "rt": "", "rt_cobertura": "0/21", "sinapi": r["sinapi"],
                 "preco": None, "arquivos": {}}
    for f in (pdf, quadro, modelo_json):
        manifesto["arquivos"][f.name] = hashlib.sha256(f.read_bytes()).hexdigest()
    (PACOTE / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: manifesto[k] for k in
                      ("hash_f2f3", "total_blocos", "resumo_clash")},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
