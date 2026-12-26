#!/usr/bin/env python3
"""Pranchas ENS-01 e ENS-02 (ensaio IFC) da rodada 52 +
indice R52 das 41 folhas (CSV/JSON/MD), PDF A3 regenerado
(capa + 41) e registro de abertura externa em campo vazio.
Mesmo federado um GUID, A3 paisagem, 1:20 declarada, carimbo
Rev. R52, selo anteprojeto, assinatura RT/ART-RRT vazia.
Abertura em visualizador de terceiro e ausencia declarada
nomeada, nao afirmacao; falha geometrica sai com numero."""
from __future__ import annotations

import csv
import io
import json
from pathlib import Path

from comum import SELO
import ensaio_ifc as ei
import pacote_pdf as pp
import pranchas

AUS = ei.AUS


def _base52(*args):
    return pranchas._base(*args).replace("Rev. R33", "Rev. R52")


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
    return _base52(titulo, codigo, disciplina, normas, notas,
                   guids).replace("{corpo}", corpo)


def _guids(modelo):
    nomes = {i["nome"]: i["guid"]
             for i in modelo.instancias.values()}
    return {"primeiro-projeto": nomes["primeiro-projeto"],
            "ensaio-ifc-viewer": nomes["ensaio-ifc-viewer"]}


def _ens01(modelo):
    e = ei.ensaiar_modelo(modelo)
    linhas = [
        "ensaio repetivel sem usar o exportador (parser R47)",
        f"criterios que passam: {e['criterios_passam']} "
        "(contagem, nao certificado)",
        "passa: moldura, referencias, GlobalId, arvore,",
        "contencao, unidades SI e propriedades",
        f"falha nomeada: {e['representacoes_geometricas']} "
        "solidos para",
        f"{e['elementos']} elementos ({e['proxies']} proxy "
        "generico)",
        "visualizador externo abriria arvore sem forma",
        "assinatura RT/ART-RRT: ____ em cada folha",
    ]
    return _folha(
        "Prontidao para visualizador", "ENS-01", "Ensaio IFC",
        "buildingSMART IFC4, ABNT NBR 6492", linhas,
        ["indice R52: 41 folhas · ENS-02 registro de abertura",
         "anteprojeto: executivo so com RT + ART/RRT"],
        ["Ensaio local nao e abertura em terceiro nem",
         "certificacao; falha sai com numero, sem mascara.",
         "Mesmo GUID do modelo ao arquivo aberto.",
         "Software e ferramenta; quem assina e o RT."],
        _guids(modelo))


def _ens02(modelo):
    linhas = [
        "registro de abertura externa em campo vazio:",
        "visualizador: ____  versao: ____  data: ____",
        "abriu sem erro: ____  arvore visivel: ____",
        "elementos visiveis: ____  observacoes: ____",
        "check do PR: 0 apos push (Actions desligado)",
        "workflow pelo conector: 403 (permissao do app)",
        "merge: ____ so com check verde e hf_deploy revisado",
        "licenca/cobranca/cliente: ____ (ausencia)",
    ]
    return _folha(
        "Registro de abertura e merge", "ENS-02", "Ensaio IFC",
        "buildingSMART IFC4, ABNT NBR 6492", linhas,
        ["indice R52: 41 folhas · registro vazio ate abrir",
         "merge sem check verde nao acontece nesta folha"],
        ["Campo vazio e ausencia declarada, nao promessa;",
         "hf_deploy na main publica demo se secrets",
         "existirem: revisar antes de qualquer merge.",
         "Veredito e do RT; software e ferramenta."],
        _guids(modelo))


def pranchas_rodada52(modelo):
    return {"ENS-01-prontidao-viewer.svg": _ens01(modelo),
            "ENS-02-registro-abertura.svg": _ens02(modelo)}


def indice_csv(modelo, conteudos):
    idx = ei.indice_r52(modelo, conteudos)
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
    r = ei.resumo(modelo)
    e = ei.ensaiar_modelo(modelo)
    linhas = ["# Ensaio IFC — rodada 52", "",
              f"Versao {r['versao']} · {r['abas']} abas · "
              f"{r['folhas']} folhas · PDF "
              f"{manifesto['paginas']} paginas A3.", "",
              "Anteprojeto; selo RT vazio. Ensaio local de "
              "prontidao, nao abertura em terceiro nem "
              "certificacao.", "", "## Criterios"]
    linhas += [f"- {c['criterio']}: {c['estado']} — "
               f"{c['evidencia']}" for c in e["criterios"]]
    linhas += ["", "## Ausencias declaradas"]
    linhas += [f"- {a}" for a in ei.AUSENCIAS]
    return "\n".join(linhas) + "\n"


def gerar(destino=None):
    destino = Path(destino or Path(__file__).resolve().parent)
    modelo = ei.modelo_caso_ensaio()
    (destino / "pranchas").mkdir(exist_ok=True)
    novas = pranchas_rodada52(modelo)
    for nome, svg in novas.items():
        (destino / "pranchas" / nome).write_text(
            svg, encoding="utf-8")
    conteudos = dict(novas)
    svgs = []
    for codigo, disc, arquivo, pend in ei.FOLHAS_R52:
        caminho = destino / "pranchas" / arquivo
        texto = caminho.read_text(encoding="utf-8")
        conteudos[arquivo] = texto
        svgs.append((codigo, disc, arquivo, pend, texto))
    pdf, manifesto = pp.gerar_pdf(svgs)
    manifesto = {**manifesto, "revisao": "R52"}
    (destino / "pacote-pranchas.pdf").write_bytes(pdf)
    (destino / "manifesto-pdf.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=1),
        encoding="utf-8")
    (destino / "indice-ensaio-ifc.csv").write_text(
        indice_csv(modelo, conteudos), encoding="utf-8")
    (destino / "memoria-ensaio-ifc.md").write_text(
        memoria_markdown(modelo, manifesto), encoding="utf-8")
    (destino / "memoria-ensaio-ifc.json").write_text(
        json.dumps(ei.memoria(modelo, conteudos),
                   ensure_ascii=False, indent=1),
        encoding="utf-8")
    (destino / "registro-abertura-ifc.json").write_text(
        json.dumps(ei.REGISTRO_ABERTURA, ensure_ascii=False,
                   indent=1), encoding="utf-8")
    return {"folhas": len(ei.FOLHAS_R52), "pdf": manifesto,
            "selo": SELO}


if __name__ == "__main__":
    print(gerar())
