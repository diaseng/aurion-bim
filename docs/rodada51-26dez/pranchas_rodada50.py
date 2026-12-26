#!/usr/bin/env python3
"""Pranchas PDF-01 e PDF-02 (pacote PDF das pranchas) da
rodada 50 + indice R50 das 37 folhas (CSV/JSON/MD), PDF A3
vetorial unico (capa/indice + 37 folhas) e manifesto do PDF.
Mesmo federado um GUID, A3 paisagem, 1:20 declarada, carimbo
Rev. R50, selo anteprojeto, assinatura RT/ART-RRT vazia.
Assinatura digital, conferencia impressa, licenca e cobranca
sem decisao saem campo vazio nomeado ausencia declarada.
Pacote nao e executivo sem RT assinando cada folha."""
from __future__ import annotations

import csv
import io
import json
from pathlib import Path

from comum import SELO
import pacote_pdf as pp
import pranchas

AUS = pp.AUS


def _base50(*args):
    return pranchas._base(*args).replace("Rev. R33", "Rev. R50")


def _folha(titulo, codigo, disciplina, normas, linhas, rodape,
           notas, guids):
    textos = "".join(
        f'<text x="70" y="{88 + i * 9}" class="nota">{t}</text>'
        for i, t in enumerate(linhas))
    corpo = f'''
<rect x="62" y="62" width="220" height="140" fill="#f7f8f9"
 stroke="#46525f" stroke-width="0.6"/>
<text x="70" y="74" class="rot">{titulo}</text>
{textos}
<text x="70" y="214" class="nota">{rodape[0]}</text>
<text x="70" y="222" class="nota">{rodape[1]}</text>'''
    return _base50(titulo, codigo, disciplina, normas, notas,
                   guids).replace("{corpo}", corpo)


def _guids(modelo):
    nomes = {i["nome"]: i["guid"]
             for i in modelo.instancias.values()}
    return {"entrega-comercial": nomes["entrega-comercial"],
            "pacote-pdf-pranchas": nomes["pacote-pdf-pranchas"]}


def _pdf01(modelo):
    linhas = [
        "um PDF A3 paisagem: capa/indice + 37 folhas",
        "vetorial, biblioteca padrao, sem dependencia externa",
        "comando: python3 aurion.py pdf --saida &lt;arquivo.pdf&gt;",
        "escala declarada 1:20 · imprimir em 100% (A3)",
        "subconjunto SVG declarado; fora dele recusa nomeada",
        "assinatura digital: ____ (ausencia declarada)",
        "licenca/cobranca: ____ (decisao do dono)",
        "assinatura RT/ART-RRT: ____ em cada folha",
    ]
    return _folha(
        "Pacote PDF das pranchas", "PDF-01", "Pacote PDF",
        "ISO 32000 (PDF), ABNT NBR 6492", linhas,
        ["indice R50: 37 folhas · PDF-02 conferencia",
         "anteprojeto: executivo so com RT + ART/RRT"],
        ["PDF gerado do mesmo SVG das pranchas;",
         "carimbo e selo vem da folha, nao do conversor.",
         "Fonte padrao do PDF, sem embutir arquivo.",
         "Veredito e do RT; software e ferramenta."],
        _guids(modelo))


def _pdf02(modelo):
    linhas = [
        "indice R50: 37 folhas com pagina e SHA-256 do SVG",
        "capa lista folha, disciplina e pagina do PDF",
        "manifesto do PDF com bytes e SHA-256 do arquivo",
        "conferencia impressa A3 pelo RT: ____",
        "cota so vale impressa em 100%; fora disso, nao medir",
        "21 campos do RT: 0/21 (intake R49 pronto)",
        "abertura do IFC em terceiro: ____ (ausencia)",
        "certificado: false · assinatura RT: ____",
    ]
    return _folha(
        "Indice e conferencia do PDF", "PDF-02", "Pacote PDF",
        "ABNT NBR 6492, buildingSMART IFC4", linhas,
        ["indice R50: 37 folhas · manifesto com SHA-256",
         "anteprojeto: executivo so com RT + ART/RRT"],
        ["Hash confere o arquivo, nao aprova o projeto;",
         "declarar nao e aprovar: veredito e do RT",
         "assinando cada folha com ART/RRT.",
         "Terceiro segue ausencia declarada nomeada."],
        _guids(modelo))


def pranchas_rodada50(modelo):
    return {
        "PDF-01-pacote-pranchas.svg": _pdf01(modelo),
        "PDF-02-indice-conferencia.svg": _pdf02(modelo),
    }


def indice_csv(modelo, conteudos):
    idx = pp.indice_r50(modelo, conteudos)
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


def memoria_markdown(modelo, conteudos, manifesto):
    mem = pp.memoria(modelo)
    idx = pp.indice_r50(modelo, conteudos)
    linhas = ["# Memoria pacote PDF das pranchas (rodada 50)",
              "", mem["projeto_tipo"] + ".", "",
              f"PDF A3 paisagem unico: {manifesto['paginas']} "
              f"paginas (capa/indice + {manifesto['folhas']} "
              f"folhas), {manifesto['bytes']} bytes, SHA-256 "
              f"{manifesto['sha256'][:16]}…, escala declarada "
              "1:20, gerador vetorial so com biblioteca "
              "padrao (`python3 aurion.py pdf --saida "
              "<arquivo.pdf>`). Subconjunto SVG declarado; "
              "elemento fora dele e recusado nomeado, nunca "
              "descartado em silencio.", "",
              f"Indice R50: {idx['total_folhas']} folhas, "
              "todas anteprojeto; executivo bloqueado sem "
              "assinatura do RT + ART/RRT em cada folha. "
              "Assinatura digital e conferencia impressa "
              "seguem ausencia declarada.", "",
              "| Folha | Disciplina | Pagina | Pendencia RT "
              "| SHA-256 |", "|---|---|---|---|---|"]
    for folha in idx["folhas"]:
        linhas.append(f"| {folha['folha']} | "
                      f"{folha['disciplina']} | "
                      f"{folha['pagina_pdf']} | "
                      f"{folha['pendencia_rt']} | "
                      f"{folha['sha256'][:16]}… |")
    linhas += ["", "Normas/fontes citadas: "
               + "; ".join(mem["normas_citadas"]) + ".", "",
               "Ausencias declaradas (campo do dono/RT/"
               "terceiro):"]
    linhas += [f"- {a}" for a in mem["ausencias_declaradas"]]
    linhas += ["", "Veredito: " + mem["veredito"] + ".", "",
               "Selo: " + SELO + ".", ""]
    return "\n".join(linhas)


def gerar(modelo=None, destino=None):
    modelo = modelo or pp.modelo_caso_pacote_pdf()
    destino = Path(destino or Path(__file__).parent)
    (destino / "pranchas").mkdir(exist_ok=True)
    novas = pranchas_rodada50(modelo)
    arquivos = []
    for nome, svg in novas.items():
        (destino / "pranchas" / nome).write_text(
            svg, encoding="utf-8")
        arquivos.append(f"pranchas/{nome}")
    conteudos = dict(novas)
    for _codigo, _disc, arquivo, _pend in pp.FOLHAS_R50:
        caminho = destino / "pranchas" / arquivo
        if arquivo not in conteudos and caminho.exists():
            conteudos[arquivo] = caminho.read_text(
                encoding="utf-8")
    pdf, manifesto = pp.gerar_pdf(pp._svgs_do_indice(destino))
    (destino / "pacote-pranchas.pdf").write_bytes(pdf)
    (destino / "manifesto-pdf.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=1),
        encoding="utf-8")
    (destino / "indice-pacote-pdf.csv").write_text(
        indice_csv(modelo, conteudos), encoding="utf-8")
    (destino / "memoria-pacote-pdf.md").write_text(
        memoria_markdown(modelo, conteudos, manifesto),
        encoding="utf-8")
    (destino / "memoria-pacote-pdf.json").write_text(
        json.dumps({"pacote_pdf": pp.memoria(modelo, destino),
                    "indice_r50": pp.indice_r50(modelo,
                                                conteudos),
                    "manifesto_pdf": manifesto},
                   ensure_ascii=False, indent=1),
        encoding="utf-8")
    arquivos += ["pacote-pranchas.pdf", "manifesto-pdf.json",
                 "indice-pacote-pdf.csv",
                 "memoria-pacote-pdf.md",
                 "memoria-pacote-pdf.json"]
    return {"arquivos": arquivos, "pdf": manifesto,
            "selo": SELO}


if __name__ == "__main__":
    print(gerar())
