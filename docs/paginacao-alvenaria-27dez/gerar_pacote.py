"""Gera pacote de ensaio: elevação A3 (declarado, não é protocolo A1),
quadro de contagem reconciliada, modelo JSON e manifesto com hash."""
import hashlib
import json
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from aurion_paginacao import modelo_golden, paginar

BASE = Path(__file__).resolve().parent
PACOTE = BASE / "pacote"
CORES = {"inteiro": "#d8cfc0", "meio": "#b9a888", "canaleta": "#c47b2a",
         "compensador-100": "#7a9e7e"}


def desenhar_elevacao(ax, elev):
    for f in elev["fiadas"]:
        for b in f["blocos"]:
            cor = CORES.get(b["tipo"], "#a33")
            ax.add_patch(Rectangle((b["posicao_mm"] / 1000, f["cota_mm"] / 1000),
                                   b["comprimento_mm"] / 1000, 0.2,
                                   facecolor=cor, edgecolor="#444", lw=0.4))
    for ab in elev["aberturas"]:
        ax.add_patch(Rectangle((ab["posicao_mm"] / 1000, ab["peitoril_mm"] / 1000),
                               ab["largura_mm"] / 1000, ab["altura_mm"] / 1000,
                               facecolor="white", edgecolor="#222", lw=1.2))
        ax.text((ab["posicao_mm"] + ab["largura_mm"] / 2) / 1000,
                (ab["peitoril_mm"] + ab["altura_mm"] / 2) / 1000, ab["id"],
                ha="center", va="center", fontsize=7)
    c = Counter(b["tipo"] for f in elev["fiadas"] for b in f["blocos"])
    ax.set_title(f"{elev['parede_id']}  GUID {elev['guid'][:8]}…  "
                 f"{elev['comprimento_mm']/1000:.2f} x {elev['altura_mm']/1000:.2f} m  "
                 f"({sum(c.values())} blocos: " +
                 ", ".join(f"{k} {v}" for k, v in sorted(c.items())) + ")",
                 fontsize=9, loc="left")
    ax.set_xlim(-0.2, elev["comprimento_mm"] / 1000 + 0.2)
    ax.set_ylim(0, elev["altura_mm"] / 1000 + 0.25)
    ax.set_aspect("equal")
    ax.set_xlabel("m (nominal, bloco+junta declarada)", fontsize=7)
    ax.tick_params(labelsize=7)


def main():
    PACOTE.mkdir(exist_ok=True)
    pacote = paginar(modelo_golden())

    fig, axes = plt.subplots(4, 1, figsize=(16.54, 11.69))  # A3 paisagem, ensaio
    for ax, elev in zip(axes, pacote["elevacoes"]):
        desenhar_elevacao(ax, elev)
    fig.suptitle(
        "Aurion BIM — paginação de alvenaria, elevações do golden Lavras 10x20 "
        "(projeção 8x12) — ESTUDO/ENSAIO DECLARADO, NÃO APROVADO\n"
        f"RT: (vazio, 0/21)   Prefeitura: AGUARDANDO PROTOCOLO/APROVAÇÃO — NÃO APROVADO   "
        f"SINAPI MG: candidato, confirmado 0/147, sem preço\n"
        f"Total reconciliado: {pacote['total_blocos']} blocos "
        f"({pacote['quantitativo_por_tipo']}) — fiadas = elevações = 3D = quantitativo   "
        f"hash {pacote['hash_modelo'][:16]}…   A3 de ensaio (protocolo físico em Lavras é A1/A0)",
        fontsize=10)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    pdf = PACOTE / "elevacoes-paginacao-ensaio-A3.pdf"
    fig.savefig(pdf)
    fig.savefig(BASE / "screenshots" / "elevacoes-pagina-1.png", dpi=110)
    plt.close(fig)

    linhas = [
        "# Quadro de contagem reconciliada — paginação golden Lavras 10×20",
        "",
        f"- Status: {pacote['status']}; RT vazio (0/21); prefeitura: {pacote['prefeitura']}",
        f"- Catálogo: {pacote['catalogo_fonte']} (data {pacote['catalogo_data']})",
        f"- Amarração: {pacote['amarracao']}",
        f"- SINAPI: UF {pacote['sinapi']['uf']}, estado {pacote['sinapi']['estado']}, "
        f"confirmado {pacote['sinapi']['cobertura_confirmada']}, sem preço",
        f"- Hash do modelo: `{pacote['hash_modelo']}`",
        "",
        "| Parede | GUID | Inteiro | Meio | Canaleta | Total |",
        "|---|---|---|---|---|---|",
    ]
    for e in pacote["elevacoes"]:
        c = Counter(b["tipo"] for f in e["fiadas"] for b in f["blocos"])
        linhas.append(f"| {e['parede_id']} | {e['guid']} | {c.get('inteiro',0)} | "
                      f"{c.get('meio',0)} | {c.get('canaleta',0)} | {sum(c.values())} |")
    q = pacote["quantitativo_por_tipo"]
    linhas += [f"| **Total** | | **{q.get('inteiro',0)}** | **{q.get('meio',0)}** | "
               f"**{q.get('canaleta',0)}** | **{pacote['total_blocos']}** |",
               "",
               "Reconciliação: soma das fiadas = soma das elevações = lista 3D = "
               "quantitativo, mesmo GUID por parede. Divergência de 1 bloco recusa "
               "o pacote nomeando parede/fiada (teste automatizado).",
               "Classificação: estudo declarado sem RT — nenhuma parede é chamada "
               "de estrutural; veredito é do profissional habilitado."]
    quadro = PACOTE / "quadro-contagem-reconciliada.md"
    quadro.write_text("\n".join(linhas) + "\n", encoding="utf-8")

    modelo_json = PACOTE / "modelo-paginado.json"
    modelo_json.write_text(json.dumps(pacote, ensure_ascii=False, indent=1),
                           encoding="utf-8")

    manifesto = {"hash_modelo": pacote["hash_modelo"],
                 "total_blocos": pacote["total_blocos"],
                 "quantitativo_por_tipo": q, "rt": "", "rt_cobertura": "0/21",
                 "sinapi": pacote["sinapi"], "preco": None,
                 "arquivos": {}}
    for f in (pdf, quadro, modelo_json):
        manifesto["arquivos"][f.name] = hashlib.sha256(f.read_bytes()).hexdigest()
    (PACOTE / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: manifesto[k] for k in
                      ("hash_modelo", "total_blocos", "quantitativo_por_tipo")},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
