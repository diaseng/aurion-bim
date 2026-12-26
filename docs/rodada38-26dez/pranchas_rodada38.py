#!/usr/bin/env python3
"""Prancha EST-06 (verificacao de secoes com RT declarado) da
rodada 38. Mesmo federado um GUID, A3/1:20/carimbo Rev. R38,
selo anteprojeto, assinatura RT/ART-RRT vazia. Sem declaracao do
RT, secao/resistencia/solo saem campo vazio nomeado ausencia
declarada; com declaracao, a folha mostra secao, tensao,
utilizacao e a fonte declarada. Exemplo ficticio nao entra na
folha. Norma citada, tabela nao embutida."""
from __future__ import annotations

import json
from pathlib import Path

from comum import SELO
import pranchas
import resistencia_secoes as rs

AUS = rs.AUS


def _base38(*args):
    return pranchas._base(*args).replace("Rev. R33", "Rev. R38")


def _linha(elemento, r, y):
    dem = r["demanda"]
    if elemento in rs.ELEMENTOS_FLEXAO:
        demanda = f"M {dem['momento_knm']:.2f} kN.m · vao {dem['vao_m']:.2f} m"
    elif elemento == "diagonal":
        demanda = f"N axial {dem['axial_kn']:.2f} kN"
    else:
        demanda = f"N total {dem['reacao_total_kn']:.2f} kN"
    if r["estado"] == AUS:
        secao = "secao ____ x ____ m (RT) · sigma_adm ____ (RT)"
        if elemento == "fundacao":
            secao = "area apoio ____ m2 (RT) · sigma solo ____ kPa (RT)"
        verif = "tensao/utilizacao: ausencia declarada"
    elif elemento == "fundacao":
        secao = (f"area apoio declarada "
                 f"{r['area_apoio_total_declarada_m2']:.2f} m2 · "
                 f"sigma solo declarado "
                 f"{r['sigma_adm_solo_declarado_kpa']:.0f} kPa")
        verif = (f"p media {r['pressao_media_kpa']:.2f} kPa · "
                 f"utilizacao {r['utilizacao']:.3f} · {r['estado']}")
    else:
        b, h = r["secao_declarada_m"]
        secao = (f"secao declarada {b:.2f} x {h:.2f} m · "
                 f"sigma_adm declarado "
                 f"{r['sigma_adm_declarado_mpa']:.1f} MPa")
        verif = (f"sigma {r['tensao_mpa']:.2f} MPa · utilizacao "
                 f"{r['utilizacao']:.3f} · {r['estado']}")
    return (f'<text x="70" y="{y}" class="rot">{elemento}: '
            f'{demanda}</text>'
            f'<text x="70" y="{y + 6}" class="nota">{secao}</text>'
            f'<text x="70" y="{y + 12}" class="nota">{verif} · '
            f'GUID {r["guid"][:8]}…</text>')


def _secoes(modelo):
    mem = rs.memoria(modelo)
    r = mem["resultados"]
    linhas = "".join(
        _linha(e, r[e], 78 + i * 22) for i, e in enumerate(rs.ELEMENTOS))
    corpo = f'''
<rect x="62" y="62" width="212" height="118" fill="#f7f8f9"
 stroke="#46525f" stroke-width="0.6"/>
<text x="70" y="72" class="rot">Verificacao por elemento — demanda do modelo, secao/resistencia do RT</text>
{linhas}
<text x="70" y="196" class="nota">declarados: {", ".join(mem["elementos_declarados"]) or "nenhum"} · ausencia declarada: {", ".join(mem["elementos_ausencia_declarada"]) or "nenhum"}</text>
<text x="70" y="204" class="nota">armadura/cisalhamento/flambagem/ligacoes/distribuicao sapatas: ausencia declarada (RT)</text>'''
    notas = [
        "Demanda das rodadas 36-37 no mesmo modelo; secao, material,",
        "resistencia, E, area de apoio e solo so com declaracao do RT",
        "com fonte nomeada. Sem declaracao: ausencia declarada, campo",
        "vazio. Sem veredito do software; executivo so com RT/ART-RRT.",
    ]
    guids = {k: mem["guids"][k] for k in (
        "telhado-cozinha", "escada-interna-casa", "rampa-acesso-casa",
        "verificacao-secoes-rt", "sapata-cozinha")}
    return _base38("Verificacao de secoes — RT declarado",
                   "EST-06", "Estrutural",
                   "ABNT NBR 6492, NBR 6118, NBR 7190/8800 conforme "
                   "aplicavel, NBR 6122 (fundacoes), NBR 6120/8681",
                   notas, guids).replace("{corpo}", corpo)


def pranchas_rodada38(modelo):
    return {"EST-06-secoes-rt-declarado.svg": _secoes(modelo)}


def memoria_markdown(modelo):
    mem = rs.memoria(modelo)
    ex = rs.memoria_exemplo_ficticio(modelo)
    linhas = ["# Memoria resistencia e secoes com RT declarado "
              "(rodada 38)", "",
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
    linhas += ["", "Ausencias declaradas (campo do RT/geotecnia):"]
    linhas += [f"- {a}" for a in mem["ausencias_declaradas"]]
    linhas += ["", "Veredito: " + mem["veredito"] + ".", "",
               "Selo: " + SELO + ".", ""]
    return "\n".join(linhas)


def gerar(modelo=None, destino=None):
    modelo = modelo or rs.modelo_caso_resistencia()
    destino = Path(destino or Path(__file__).parent)
    (destino / "pranchas").mkdir(exist_ok=True)
    arquivos = []
    for nome, svg in pranchas_rodada38(modelo).items():
        (destino / "pranchas" / nome).write_text(svg, encoding="utf-8")
        arquivos.append(f"pranchas/{nome}")
    (destino / "memoria-resistencia-secoes.md").write_text(
        memoria_markdown(modelo), encoding="utf-8")
    (destino / "memoria-resistencia-secoes.json").write_text(
        json.dumps({"resistencia_secoes": rs.memoria(modelo),
                    "exemplo_ficticio":
                        rs.memoria_exemplo_ficticio(modelo)},
                   ensure_ascii=False, indent=1), encoding="utf-8")
    arquivos += ["memoria-resistencia-secoes.md",
                 "memoria-resistencia-secoes.json"]
    return {"arquivos": arquivos, "selo": SELO}


if __name__ == "__main__":
    print(gerar())
