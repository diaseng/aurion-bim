#!/usr/bin/env python3
"""Pranchas CAL-01, HID-03 e ELE-03 (calculo completo RT por
disciplinas) da rodada 43 + indice R43 das 20 folhas (CSV/JSON/MD).
Mesmo federado um GUID, A3/1:20/carimbo Rev. R43, selo anteprojeto,
assinatura RT/ART-RRT vazia. Demanda vem do modelo; dimensionamento
comercial/real sem declaracao do RT sai campo vazio nomeado
ausencia declarada. Exemplo ficticio nao entra nas folhas. Norma
citada, tabela nao embutida. Pacote nao e executivo sem RT
assinando cada folha."""
from __future__ import annotations

import csv
import io
import json
from pathlib import Path

from comum import SELO
import pranchas
import calculo_disciplinas as cd

AUS = cd.AUS


def _base43(*args):
    return pranchas._base(*args).replace("Rev. R33", "Rev. R43")


def _quadro(modelo):
    mem = cd.memoria(modelo)
    linhas = []
    for linha in mem["quadro_disciplinas"]["linhas"]:
        linhas.append(
            f"{linha['disciplina'][:3].upper()} {linha['item']}: "
            f"{linha['valor']:.3f} {linha['unidade']} "
            f"(modelo) -> {linha['folha']}")
    textos = "".join(
        f'<text x="70" y="{88 + i * 7.5}" class="nota">{t}</text>'
        for i, t in enumerate(linhas))
    corpo = f'''
<rect x="62" y="62" width="220" height="140" fill="#f7f8f9"
 stroke="#46525f" stroke-width="0.6"/>
<text x="70" y="74" class="rot">Quadro geral — demanda do modelo por disciplina x declaracao do RT</text>
{textos}
<text x="70" y="214" class="nota">comercial/real declarado: {"sim" if mem["declarado"] else "nenhum"} · ausencia declarada: {"nenhum" if mem["declarado"] else "diametros, volume, secao e protecao"}</text>
<text x="70" y="222" class="nota">indice R43: 20 folhas · preco: ausencia declarada</text>'''
    notas = [
        "Demanda calculada no modelo, disciplina a disciplina;",
        "dimensionamento comercial/real so com declaracao do",
        "RT com fonte, item a item. Diferenca aritmetica do",
        "declarado, sem suficiencia nem veredito. Executivo",
        "so com RT/ART-RRT assinando cada folha.",
    ]
    guids = {k: mem["guids"][k] for k in (
        "calculo-rt-consolidado", "pranchas-executivas-rt",
        "calculo-disciplinas-rt")}
    return _base43("Quadro geral de calculo — disciplinas RT",
                   "CAL-01", "Calculo",
                   "ABNT NBR 6118, NBR 5626, NBR 8160, NBR 5410, "
                   "NBR 6492",
                   notas, guids).replace("{corpo}", corpo)


def _disciplina(modelo, disciplina, folha, titulo, normas):
    mem = cd.memoria(modelo)
    linhas = []
    for linha in mem["quadro_disciplinas"]["linhas"]:
        if linha["disciplina"] == disciplina:
            linhas.append(
                f"{linha['item']}: {linha['valor']:.3f} "
                f"{linha['unidade']} (modelo)")
    for item, det in mem["comercial_declarado"].items():
        if det["disciplina"] != disciplina:
            continue
        if det["estado"] == AUS:
            linhas.append(
                f"{det['rotulo']}: ____ {det['unidade']} (RT) · "
                f"requerido {det['requerido']:.3f} "
                f"{det['unidade']}")
        else:
            linhas.append(
                f"{det['rotulo']}: {det['declarado']:.3f} "
                f"{det['unidade']} declarado · diferenca "
                f"{det['diferenca_aritmetica']:.3f} "
                f"{det['unidade']} (sem veredito)")
    textos = "".join(
        f'<text x="70" y="{92 + i * 14}" class="nota">{t}</text>'
        for i, t in enumerate(linhas))
    corpo = f'''
<rect x="62" y="62" width="220" height="132" fill="#f7f8f9"
 stroke="#46525f" stroke-width="0.6"/>
<text x="70" y="74" class="rot">{titulo} — demanda do modelo x declaracao do RT</text>
{textos}
<text x="70" y="202" class="nota">declarado: {"sim" if mem["declarado"] else "nenhum"} · ausencia declarada: comercial/real do RT</text>
<text x="70" y="212" class="nota">indice R43: 20 folhas · preco: ausencia declarada</text>'''
    notas = [
        "Requerido continuo calculado no modelo; comercial/",
        "real so com declaracao do RT com fonte. Diferenca",
        "aritmetica nomeada, sem suficiencia nem veredito.",
        "Executivo so com RT/ART-RRT assinando a folha.",
    ]
    guids = {k: mem["guids"][k] for k in (
        "calculo-rt-consolidado", "calculo-disciplinas-rt")}
    return _base43(titulo + " — RT declarado", folha, disciplina,
                   normas, notas, guids).replace("{corpo}", corpo)


def pranchas_rodada43(modelo):
    return {
        "CAL-01-quadro-disciplinas-rt.svg": _quadro(modelo),
        "HID-03-calculo-hidraulico-rt.svg": _disciplina(
            modelo, "Hidraulica", "HID-03",
            "Calculo hidraulico",
            "ABNT NBR 5626, NBR 8160, NBR 6492"),
        "ELE-03-calculo-eletrico-rt.svg": _disciplina(
            modelo, "Eletrica", "ELE-03", "Calculo eletrico",
            "ABNT NBR 5410, NBR 6492"),
    }


def indice_csv(modelo, conteudos):
    idx = cd.indice_r43(modelo, conteudos)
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
    mem = cd.memoria(modelo)
    ex = cd.memoria_exemplo_ficticio(modelo)
    idx = cd.indice_r43(modelo, conteudos)
    linhas = ["# Memoria calculo completo RT disciplinas "
              "(rodada 43)", "",
              mem["projeto_tipo"] + ".", "",
              "Quadro geral: "
              f"{mem['quadro_disciplinas']['total_linhas']} linhas "
              "de demanda do modelo em "
              + ", ".join(mem["quadro_disciplinas"]["disciplinas"])
              + ", cada linha com GUID e folha de destino.", ""]
    for linha in mem["quadro_disciplinas"]["linhas"]:
        linhas.append(
            f"- {linha['disciplina']}: {linha['item']} = "
            f"{linha['valor']} {linha['unidade']} "
            f"({linha['folha']}, GUID {linha['guid']})")
    linhas += ["",
               "Declaracao comercial/real do RT: "
               + ("registrada" if mem["declarado"]
                  else "nenhuma — ausencia declarada") + ".", "",
               f"Indice R43: {idx['total_folhas']} folhas, todas "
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
    modelo = modelo or cd.modelo_caso_disciplinas()
    destino = Path(destino or Path(__file__).parent)
    (destino / "pranchas").mkdir(exist_ok=True)
    novas = pranchas_rodada43(modelo)
    arquivos = []
    for nome, svg in novas.items():
        (destino / "pranchas" / nome).write_text(svg,
                                                 encoding="utf-8")
        arquivos.append(f"pranchas/{nome}")
    conteudos = dict(novas)
    for _codigo, _disc, arquivo, _pend in cd.FOLHAS_R43:
        caminho = destino / "pranchas" / arquivo
        if arquivo not in conteudos and caminho.exists():
            conteudos[arquivo] = caminho.read_text(
                encoding="utf-8")
    (destino / "indice-disciplinas-rt.csv").write_text(
        indice_csv(modelo, conteudos), encoding="utf-8")
    (destino / "memoria-disciplinas-rt.md").write_text(
        memoria_markdown(modelo, conteudos), encoding="utf-8")
    (destino / "memoria-disciplinas-rt.json").write_text(
        json.dumps({"calculo_disciplinas": cd.memoria(modelo),
                    "indice_r43": cd.indice_r43(modelo, conteudos),
                    "exemplo_ficticio":
                        cd.memoria_exemplo_ficticio(modelo)},
                   ensure_ascii=False, indent=1),
        encoding="utf-8")
    arquivos += ["indice-disciplinas-rt.csv",
                 "memoria-disciplinas-rt.md",
                 "memoria-disciplinas-rt.json"]
    return {"arquivos": arquivos, "selo": SELO}


if __name__ == "__main__":
    print(gerar())
