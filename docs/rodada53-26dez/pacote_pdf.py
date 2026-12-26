#!/usr/bin/env python3
"""Pacote PDF das pranchas (rodada 50), sobre o mesmo federado
um GUID das rodadas 20-49 (lote-base Lavras 10x20).

Fatia da fila declarada na R49 (onboarding / PDF das pranchas):
conversor SVG->PDF vetorial so com biblioteca padrao, gerando
um unico PDF A3 paisagem com capa/indice + as 37 folhas do
indice R50 (35 da R49 + PDF-01/PDF-02), cada folha na escala
declarada 1:20, carimbo e selo anteprojeto vindos do proprio
SVG, assinatura RT/ART-RRT vazia. Subconjunto SVG suportado e
declarado (rect, line, circle, polyline, path M/L/H/V/Z, text,
g com heranca, classes do <style>); elemento fora do
subconjunto e achado nomeado e recusado, nunca descartado em
silencio. Fonte Helvetica/Courier padrao do PDF (sem embutir);
largura de texto para ancoragem e aproximada e declarada.
PDF nao e executivo: veredito e assinatura sao do RT.
"""
from __future__ import annotations

import hashlib
import re
import xml.etree.ElementTree as ET
from pathlib import Path

from comum import SELO, guid
import entrega as en

AUS = en.AUS
BASE = Path(__file__).resolve().parent
VERSAO = "0.50.0-anteprojeto"
TRI_LEVE, TRI_RENDER = en.TRI_LEVE, en.TRI_RENDER
ABAS_R50 = en.ABAS_R49 + [("pacote-pdf", "Pacote PDF")]
GRUPOS_R50 = [
    (g, r, (m + ["pacote-pdf"]) if g == "projeto" else list(m))
    for g, r, m in en.GRUPOS_R49]
FOLHAS_R50 = en.FOLHAS_R49 + [
    ("PDF-01", "Pacote PDF",
     "PDF-01-pacote-pranchas.svg",
     "assinatura RT/ART-RRT em cada folha do PDF"),
    ("PDF-02", "Pacote PDF",
     "PDF-02-indice-conferencia.svg",
     "conferencia impressa pelo RT e ART/RRT"),
]
# A3 paisagem: 420x297 mm; viewBox das pranchas em mm
LARG_MM, ALT_MM = 420.0, 297.0
PT_POR_MM = 72.0 / 25.4
SUPORTADOS = {"svg", "style", "rect", "line", "circle",
              "polyline", "path", "text", "g"}
NORMAS = [
    "ISO 32000 (PDF): citado por nome e assunto; conformidade "
    "nao certificada pelo software, gerador proprio stdlib",
    "ABNT NBR 6492 (representacao de projetos) e folha A3: "
    "citadas por numero/assunto, tabela nao copiada",
    "buildingSMART IFC4: mesmo GUID do arquivo aberto nas "
    "folhas; certificado false, terceiro ausencia declarada",
]
AUSENCIAS = [
    "assinatura digital do PDF e do instalador (dono; PDF sai "
    "sem assinatura, selo RT vazio em cada folha)",
    "conferencia do PDF impresso em A3 pelo RT (escala "
    "declarada 1:20; impressao fora de 100% invalida a cota)",
    "licenca do produto e canal de cobranca (dono, R49)",
    "21 campos do RT declarados (0/21) e abertura do IFC em "
    "terceiro (R49, ausencia declarada)",
    "check do PR, merge e cliente real (dono/cliente)",
    "assinatura do RT e ART/RRT em cada folha (sem isso o "
    "pacote segue anteprojeto, nao executivo)",
]


def modelo_caso_pacote_pdf():
    """Federado da rodada 49 intacto + instancia pacote-pdf."""
    m = en.modelo_caso_entrega()
    inst = {"nome": "pacote-pdf-pranchas",
            "tipo": "pacote-pdf-pranchas",
            "guid": guid("pacote-pdf-pranchas"),
            "hospedeiro_guid": guid("entrega-comercial"),
            "triangulos_modelo_leve": TRI_LEVE,
            "triangulos_render": TRI_RENDER, "selo": SELO}
    m.instancias[inst["guid"]] = inst
    return m


# --- conversor SVG (subconjunto declarado) -> conteudo PDF ---

def _cor(valor):
    if not valor or valor == "none":
        return None
    v = valor.strip().lower()
    if v == "#fff":
        v = "#ffffff"
    if re.fullmatch(r"#[0-9a-f]{6}", v):
        return tuple(int(v[i:i + 2], 16) / 255
                     for i in (1, 3, 5))
    raise ValueError(f"cor fora do subconjunto: {valor!r}")


def _classes(raiz):
    estilos = {}
    for el in raiz.iter():
        if el.tag.endswith("style") and el.text:
            for nome, corpo in re.findall(
                    r"\.([\w-]+)\{([^}]*)\}", el.text):
                d = {}
                for parte in corpo.split(";"):
                    if ":" in parte:
                        k, v = parte.split(":", 1)
                        d[k.strip()] = v.strip()
                estilos[nome] = d
    return estilos


def _fonte(estilo):
    bruto = estilo.get("font", "")
    m = re.search(r"([\d.]+)px", bruto)
    tamanho = float(m.group(1)) if m else 4.0
    if "monospace" in bruto:
        familia = "F3"
    elif "600" in bruto or "bold" in bruto:
        familia = "F2"
    else:
        familia = "F1"
    return familia, tamanho


def _esc(texto):
    bruto = texto.encode("cp1252", "replace")
    return (bruto.replace(b"\\", b"\\\\")
            .replace(b"(", b"\\(").replace(b")", b"\\)"))


class _Pagina:
    """Operadores PDF de uma folha A3 (origem inferior)."""

    def __init__(self):
        self.ops = []

    def _x(self, v):
        return float(v) * PT_POR_MM

    def _y(self, v):
        return (ALT_MM - float(v)) * PT_POR_MM

    def _pinta(self, fill, stroke, largura, dash):
        partes = []
        if dash:
            nums = " ".join(
                f"{float(n) * PT_POR_MM:.2f}"
                for n in dash.replace(",", " ").split())
            partes.append(f"[{nums}] 0 d")
        else:
            partes.append("[] 0 d")
        if stroke is not None:
            partes.append(
                f"{stroke[0]:.3f} {stroke[1]:.3f} "
                f"{stroke[2]:.3f} RG")
            partes.append(
                f"{float(largura or 0.4) * PT_POR_MM:.2f} w")
        if fill is not None:
            partes.append(
                f"{fill[0]:.3f} {fill[1]:.3f} {fill[2]:.3f} rg")
        if fill is not None and stroke is not None:
            partes.append("B")
        elif fill is not None:
            partes.append("f")
        elif stroke is not None:
            partes.append("S")
        else:
            partes.append("n")
        self.ops.append(" ".join(partes))

    def forma(self, caminho, fill, stroke, largura, dash):
        self.ops.append(caminho)
        self._pinta(fill, stroke, largura, dash)

    def texto(self, x, y, conteudo, familia, tamanho, cor,
              ancora):
        larg = (0.60 if familia == "F3" else 0.52) \
            * tamanho * len(conteudo)
        if ancora == "middle":
            x -= larg / 2
        elif ancora == "end":
            x -= larg
        c = cor or (0.14, 0.16, 0.18)
        cab = (f"BT /{familia} {tamanho * PT_POR_MM:.2f} Tf "
               f"{c[0]:.3f} {c[1]:.3f} {c[2]:.3f} rg "
               f"{self._x(x):.2f} {self._y(y):.2f} Td (")
        self.ops.append(
            cab.encode("ascii") + _esc(conteudo)
            + b") Tj ET")

    def bytes(self):
        partes = [o if isinstance(o, bytes)
                  else o.encode("ascii") for o in self.ops]
        return b"\n".join(partes)


def _caminho_path(d, pag):
    tokens = re.findall(
        r"[A-Za-z]|[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", d)
    ops, i, cmd, atual = [], 0, None, (0.0, 0.0)
    while i < len(tokens):
        if re.fullmatch(r"[A-Za-z]", tokens[i]):
            if tokens[i] not in "MLHVZmlhvz":
                raise ValueError(
                    f"path fora do subconjunto: {tokens[i]}")
            cmd = tokens[i]
            i += 1
            if cmd in "Zz":
                ops.append("h")
                continue
        if cmd is None:
            raise ValueError("path sem comando")
        if cmd in "MmLl":
            x, y = float(tokens[i]), float(tokens[i + 1])
            i += 2
            if cmd.islower():
                x += atual[0]
                y += atual[1]
            verbo = "m" if cmd in "Mm" else "l"
            ops.append(f"{pag._x(x):.2f} {pag._y(y):.2f} {verbo}")
            atual = (x, y)
            if cmd in "Mm":
                cmd = "l" if cmd == "M" else "l"
        elif cmd in "Hh":
            x = float(tokens[i])
            i += 1
            if cmd == "h":
                x += atual[0]
            ops.append(
                f"{pag._x(x):.2f} {pag._y(atual[1]):.2f} l")
            atual = (x, atual[1])
        elif cmd in "Vv":
            y = float(tokens[i])
            i += 1
            if cmd == "v":
                y += atual[1]
            ops.append(
                f"{pag._x(atual[0]):.2f} {pag._y(y):.2f} l")
            atual = (atual[0], y)
        else:
            raise ValueError(f"path fora do subconjunto: {cmd}")
    return " ".join(ops)


def _desenha(el, pag, estilos, herdado):
    tag = el.tag.split("}")[-1]
    if tag not in SUPORTADOS:
        raise ValueError(
            f"elemento fora do subconjunto declarado: {tag}")
    if tag in ("svg", "style"):
        for filho in el:
            _desenha(filho, pag, estilos, herdado)
        return
    estilo = dict(herdado)
    for classe in (el.get("class") or "").split():
        estilo.update(estilos.get(classe, {}))
    for chave in ("fill", "stroke", "stroke-width",
                  "stroke-dasharray", "text-anchor"):
        if el.get(chave) is not None:
            estilo[chave] = el.get(chave)
    if tag == "g":
        for filho in el:
            _desenha(filho, pag, estilos, estilo)
        return
    fill = _cor(estilo.get("fill", "#000000")
                if tag != "text" else None)
    stroke = _cor(estilo.get("stroke"))
    larg = estilo.get("stroke-width")
    dash = estilo.get("stroke-dasharray")
    if tag == "rect":
        x, y = float(el.get("x", 0)), float(el.get("y", 0))
        w, h = float(el.get("width")), float(el.get("height"))
        pag.forma(
            f"{pag._x(x):.2f} {pag._y(y + h):.2f} "
            f"{w * PT_POR_MM:.2f} {h * PT_POR_MM:.2f} re",
            fill, stroke, larg, dash)
    elif tag == "line":
        pag.forma(
            f"{pag._x(el.get('x1')):.2f} {pag._y(el.get('y1')):.2f} m "
            f"{pag._x(el.get('x2')):.2f} {pag._y(el.get('y2')):.2f} l",
            None, stroke or (0, 0, 0), larg, dash)
    elif tag == "circle":
        cx, cy, r = (float(el.get("cx")), float(el.get("cy")),
                     float(el.get("r")))
        k = 0.5523 * r
        pts = [(cx + r, cy), (cx + r, cy + k), (cx + k, cy + r),
               (cx, cy + r), (cx - k, cy + r), (cx - r, cy + k),
               (cx - r, cy), (cx - r, cy - k), (cx - k, cy - r),
               (cx, cy - r), (cx + k, cy - r), (cx + r, cy - k),
               (cx + r, cy)]
        caminho = (f"{pag._x(pts[0][0]):.2f} "
                   f"{pag._y(pts[0][1]):.2f} m")
        for j in (1, 4, 7, 10):
            caminho += " " + " ".join(
                f"{pag._x(px):.2f} {pag._y(py):.2f}"
                for px, py in pts[j:j + 3]) + " c"
        pag.forma(caminho + " h", fill, stroke, larg, dash)
    elif tag == "polyline":
        pares = [p.split(",") for p in
                 el.get("points").strip().split()]
        caminho = " ".join(
            f"{pag._x(x):.2f} {pag._y(y):.2f} "
            f"{'m' if i == 0 else 'l'}"
            for i, (x, y) in enumerate(pares))
        pag.forma(caminho, None, stroke or (0, 0, 0),
                  larg, dash)
    elif tag == "path":
        pag.forma(_caminho_path(el.get("d"), pag), fill, stroke,
                  larg, dash)
    elif tag == "text":
        conteudo = "".join(el.itertext())
        conteudo = re.sub(r"\s+", " ", conteudo).strip()
        if conteudo:
            familia, tamanho = _fonte(estilo)
            pag.texto(float(el.get("x", 0)),
                      float(el.get("y", 0)), conteudo, familia,
                      tamanho, _cor(estilo.get("fill")),
                      estilo.get("text-anchor", "start"))


def svg_para_pagina(svg_texto):
    """Uma prancha SVG A3 -> bytes de conteudo PDF da pagina."""
    raiz = ET.fromstring(svg_texto)
    pag = _Pagina()
    _desenha(raiz, pag, _classes(raiz), {})
    return pag.bytes()


def _pagina_capa(folhas):
    pag = _Pagina()
    pag.forma(f"{pag._x(10):.2f} {pag._y(287):.2f} "
              f"{400 * PT_POR_MM:.2f} {277 * PT_POR_MM:.2f} re",
              None, (0.14, 0.16, 0.18), 0.7, None)
    pag.texto(18, 30, "Aurion BIM — pacote de pranchas (PDF)",
              "F2", 9.0, (0.14, 0.16, 0.18), "start")
    pag.texto(18, 40, "Casa unifamiliar ficticia, lote-base "
              "10x20 m, Lavras · mesmo modelo federado, um GUID",
              "F1", 4.6, (0.20, 0.23, 0.27), "start")
    pag.texto(18, 47, f"{len(folhas)} folhas A3 paisagem, "
              "escala declarada 1:20, revisao R50",
              "F1", 4.6, (0.20, 0.23, 0.27), "start")
    pag.texto(18, 54, "ANTEPROJETO — executivo so com RT "
              "habilitado + ART/RRT assinando cada folha; "
              "selo RT vazio",
              "F2", 4.6, (0.71, 0.33, 0.04), "start")
    y = 66.0
    for i, (codigo, disciplina, arquivo, _p) in enumerate(folhas):
        coluna, linha = divmod(i, 19)
        pag.texto(18 + coluna * 130, y + linha * 8,
                  f"{i + 2:02d}  {codigo}  {disciplina}",
                  "F3", 4.2, (0.27, 0.32, 0.37), "start")
    pag.texto(18, 232, "Imprimir em 100% (A3) para a escala "
              "declarada valer; conferencia do RT pendente.",
              "F1", 4.2, (0.27, 0.32, 0.37), "start")
    pag.texto(18, 240, SELO, "F1", 4.2,
              (0.27, 0.32, 0.37), "start")
    return pag.bytes()


def gerar_pdf(svgs):
    """svgs: lista (codigo, disciplina, arquivo, pendencia,
    texto_svg). Devolve (bytes_pdf, manifesto)."""
    folhas = [(c, d, a, p) for c, d, a, p, _t in svgs]
    paginas = [_pagina_capa(folhas)]
    for _c, _d, _a, _p, texto in svgs:
        paginas.append(svg_para_pagina(texto))
    objetos = []

    def obj(corpo):
        objetos.append(corpo if isinstance(corpo, bytes)
                       else corpo.encode("ascii"))
        return len(objetos)

    # reserva: 1 catalogo, 2 paginas, 3-5 fontes
    objetos = [b"", b"", b"", b"", b""]
    ids_pagina = []
    for conteudo in paginas:
        id_conteudo = obj(
            b"<< /Length " + str(len(conteudo)).encode()
            + b" >>\nstream\n" + conteudo + b"\nendstream")
        id_pagina = obj(
            f"<< /Type /Page /Parent 2 0 R /MediaBox "
            f"[0 0 {LARG_MM * PT_POR_MM:.2f} "
            f"{ALT_MM * PT_POR_MM:.2f}] /Resources << /Font "
            f"<< /F1 3 0 R /F2 4 0 R /F3 5 0 R >> >> "
            f"/Contents {id_conteudo} 0 R >>")
        ids_pagina.append(id_pagina)
    objetos[0] = b"<< /Type /Catalog /Pages 2 0 R >>"
    filhos = " ".join(f"{i} 0 R" for i in ids_pagina)
    objetos[1] = (f"<< /Type /Pages /Kids [{filhos}] "
                  f"/Count {len(ids_pagina)} >>").encode()
    objetos[2] = (b"<< /Type /Font /Subtype /Type1 "
                  b"/BaseFont /Helvetica /Encoding "
                  b"/WinAnsiEncoding >>")
    objetos[3] = (b"<< /Type /Font /Subtype /Type1 "
                  b"/BaseFont /Helvetica-Bold /Encoding "
                  b"/WinAnsiEncoding >>")
    objetos[4] = (b"<< /Type /Font /Subtype /Type1 "
                  b"/BaseFont /Courier /Encoding "
                  b"/WinAnsiEncoding >>")
    saida = bytearray(b"%PDF-1.4\n")
    posicoes = []
    for i, corpo in enumerate(objetos, 1):
        posicoes.append(len(saida))
        saida += f"{i} 0 obj\n".encode() + corpo + b"\nendobj\n"
    xref = len(saida)
    saida += f"xref\n0 {len(objetos) + 1}\n".encode()
    saida += b"0000000000 65535 f \n"
    for pos in posicoes:
        saida += f"{pos:010d} 00000 n \n".encode()
    saida += (f"trailer\n<< /Size {len(objetos) + 1} "
              f"/Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n"
              ).encode()
    manifesto = {
        "paginas": len(paginas),
        "folhas": len(svgs),
        "formato": "A3 paisagem 420x297 mm",
        "escala_declarada": "1:20",
        "revisao": "R50",
        "bytes": len(saida),
        "sha256": hashlib.sha256(bytes(saida)).hexdigest(),
        "estado": "anteprojeto",
        "executivo": "bloqueado_sem_assinatura_rt_art_rrt",
        "assinatura_digital": AUS,
        "selo": SELO}
    return bytes(saida), manifesto


def _svgs_do_indice(base=BASE):
    svgs = []
    for codigo, disciplina, arquivo, pendencia in FOLHAS_R50:
        texto = (Path(base) / "pranchas" / arquivo).read_text(
            encoding="utf-8")
        svgs.append((codigo, disciplina, arquivo, pendencia,
                     texto))
    return svgs


def indice_r50(modelo, conteudos=None):
    conteudos = conteudos or {}
    folhas = []
    for codigo, disciplina, arquivo, pendencia in FOLHAS_R50:
        svg = conteudos.get(arquivo)
        folhas.append({
            "folha": codigo, "disciplina": disciplina,
            "arquivo": f"pranchas/{arquivo}",
            "pagina_pdf": len(folhas) + 2,
            "escala_declarada": "1:20",
            "revisao_pacote": "R50",
            "estado": "anteprojeto",
            "executivo": "bloqueado_sem_assinatura_rt_art_rrt",
            "pendencia_rt": pendencia,
            "sha256": (hashlib.sha256(
                svg.encode("utf-8")).hexdigest()
                if svg is not None else AUS)})
    return {"total_folhas": len(folhas), "folhas": folhas,
            "manifesto_modelo": modelo.manifesto(),
            "selo": SELO}


def resumo(modelo, base=BASE):
    _pdf, manifesto = gerar_pdf(_svgs_do_indice(base))
    return {
        "versao": VERSAO,
        "abas": len(ABAS_R50),
        "grupos": [{"id": g, "rotulo": r, "total": len(m)}
                   for g, r, m in GRUPOS_R50],
        "folhas": len(FOLHAS_R50),
        "pdf": manifesto,
        "subconjunto_svg": sorted(SUPORTADOS),
        "normas_citadas": NORMAS,
        "ausencias_declaradas": AUSENCIAS, "selo": SELO}


def matriz_par_a_par(modelo):
    nomes = {i["nome"]: i["guid"]
             for i in modelo.instancias.values()}
    pares = [
        ("pdf-ent", nomes["pacote-pdf-pranchas"],
         nomes["entrega-comercial"]),
        ("pdf-nav", nomes["pacote-pdf-pranchas"],
         nomes["navegacao-disciplinas"]),
        ("pdf-ifc", nomes["pacote-pdf-pranchas"],
         nomes["ifc-exportacao-viewer"]),
    ]
    parede = next(iter(modelo.paredes.values()))
    pares.append(("pdf-parede", nomes["pacote-pdf-pranchas"],
                  parede["guid"]))
    guids_modelo = set(nomes.values()) | set(modelo.paredes)
    return [{"par": nome, "guid_a": a, "guid_b": b,
             "no_modelo": a in guids_modelo and b in guids_modelo}
            for nome, a, b in pares]


def memoria(modelo, base=BASE):
    nomes = {i["nome"]: i["guid"]
             for i in modelo.instancias.values()}
    return {
        "projeto_tipo": "casa unifamiliar ficticia, lote-base "
                        "10x20 m em Lavras, mesmo federado um GUID",
        "lavras": "frente de 10 m, lote-base 10x20; "
                  "multifamiliar/misto/economico local "
                  "300 m2/12 m (kitnet/loja so 12x25 ou dois "
                  "lotes); certidao e campo do RT",
        "guids": {
            "entrega-comercial": nomes["entrega-comercial"],
            "pacote-pdf-pranchas":
                nomes["pacote-pdf-pranchas"]},
        "pacote_pdf": resumo(modelo, base),
        "entrega_r49": en.resumo(modelo),
        "consolidado_r45": en.cx.consolidado_disciplinas(modelo),
        "orcamento_r46": en.sm.orcamento(modelo),
        "indice_r50": indice_r50(modelo),
        "normas_citadas": NORMAS,
        "triangulos_modelo_leve": TRI_LEVE,
        "triangulos_render": TRI_RENDER,
        "ausencias_declaradas": AUSENCIAS,
        "veredito": AUS + ": executivo so com RT habilitado + "
                    "ART/RRT assinando cada folha",
        "selo": SELO}
