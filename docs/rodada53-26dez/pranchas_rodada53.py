#!/usr/bin/env python3
"""Pranchas GEO-01 e GEO-02 (geometria solida IFC) da rodada 53
+ indice R53 das 43 folhas (CSV/JSON/MD), PDF A3 regenerado
(capa + 43), modelo-solidos.ifc tipado e registro de abertura
em biblioteca de terceiro (IfcOpenShell). Mesmo federado um
GUID, A3 paisagem, 1:20 declarada, carimbo Rev. R53, selo
anteprojeto, assinatura RT/ART-RRT vazia. Visualizador grafico
de terceiro segue ausencia declarada; biblioteca nao e GUI."""
from __future__ import annotations

import csv
import hashlib
import io
import json
from pathlib import Path

from comum import SELO
import ifc_solidos as gs
import pacote_pdf as pp
import pranchas


def _base53(*args):
    return pranchas._base(*args).replace("Rev. R33", "Rev. R53")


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
    return _base53(titulo, codigo, disciplina, normas, notas,
                   guids).replace("{corpo}", corpo)


def _guids(modelo):
    nomes = {i["nome"]: i["guid"]
             for i in modelo.instancias.values()}
    return {"ensaio-ifc-viewer": nomes["ensaio-ifc-viewer"],
            "ifc-solidos-tipados": nomes["ifc-solidos-tipados"]}


def _geo01(modelo):
    e = gs.ensaiar_solidos(modelo)
    linhas = [
        "solido so onde a dimensao ja existe no modelo",
        f"{e['solidos_extrudados']} solidos extrudados em "
        f"{e['elementos_com_solido']} elementos",
        f"{e['elementos_tipados']} tipados de "
        f"{e['elementos']} (proxy {e['proxies']}: registro)",
        f"volume {e['volume_solidos_m3']} m3 recalculado "
        "do STEP",
        "laje/pilar/viga/baldrame/sapata conferem o bruto",
        "escada degrau a degrau; rampa lances+patamar",
        f"criterios {e['criterios_passam']}: falta abertura "
        "grafica",
        "assinatura RT/ART-RRT: ____ em cada folha",
    ]
    return _folha(
        "Solidos e tipos IFC4", "GEO-01", "Geometria IFC",
        "ISO 16739-1 IFC4, ABNT NBR 6492", linhas,
        ["indice R53: 43 folhas · GEO-02 ausencias",
         "anteprojeto: executivo so com RT + ART/RRT"],
        ["Dimensao que falta nao e presumida; solido e",
         "envelope do anteprojeto, material e do RT.",
         "Mesmo GUID do modelo ao arquivo aberto.",
         "Software e ferramenta; quem assina e o RT."],
        _guids(modelo))


def _geo02(modelo):
    linhas = [
        "ausencias nomeadas, sem mascara:",
        "parede sem espessura do RT: tipada, sem solido",
        "vigota/corrimao/calha/piso/forro sem secao:",
        "tipados sem solido ate declarar a dimensao",
        "escada/rampa/piscina sem posicao em planta:",
        "origem do pavimento, nao posicao de obra",
        "IfcOpenShell abriu e tessellou (biblioteca);",
        "visualizador grafico: ____ campo vazio",
    ]
    return _folha(
        "Ausencias de geometria", "GEO-02", "Geometria IFC",
        "ISO 16739-1 IFC4, ABNT NBR 6492", linhas,
        ["indice R53: 43 folhas · registro grafico vazio",
         "licenca/cobranca/SINAPI/cliente: ausencia"],
        ["Campo vazio e ausencia declarada, nao promessa;",
         "biblioteca de terceiro nao e visualizador.",
         "RT declara espessura/secao/posicao com fonte.",
         "Veredito e do RT; software e ferramenta."],
        _guids(modelo))


def pranchas_rodada53(modelo):
    return {"GEO-01-solidos-tipados.svg": _geo01(modelo),
            "GEO-02-ausencias-geometria.svg": _geo02(modelo)}


def indice_csv(modelo, conteudos):
    idx = gs.indice_r53(modelo, conteudos)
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
    r = gs.resumo(modelo)
    e = gs.ensaiar_solidos(modelo)
    linhas = ["# Geometria solida IFC — rodada 53", "",
              f"Versao {r['versao']} · {r['abas']} abas · "
              f"{r['folhas']} folhas · PDF "
              f"{manifesto['paginas']} paginas A3.", "",
              "Anteprojeto; selo RT vazio. Solido so de "
              "dimensao declarada; abertura grafica em "
              "terceiro segue ausencia.", "", "## Criterios"]
    linhas += [f"- {c['criterio']}: {c['estado']} — "
               f"{c['evidencia']}" for c in e["criterios"]]
    linhas += ["", "## Ausencias declaradas"]
    linhas += [f"- {a}" for a in gs.AUSENCIAS]
    return "\n".join(linhas) + "\n"


# Evidencia real de 26/12/2026: IfcOpenShell 0.9.0.post1
# (biblioteca gratuita de terceiro) abriu o arquivo gerado,
# validate com 0 ocorrencias e tessellou 12/12 geometrias.
REGISTRO_IFCOPENSHELL = {
    "ferramenta": "IfcOpenShell (biblioteca, nao visualizador "
                  "grafico)",
    "versao": "0.9.0.post1",
    "data": "2026-12-26",
    "schema": "IFC4",
    "elementos_ifcelement": 72,
    "proxy": 30,
    "validate_ocorrencias": 0,
    "geometrias_tesselladas": "12/12",
    "volume_tessellado_m3": 26.5448,
    "visualizador_grafico": "",
    "estado": "abertura em biblioteca registrada; "
              "visualizador grafico ausencia declarada",
}


def gerar(destino=None):
    destino = Path(destino or Path(__file__).resolve().parent)
    modelo = gs.modelo_caso_solidos()
    (destino / "pranchas").mkdir(exist_ok=True)
    novas = pranchas_rodada53(modelo)
    for nome, svg in novas.items():
        (destino / "pranchas" / nome).write_text(
            svg, encoding="utf-8")
    conteudos = dict(novas)
    svgs = []
    for codigo, disc, arquivo, pend in gs.FOLHAS_R53:
        texto = (destino / "pranchas" / arquivo).read_text(
            encoding="utf-8")
        conteudos[arquivo] = texto
        svgs.append((codigo, disc, arquivo, pend, texto))
    pdf, manifesto = pp.gerar_pdf(svgs)
    manifesto = {**manifesto, "revisao": "R53"}
    (destino / "pacote-pranchas.pdf").write_bytes(pdf)
    (destino / "manifesto-pdf.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=1),
        encoding="utf-8")
    (destino / "indice-ifc-solidos.csv").write_text(
        indice_csv(modelo, conteudos), encoding="utf-8")
    (destino / "memoria-ifc-solidos.md").write_text(
        memoria_markdown(modelo, manifesto), encoding="utf-8")
    (destino / "memoria-ifc-solidos.json").write_text(
        json.dumps(gs.memoria(modelo, conteudos),
                   ensure_ascii=False, indent=1),
        encoding="utf-8")
    ifc = gs.exportar_ifc_solidos(modelo)
    (destino / "modelo-solidos.ifc").write_text(
        ifc, encoding="utf-8")
    registro = {**REGISTRO_IFCOPENSHELL,
                "arquivo_sha256": hashlib.sha256(
                    ifc.encode()).hexdigest()}
    (destino / "registro-abertura-ifcopenshell.json"
     ).write_text(json.dumps(registro, ensure_ascii=False,
                             indent=1), encoding="utf-8")
    return {"folhas": len(gs.FOLHAS_R53), "pdf": manifesto,
            "selo": SELO}


if __name__ == "__main__":
    print(gerar())
