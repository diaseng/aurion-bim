#!/usr/bin/env python3
"""Pranchas ONB-01 e ONB-02 (primeiro projeto + CI/merge) da
rodada 51 + indice R51 das 39 folhas (CSV/JSON/MD) e PDF A3
regenerado (capa + 39 folhas). Mesmo federado um GUID, A3
paisagem, 1:20 declarada, carimbo Rev. R51, selo anteprojeto,
assinatura RT/ART-RRT vazia. Actions/check/merge/cliente real
sao ausencia declarada nomeada, nao afirmacao."""
from __future__ import annotations

import csv
import io
import json
from pathlib import Path

from comum import SELO
import ci_preparo as ci
import onboarding as onb
import pacote_pdf as pp
import pranchas

AUS = onb.AUS


def _base51(*args):
    return pranchas._base(*args).replace("Rev. R33", "Rev. R51")


def _folha(titulo, codigo, disciplina, normas, linhas, rodape,
           notas, guids):
    textos = "".join(
        f'<text x="70" y="{88 + i * 9}" class="nota">{t}</text>'
        for i, t in enumerate(linhas))
    corpo = f"""
<rect x="62" y="62" width="220" height="140" fill="#f7f8f9"
 stroke="#46525f" stroke-width="0.6"/>
<text x="70" y="74" class="rot">{titulo}</text>
{textos}
<text x="70" y="214" class="nota">{rodape[0]}</text>
<text x="70" y="222" class="nota">{rodape[1]}</text>"""
    return _base51(titulo, codigo, disciplina, normas, notas,
                   guids).replace("{corpo}", corpo)


def _guids(modelo):
    nomes = {i["nome"]: i["guid"]
             for i in modelo.instancias.values()}
    return {"pacote-pdf-pranchas": nomes["pacote-pdf-pranchas"],
            "primeiro-projeto": nomes["primeiro-projeto"]}


def _onb01(modelo):
    linhas = [
        "intake guiado: nome, municipio, frente x profundidade",
        "uso na regua de Lavras: 10x20 so unifamiliar/popular",
        "multifamiliar/misto/economico: 300 m2 e frente 12 m",
        "fora da regua: recusa nomeada, sem clamp nem encolher",
        "comando: aurion.py novo --entrada intake.json",
        "etapas: terreno, uso, modelo, folhas, RT (5)",
        "certidao de zoneamento: ____ (ausencia declarada)",
        "assinatura RT/ART-RRT: ____ em cada folha",
    ]
    return _folha(
        "Primeiro projeto guiado", "ONB-01", "Primeiro projeto",
        "LC 156/2008 Anexo III, ABNT NBR 6492", linhas,
        ["indice R51: 39 folhas · ONB-02 CI e merge",
         "anteprojeto: executivo so com RT + ART/RRT"],
        ["Exemplo ficticio nao e levantamento de cliente;",
         "certidao antes de compromisso, veredito do RT.",
         "Mesmo GUID do intake as folhas e ao IFC.",
         "Software e ferramenta; quem assina e o RT."],
        _guids(modelo))


def _onb02(modelo):
    linhas = [
        "check runs do PR: 0 (Actions desligado no repo)",
        "dono: Settings, Actions, General, permitir, Save",
        "proposta sem mascara: cache, timeout, so leitura",
        "hf_deploy na main publica se secrets existirem",
        "proposta: deploy so manual, dono decide no merge",
        "primeiro check vermelho: corrigir, nunca remascarar",
        "merge: ____ (aprovacao nomeada do dono)",
        "licenca/cobranca/cliente: ____ (ausencia)",
    ]
    return _folha(
        "CI, merge e checklist", "ONB-02", "Primeiro projeto",
        "ABNT NBR 6492, buildingSMART IFC4", linhas,
        ["indice R51: 39 folhas · ordem de merge no relatorio",
         "CI nao afirmado ate o primeiro check ser lido"],
        ["Check verde nao aprova projeto nem substitui RT;",
         "merge sem ler check e sem revisar hf_deploy",
         "publica demo se secrets estiverem definidos.",
         "Veredito e do RT; software e ferramenta."],
        _guids(modelo))


def pranchas_rodada51(modelo):
    return {"ONB-01-primeiro-projeto.svg": _onb01(modelo),
            "ONB-02-ci-merge-checklist.svg": _onb02(modelo)}


def indice_csv(modelo, conteudos):
    idx = onb.indice_r51(modelo, conteudos)
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["folha", "disciplina", "arquivo", "pagina_pdf",
                "escala_declarada", "revisao_pacote", "estado",
                "executivo", "pendencia_rt", "sha256"])
    for f in idx["folhas"]:
        w.writerow([f["folha"], f["disciplina"], f["arquivo"],
                    f["pagina_pdf"], f["escala_declarada"],
                    f["revisao_pacote"], f["estado"],
                    f["executivo"], f["pendencia_rt"],
                    f["sha256"]])
    return buf.getvalue()


def memoria_markdown(modelo, manifesto):
    r = onb.resumo(modelo)
    linhas = ["# Primeiro projeto e CI — rodada 51", "",
              f"Versao {r['versao']} · {r['abas']} abas · "
              f"{r['folhas']} folhas · PDF "
              f"{manifesto['paginas']} paginas A3.", "",
              "Anteprojeto; selo RT vazio. CI nao afirmado: "
              "check runs 0, Actions desligado (clique do "
              "dono).", "", "## Ordem de merge"]
    linhas += [f"- {p}" for p in ci.ORDEM_MERGE]
    linhas += ["", "## Ausencias declaradas"]
    linhas += [f"- {a}" for a in onb.AUSENCIAS]
    return "\n".join(linhas) + "\n"


def gerar(destino=None):
    destino = Path(destino or Path(__file__).resolve().parent)
    modelo = onb.modelo_caso_onboarding()
    (destino / "pranchas").mkdir(exist_ok=True)
    novas = pranchas_rodada51(modelo)
    for nome, svg in novas.items():
        (destino / "pranchas" / nome).write_text(
            svg, encoding="utf-8")
    conteudos = dict(novas)
    svgs = []
    for codigo, disc, arquivo, pend in onb.FOLHAS_R51:
        caminho = destino / "pranchas" / arquivo
        texto = caminho.read_text(encoding="utf-8")
        conteudos[arquivo] = texto
        svgs.append((codigo, disc, arquivo, pend, texto))
    pdf, manifesto = pp.gerar_pdf(svgs)
    manifesto = {**manifesto, "revisao": "R51"}
    (destino / "pacote-pranchas.pdf").write_bytes(pdf)
    (destino / "manifesto-pdf.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=1),
        encoding="utf-8")
    (destino / "indice-onboarding.csv").write_text(
        indice_csv(modelo, conteudos), encoding="utf-8")
    (destino / "memoria-onboarding.md").write_text(
        memoria_markdown(modelo, manifesto), encoding="utf-8")
    (destino / "memoria-onboarding.json").write_text(
        json.dumps({"onboarding": onb.memoria(modelo, conteudos),
                    "ci": ci.checklist(),
                    "manifesto_pdf": manifesto},
                   ensure_ascii=False, indent=1),
        encoding="utf-8")
    (destino / "checklist-ci-merge.json").write_text(
        json.dumps(ci.checklist(), ensure_ascii=False, indent=1),
        encoding="utf-8")
    (destino / "intake-exemplo.json").write_text(
        json.dumps(onb.INTAKE_EXEMPLO, ensure_ascii=False,
                   indent=1), encoding="utf-8")
    return {"folhas": len(onb.FOLHAS_R51), "pdf": manifesto,
            "selo": SELO}


if __name__ == "__main__":
    print(gerar())
