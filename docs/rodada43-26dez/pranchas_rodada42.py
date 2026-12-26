#!/usr/bin/env python3
"""Prancha EST-10 (quadro de calculo RT: demanda x declaracao,
ancoragem/estribos) da rodada 42 + indice R42 das 17 folhas
(CSV/JSON/MD). Mesmo federado um GUID, A3/1:20/carimbo Rev. R42,
selo anteprojeto, assinatura RT/ART-RRT vazia. Demanda vem do
modelo; ancoragem/emenda/estribo sem declaracao do RT saem campo
vazio nomeado ausencia declarada. Exemplo ficticio nao entra na
folha. Norma citada, tabela nao embutida. Pacote nao e executivo
sem RT assinando."""
from __future__ import annotations

import csv
import io
import json
from pathlib import Path

from comum import SELO
import pranchas
import calculo_rt as cr

AUS = cr.AUS


def _base42(*args):
    return pranchas._base(*args).replace("Rev. R33", "Rev. R42")


def _calculo(modelo):
    mem = cr.memoria(modelo)
    q = mem["quadro_demanda"]
    linhas = [
        f"P1 escada: momento {q['escada']['momento_knm']:.3f} "
        f"kN.m · vao {q['escada']['vao_m']:.2f} m (modelo)",
        f"P2 rampa: momento {q['rampa']['momento_knm']:.3f} "
        f"kN.m · vao {q['rampa']['vao_m']:.2f} m (modelo)",
        f"P3 fundacao: reacao total "
        f"{q['fundacao']['reacao_total_kn']:.3f} kN (modelo)",
        f"fachadas: frontal {q['fachada_frontal_m2']:.2f} m2 · "
        f"total {q['fachada_total_m2']:.2f} m2 (niveis do modelo)",
    ]
    for elemento in ("escada", "rampa", "fundacao"):
        d = mem["ancoragem_estribos"][elemento]
        if d["estado"] == AUS:
            linhas.append(
                f"{d['posicao']} {elemento}: ancoragem ____ m · "
                "emenda ____ · estribo ____ mm a cada ____ m (RT)")
        else:
            linhas.append(
                f"{d['posicao']} {elemento}: ancoragem total "
                f"{d['ancoragem_total_m']:.2f} m · "
                f"{d['quantidade_estribos']} estribos · "
                f"{d['comprimento_estribos_m']:.2f} m "
                "(soma declarada, sem veredito)")
    textos = "".join(
        f'<text x="70" y="{92 + i * 14}" class="nota">{t}</text>'
        for i, t in enumerate(linhas))
    corpo = f'''
<rect x="62" y="62" width="212" height="132" fill="#f7f8f9"
 stroke="#46525f" stroke-width="0.6"/>
<text x="70" y="72" class="rot">Quadro de calculo — demanda do modelo x declaracao do RT</text>
{textos}
<text x="70" y="202" class="nota">declarado: {"sim" if mem["declarado"] else "nenhum"} · ausencia declarada: {"nenhum" if mem["declarado"] else "ancoragem/emenda/estribos"}</text>
<text x="70" y="212" class="nota">indice R42: 17 folhas · preco: ausencia declarada</text>'''
    notas = [
        "Demanda calculada no modelo; ancoragem, emenda e",
        "estribos so com declaracao do RT com fonte, posicao",
        "a posicao. Aritmetica do declarado, sem formula",
        "normativa nem veredito. Executivo so com RT/ART-RRT.",
    ]
    guids = {k: mem["guids"][k] for k in (
        "armadura-detalhamento-rt", "fundacao-solo-rt",
        "pranchas-executivas-rt", "calculo-rt-consolidado")}
    return _base42("Quadro de calculo — RT declarado",
                   "EST-10", "Estrutural",
                   "ABNT NBR 6118, NBR 7480, NBR 6122, NBR 6492",
                   notas, guids).replace("{corpo}", corpo)


def pranchas_rodada42(modelo):
    return {"EST-10-calculo-rt.svg": _calculo(modelo)}


def indice_csv(modelo, conteudos):
    idx = cr.indice_r42(modelo, conteudos)
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["folha", "disciplina", "arquivo",
                "escala_declarada", "revisao_pacote", "estado",
                "executivo", "pendencia_rt", "sha256"])
    for f in idx["folhas"]:
        w.writerow([f["folha"], f["disciplina"], f["arquivo"],
                    f["escala_declarada"], f["revisao_pacote"],
                    f["estado"], f["executivo"], f["pendencia_rt"],
                    f["sha256"]])
    return buf.getvalue()


def memoria_markdown(modelo, conteudos):
    mem = cr.memoria(modelo)
    ex = cr.memoria_exemplo_ficticio(modelo)
    idx = cr.indice_r42(modelo, conteudos)
    q = mem["quadro_demanda"]
    linhas = ["# Memoria calculo RT consolidado (rodada 42)", "",
              mem["projeto_tipo"] + ".", "",
              f"Demanda do modelo: P1 escada momento "
              f"{q['escada']['momento_knm']:.3f} kN.m, P2 rampa "
              f"{q['rampa']['momento_knm']:.3f} kN.m, P3 "
              f"fundacao reacao total "
              f"{q['fundacao']['reacao_total_kn']:.3f} kN, "
              f"fachadas {q['fachada_total_m2']:.2f} m2.", "",
              "Declaracao de ancoragem/estribos do RT: "
              + ("registrada" if mem["declarado"]
                 else "nenhuma — ausencia declarada") + ".", "",
              f"Indice R42: {idx['total_folhas']} folhas, todas "
              "anteprojeto; executivo bloqueado sem assinatura "
              "do RT + ART/RRT em cada folha.", "",
              "| Folha | Disciplina | Pendencia RT | SHA-256 |",
              "|---|---|---|---|"]
    for folha in idx["folhas"]:
        linhas.append(f"| {folha['folha']} | "
                      f"{folha['disciplina']} | "
                      f"{folha['pendencia_rt']} | "
                      f"{folha['sha256'][:16]}… |")
    linhas += ["", "Normas citadas: "
               + "; ".join(mem["normas_citadas"]) + ".", "",
               "## Exemplo ficticio (so aritmetica, nao aplicado)",
               "", ex["exemplo"] + ".", "",
               "Ausencias declaradas (campo do RT):"]
    linhas += [f"- {a}" for a in mem["ausencias_declaradas"]]
    linhas += ["", "Veredito: " + mem["veredito"] + ".", "",
               "Selo: " + SELO + ".", ""]
    return "\n".join(linhas)


def gerar(modelo=None, destino=None):
    modelo = modelo or cr.modelo_caso_calculo_rt()
    destino = Path(destino or Path(__file__).parent)
    (destino / "pranchas").mkdir(exist_ok=True)
    novas = pranchas_rodada42(modelo)
    arquivos = []
    for nome, svg in novas.items():
        (destino / "pranchas" / nome).write_text(svg,
                                                 encoding="utf-8")
        arquivos.append(f"pranchas/{nome}")
    conteudos = dict(novas)
    for _codigo, _disc, arquivo, _pend in cr.FOLHAS_R42:
        caminho = destino / "pranchas" / arquivo
        if arquivo not in conteudos and caminho.exists():
            conteudos[arquivo] = caminho.read_text(
                encoding="utf-8")
    (destino / "indice-calculo-rt.csv").write_text(
        indice_csv(modelo, conteudos), encoding="utf-8")
    (destino / "memoria-calculo-rt.md").write_text(
        memoria_markdown(modelo, conteudos), encoding="utf-8")
    (destino / "memoria-calculo-rt.json").write_text(
        json.dumps({"calculo_rt": cr.memoria(modelo),
                    "indice_r42": cr.indice_r42(modelo, conteudos),
                    "exemplo_ficticio":
                        cr.memoria_exemplo_ficticio(modelo)},
                   ensure_ascii=False, indent=1),
        encoding="utf-8")
    arquivos += ["indice-calculo-rt.csv", "memoria-calculo-rt.md",
                 "memoria-calculo-rt.json"]
    return {"arquivos": arquivos, "selo": SELO}


if __name__ == "__main__":
    print(gerar())
