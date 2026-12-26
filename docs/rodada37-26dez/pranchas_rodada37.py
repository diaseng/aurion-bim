#!/usr/bin/env python3
"""Prancha EST-05 (cobertura/escada/rampa no caminho de carga
vertical) da rodada 37. Mesmo federado um GUID, A3/1:20/carimbo
Rev. R37, selo anteprojeto, assinatura RT/ART-RRT vazia.
Resistencia/secao/armadura, ligacoes, combinacoes, solo/sapata e
preco seguem ausencia declarada. Norma citada, tabela nao embutida.
"""
from __future__ import annotations

import json
from pathlib import Path

from comum import SELO
import carga_vertical
import pranchas

_x, _y = pranchas._x, pranchas._y


def _base37(*args):
    return pranchas._base(*args).replace("Rev. R33", "Rev. R37")


def _carga(modelo):
    mem = carga_vertical.memoria(modelo)
    r = mem["resultados"]
    cob, esc, ram = r["cobertura"], r["escada"], r["rampa"]
    # corte esquematico proprio (26 mm/m): cobertura | escada | rampa
    s, base = 26.0, 205.0
    def X(m): return 80 + m * s
    def Y(m): return base - m * s
    degraus = "".join(
        f'<line x1="{X(4.0 + i * 0.28):.0f}" y1="{Y(i * 0.175):.0f}" '
        f'x2="{X(4.28 + i * 0.28):.0f}" y2="{Y(i * 0.175):.0f}" '
        f'stroke="#7c8794"/>' for i in range(15))
    corpo = f'''
<polyline points="{X(0)},{Y(2.8)} {X(1.7)},{Y(3.31)} {X(3.4)},{Y(2.8)}"
 fill="none" stroke="#23282e" stroke-width="2"/>
<line x1="{X(0)}" y1="{Y(2.8)}" x2="{X(0)}" y2="{Y(0)}" stroke="#46525f"/>
<line x1="{X(3.4)}" y1="{Y(2.8)}" x2="{X(3.4)}" y2="{Y(0)}" stroke="#46525f"/>
<g stroke="#1f5fa6" stroke-width="1.6">
<line x1="{X(0.85)}" y1="{Y(3.6)}" x2="{X(0.85)}" y2="{Y(3.25)}"/>
<line x1="{X(2.55)}" y1="{Y(3.6)}" x2="{X(2.55)}" y2="{Y(3.25)}"/>
<line x1="{X(0)}" y1="{Y(0.4)}" x2="{X(0)}" y2="{Y(0.05)}"/>
<line x1="{X(3.4)}" y1="{Y(0.4)}" x2="{X(3.4)}" y2="{Y(0.05)}"/>
</g>
<polyline points="{X(4.0)},{Y(0)} {X(8.2)},{Y(2.8)}" fill="none"
 stroke="#23282e" stroke-width="2"/>{degraus}
<polyline points="{X(0)},{Y(-0.95)} {X(3.75)},{Y(-0.65)} {X(4.95)},{Y(-0.65)} {X(8.7)},{Y(-0.35)}"
 fill="none" stroke="#2e6f73" stroke-width="2"/>
<text x="{X(0)}" y="{Y(3.85)}" class="rot">cobertura 2 aguas · carga {cob['carga_total_kn']:.2f} kN · apoio {cob['carga_linear_apoio_kn_m']:.2f} kN/m</text>
<text x="{X(0)}" y="{Y(-0.25)}" class="nota">caibros declarados {cob['caibros_por_agua']}/agua · {cob['carga_por_caibro_kn']:.2f} kN/caibro · momento {cob['momento_caibro_knm']:.2f} kN.m · secao ausencia (RT)</text>
<text x="{X(4.0)}" y="{Y(3.35)}" class="rot">escada {esc['degraus']} degraus · {esc['carga_total_kn']:.2f} kN · w {esc['carga_linear_kn_m']:.2f} kN/m</text>
<text x="{X(4.0)}" y="{Y(3.08)}" class="nota">reacao {esc['reacao_apoio_kn']:.2f} kN/apoio · momento {esc['momento_maximo_knm']:.2f} kN.m · {esc['carga_por_degrau_kn']:.2f} kN/degrau</text>
<text x="{X(0)}" y="{Y(-1.25)}" class="nota">rampa {ram['lances']} lances + patamar · {ram['carga_total_kn']:.2f} kN · w {ram['carga_linear_lance_kn_m']:.2f} kN/m · momento lance {ram['momento_lance_knm']:.2f} kN.m · patamar {ram['momento_patamar_knm']:.2f} kN.m</text>
<text x="{X(0)}" y="{Y(-1.55)}" class="nota">reacao total nomeada na fundacao {r['total_fundacao_kn']:.2f} kN (conferencia soma reacoes {r['conferencia_soma_reacoes_kn']:.2f} kN) · solo/sapata/armadura: ausencia declarada (RT)</text>'''
    notas = [
        "Solicitacao vertical com premissas declaradas do caso;",
        "resistencia, secao, armadura, ligacoes, combinacoes,",
        "flecha, solo e sapata: ausencia declarada, RT responsavel.",
        "Sem veredito do software; executivo so com RT e ART/RRT.",
    ]
    guids = {k: mem["guids"][k] for k in (
        "parede-cozinha", "telhado-cozinha", "escada-interna-casa",
        "rampa-acesso-casa", "sapata-cozinha")}
    return _base37("Corte estrutural — cobertura, escada e rampa",
                   "EST-05", "Estrutural",
                   "ABNT NBR 6492, NBR 6120 (cargas), NBR 8681 "
                   "(acoes), NBR 6118/7190/8800 conforme aplicavel, "
                   "NBR 9050 (rampa)",
                   notas, guids).replace("{corpo}", corpo)


def pranchas_rodada37(modelo):
    return {"EST-05-carga-cobertura-escada-rampa.svg": _carga(modelo)}


def memoria_markdown(modelo):
    mem = carga_vertical.memoria(modelo)
    linhas = ["# Memoria caminho de carga vertical (rodada 37)", "",
              "## Cobertura, escada e rampa", "",
              mem["projeto_tipo"] + ".", "",
              "Premissas declaradas do caso ficticio (nao sao "
              "tabela de norma): " + ", ".join(
                  f"{k}={v}" for k, v in
                  mem["premissas_declaradas"].items()) + ".", "",
              "Normas citadas: " + "; ".join(mem["normas_citadas"])
              + ".", "",
              "| Passo | Formula | Substituicao | Valor |",
              "|---|---|---|---|"]
    for p in mem["passos"]:
        linhas.append(f"| {p['passo']} | {p['formula']} | "
                      f"{p['substituicao']} | {p['valor']} "
                      f"{p['unidade']} |")
    linhas += ["", "Ausencias declaradas (campo do RT/fabricante):"]
    linhas += [f"- {a}" for a in mem["ausencias_declaradas"]]
    linhas += ["", "Veredito: " + mem["veredito"] + ".", "",
               "Selo: " + SELO + ".", ""]
    return "\n".join(linhas)


def gerar(modelo=None, destino=None):
    modelo = modelo or carga_vertical.modelo_caso_carga()
    destino = Path(destino or Path(__file__).parent)
    (destino / "pranchas").mkdir(exist_ok=True)
    arquivos = []
    for nome, svg in pranchas_rodada37(modelo).items():
        (destino / "pranchas" / nome).write_text(svg, encoding="utf-8")
        arquivos.append(f"pranchas/{nome}")
    (destino / "memoria-carga-vertical.md").write_text(
        memoria_markdown(modelo), encoding="utf-8")
    (destino / "memoria-carga-vertical.json").write_text(
        json.dumps({"carga_vertical": carga_vertical.memoria(modelo)},
                   ensure_ascii=False, indent=1), encoding="utf-8")
    arquivos += ["memoria-carga-vertical.md",
                 "memoria-carga-vertical.json"]
    return {"arquivos": arquivos, "selo": SELO}


if __name__ == "__main__":
    print(gerar())
