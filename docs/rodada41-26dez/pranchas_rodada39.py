#!/usr/bin/env python3
"""Prancha EST-07 (armadura/detalhamento com RT declarado) da
rodada 39. Mesmo federado um GUID, A3/1:20/carimbo Rev. R39,
selo anteprojeto, assinatura RT/ART-RRT vazia. Sem declaracao do
RT, o quadro de barras sai campo vazio nomeado ausencia declarada;
com declaracao, a folha mostra posicao, quantidade, bitola,
comprimento, As, massa e a fonte declarada. Exemplo ficticio nao
entra na folha. Norma citada, tabela nao embutida."""
from __future__ import annotations

import json
from pathlib import Path

from comum import SELO
import armadura as arm
import pranchas

AUS = arm.AUS


def _base39(*args):
    return pranchas._base(*args).replace("Rev. R33", "Rev. R39")


def _linha(elemento, r, y):
    dem = r["demanda"]
    if elemento == "fundacao":
        demanda = f"N total {dem['reacao_total_kn']:.2f} kN"
    else:
        demanda = (f"M {dem['momento_knm']:.2f} kN.m · "
                   f"vao {dem['vao_m']:.2f} m")
    if r["estado"] == AUS:
        barras = ("__ barras x diam. ____ mm · L ____ m · "
                  "cobrimento ____ mm (RT)")
        verif = "As/massa: ausencia declarada"
    else:
        barras = (f"{r['quantidade_barras_declarada']} barras x "
                  f"diam. {r['bitola_declarada_mm']:.1f} mm · "
                  f"L {r['comprimento_barra_declarado_m']:.2f} m · "
                  f"cobrimento {r['cobrimento_declarado_mm']:.0f} mm")
        massa = (f"{r['massa_kg']:.2f} kg"
                 if r["massa_kg"] != AUS else "massa ausencia")
        verif = (f"As {r['as_mm2']:.1f} mm2 · L total "
                 f"{r['comprimento_total_m']:.2f} m · {massa} · "
                 f"{r['estado']}")
    return (f'<text x="70" y="{y}" class="rot">{r["posicao"]} '
            f'{elemento}: {demanda}</text>'
            f'<text x="70" y="{y + 6}" class="nota">{barras}</text>'
            f'<text x="70" y="{y + 12}" class="nota">{verif} · '
            f'GUID {r["guid"][:8]}…</text>')


def _armadura(modelo):
    mem = arm.memoria(modelo)
    r = mem["resultados"]
    linhas = "".join(
        _linha(e, r[e], 82 + i * 24)
        for i, e in enumerate(arm.ELEMENTOS))
    massa = (f"{mem['massa_total_kg']:.2f} kg"
             if mem["massa_total_kg"] != AUS else "ausencia declarada")
    corpo = f'''
<rect x="62" y="62" width="212" height="118" fill="#f7f8f9"
 stroke="#46525f" stroke-width="0.6"/>
<text x="70" y="72" class="rot">Quadro de barras — demanda do modelo, armadura do RT</text>
{linhas}
<text x="70" y="162" class="nota">massa total declarada: {massa} · preco: ausencia declarada</text>
<text x="70" y="172" class="nota">declarados: {", ".join(mem["elementos_declarados"]) or "nenhum"} · ausencia declarada: {", ".join(mem["elementos_ausencia_declarada"]) or "nenhum"}</text>
<text x="70" y="182" class="nota">As requerido/ancoragem/emenda/estribos/fissuracao: ausencia declarada (RT)</text>
<text x="70" y="192" class="nota">detalhe de dobra/gancho: campo do RT, nao desenhado sem declaracao</text>'''
    notas = [
        "Demanda das rodadas 37-38 no mesmo modelo; bitola,",
        "quantidade, comprimento, cobrimento e densidade so com",
        "declaracao do RT com fonte nomeada. Sem declaracao:",
        "ausencia declarada, campo vazio. Sem veredito do software;",
        "executivo so com RT/ART-RRT.",
    ]
    guids = {k: mem["guids"][k] for k in (
        "escada-interna-casa", "rampa-acesso-casa",
        "sapata-cozinha", "armadura-detalhamento-rt")}
    return _base39("Armadura e detalhamento — RT declarado",
                   "EST-07", "Estrutural",
                   "ABNT NBR 6492, NBR 6118, NBR 7480 (aco para "
                   "armaduras), NBR 6122 (fundacoes), NBR 6120/8681",
                   notas, guids).replace("{corpo}", corpo)


def pranchas_rodada39(modelo):
    return {"EST-07-armadura-rt-declarado.svg": _armadura(modelo)}


def memoria_markdown(modelo):
    mem = arm.memoria(modelo)
    ex = arm.memoria_exemplo_ficticio(modelo)
    linhas = ["# Memoria armadura e detalhamento com RT declarado "
              "(rodada 39)", "",
              mem["projeto_tipo"] + ".", "",
              "Demandas: " + mem["demandas_fonte"] + ".", "",
              "Elementos declarados pelo RT: "
              + (", ".join(mem["elementos_declarados"]) or "nenhum")
              + ". Ausencia declarada: "
              + (", ".join(mem["elementos_ausencia_declarada"])
                 or "nenhum") + ".", "",
              "Normas citadas: " + "; ".join(mem["normas_citadas"])
              + ".", "",
              "## Exemplo ficticio (so aritmetica, nao aplicado)",
              "", ex["exemplo"] + ".", "",
              "| Passo | Formula | Substituicao | Valor |",
              "|---|---|---|---|"]
    for p in ex["passos"]:
        linhas.append(f"| {p['passo']} | {p['formula']} | "
                      f"{p['substituicao']} | {p['valor']} "
                      f"{p['unidade']} |")
    linhas += ["", "Quadro de barras do exemplo ficticio:"]
    for q in ex["quadro_barras"]:
        linhas.append(f"- {q['posicao']} {q['elemento']}: "
                      f"{q['quantidade']} x diam. "
                      f"{q['bitola_mm']:.1f} mm, L "
                      f"{q['comprimento_m']:.2f} m, As "
                      f"{q['as_mm2']:.1f} mm2, massa "
                      f"{q['massa_kg']} kg")
    linhas += ["", "Ausencias declaradas (campo do RT):"]
    linhas += [f"- {a}" for a in mem["ausencias_declaradas"]]
    linhas += ["", "Veredito: " + mem["veredito"] + ".", "",
               "Selo: " + SELO + ".", ""]
    return "\n".join(linhas)


def gerar(modelo=None, destino=None):
    modelo = modelo or arm.modelo_caso_armadura()
    destino = Path(destino or Path(__file__).parent)
    (destino / "pranchas").mkdir(exist_ok=True)
    arquivos = []
    for nome, svg in pranchas_rodada39(modelo).items():
        (destino / "pranchas" / nome).write_text(svg, encoding="utf-8")
        arquivos.append(f"pranchas/{nome}")
    (destino / "memoria-armadura.md").write_text(
        memoria_markdown(modelo), encoding="utf-8")
    (destino / "memoria-armadura.json").write_text(
        json.dumps({"armadura": arm.memoria(modelo),
                    "exemplo_ficticio":
                        arm.memoria_exemplo_ficticio(modelo)},
                   ensure_ascii=False, indent=1), encoding="utf-8")
    arquivos += ["memoria-armadura.md", "memoria-armadura.json"]
    return {"arquivos": arquivos, "selo": SELO}


if __name__ == "__main__":
    print(gerar())
