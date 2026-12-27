"""Aurion E9 — documentação terreno/pranchas (fila Edificius, 27/12/2026).

Inspiração de fluxo Edificius/ACCA em engenharia reversa limpa: nada
copiado de tela/texto/dataset/biblioteca. Pranchas terreno/paisagismo/
vias/lago do mesmo modelo federado (mesmo GUID entre pranchas), vista
geométrica ensaio declarada (polilinhas), selo Lavras genérico declarado
(modelo oficial não localizado), caixa prefeitura vazia NÃO APROVADO,
RT vazio, norte com referência declarada (verdadeiro|magnético|projeto,
nunca mistura silenciosa), lista de pranchas + manifesto SHA-256,
export SVG por prancha + PDF conjunto + DXF ASCII R12 (DWG não gerado).
Interface congelada: módulo atrás da tela. Prancha não carrega preço;
SINAPI sempre por estado quando orçamento acompanha (regra do dono).
"""
from __future__ import annotations
import csv, hashlib, io, json, math
from dataclasses import dataclass, field
from pathlib import Path
from xml.sax.saxutils import escape

ROTULO = "anteprojeto/ensaio; selo genérico declarado; NÃO APROVADO; RT vazio"
FORMATOS = {"A0": (841, 1189), "A1": (594, 841), "A2": (420, 594),
            "A3": (297, 420), "A4": (210, 297)}
ESCALAS = {"1:1", "1:20", "1:25", "1:50", "1:100", "1:200", "1:500"}
FORMATOS_PROTOCOLO = {"A0", "A1"}  # LC 425/2021 Lavras físico
PREFIXOS = {"Topos": "TOP", "Flora": "PAI", "Vias": "VIA", "Naiade": "PIS",
            "Stadium": "ESP", "Irrigacao": "IRR", "Mercurio": "CMP"}
REFERENCIAS_NORTE = {"verdadeiro", "magnetico", "projeto"}

class Recusa(ValueError):
    pass

@dataclass
class Norte:
    referencia: str = "verdadeiro"
    declinacao_graus: float | None = None
    declinacao_fonte: str = ""; declinacao_data: str = ""
    angulo_projeto_graus: float | None = None
    angulo_declarante: str = ""; angulo_data: str = ""
    coordenadas: str = ""

    def validar(self):
        if self.referencia not in REFERENCIAS_NORTE:
            raise Recusa(f"NORTE_REFERENCIA_INVALIDA:{self.referencia}")
        if self.referencia == "magnetico":
            if self.declinacao_graus is None:
                raise Recusa("NORTE_MAGNETICO_SEM_DECLINACAO")
            if not self.declinacao_fonte or not self.declinacao_data:
                raise Recusa("NORTE_DECLINACAO_SEM_FONTE_DATA")
        if self.referencia == "projeto":
            if self.angulo_projeto_graus is None:
                raise Recusa("NORTE_PROJETO_SEM_ANGULO")
            if not self.angulo_declarante or not self.angulo_data:
                raise Recusa("NORTE_ANGULO_SEM_DECLARANTE_DATA")
        return self

    def rotulo(self) -> str:
        nome = {"verdadeiro": "NORTE VERDADEIRO", "magnetico": "NORTE MAGNÉTICO",
                "projeto": "NORTE DO PROJETO"}[self.referencia]
        extra = ""
        if self.referencia == "magnetico":
            extra = (f" · declinação {self.declinacao_graus}° "
                     f"({self.declinacao_fonte}, {self.declinacao_data})")
        elif self.referencia == "projeto":
            extra = (f" · ângulo {self.angulo_projeto_graus}° "
                     f"({self.angulo_declarante}, {self.angulo_data})")
        coord = f" · {self.coordenadas}" if self.coordenadas else " · coordenadas ausência declarada"
        return nome + extra + coord

@dataclass
class Elemento:
    guid: str; modulo: str; tipo: str; rotulo: str = ""
    polilinha: list = field(default_factory=list)  # [(x,y) m] vista ensaio

@dataclass
class Prancha:
    codigo: str; modulo: str; titulo: str; formato: str = "A1"
    escala: str = "1:100"; revisao: str = "R00"
    guids: list = field(default_factory=list)
    rt: str = ""; prefeitura: str = ""; status: str = "NÃO APROVADO"

@dataclass
class Conjunto:
    projeto: str; municipio: str = "Lavras"; uf: str = "MG"
    uso: str = "kitnets"; lote: str = "12x25"
    norte: Norte = field(default_factory=Norte)
    elementos: list = field(default_factory=list)
    pranchas: list = field(default_factory=list)

    def validar(self):
        self.norte.validar()
        if self.uso in ("multifamiliar", "kitnets", "misto") and self.lote == "10x20":
            raise Recusa("USO_RECUSADO_LOTE_10X20: exige 300 m2/12 m "
                         "(LC 156/2008 Anexo III)")
        guids = {}
        for e in self.elementos:
            if not e.guid:
                raise Recusa("ELEMENTO_SEM_GUID")
            if e.guid in guids:
                raise Recusa(f"GUID_DUPLICADO:{e.guid}")
            if e.modulo not in PREFIXOS:
                raise Recusa(f"MODULO_DESCONHECIDO:{e.modulo}")
            for pt in e.polilinha:
                if len(pt) != 2 or not all(math.isfinite(v) for v in pt):
                    raise Recusa(f"GEOMETRIA_INVALIDA:{e.guid}")
            guids[e.guid] = e
        codigos = set()
        for p in self.pranchas:
            if p.codigo in codigos:
                raise Recusa(f"PRANCHA_DUPLICADA:{p.codigo}")
            codigos.add(p.codigo)
            if p.modulo not in PREFIXOS:
                raise Recusa(f"MODULO_DESCONHECIDO:{p.modulo}")
            if not p.codigo.startswith(PREFIXOS[p.modulo] + "-"):
                raise Recusa(f"CODIGO_FORA_DO_PREFIXO:{p.codigo}")
            if p.formato not in FORMATOS:
                raise Recusa(f"FORMATO_INVALIDO:{p.formato}")
            if p.escala not in ESCALAS:
                raise Recusa(f"ESCALA_INVALIDA:{p.escala}")
            if p.rt:
                raise Recusa("RT_PREENCHIDO_PELO_SOFTWARE: selo RT segue vazio")
            if p.prefeitura:
                raise Recusa("PREFEITURA_PREENCHIDA: caixa segue vazia")
            if p.status != "NÃO APROVADO":
                raise Recusa("STATUS_SEM_NAO_APROVADO")
            for g in p.guids:
                if g not in guids:
                    raise Recusa(f"GUID_ORFAO_NA_PRANCHA:{p.codigo}:{g}")
        return guids

    def cobertura(self):
        guids = self.validar()
        vistos = {}
        for p in self.pranchas:
            for g in p.guids:
                vistos.setdefault(g, []).append(p.codigo)
        return {"elementos": len(guids), "pranchas": len(self.pranchas),
                "elementos_documentados": len(vistos),
                "sem_prancha": sorted(g for g in guids if g not in vistos),
                "guid_em_varias_pranchas": {g: sorted(v) for g, v in
                                            sorted(vistos.items()) if len(v) > 1},
                "norte": self.norte.rotulo(), "rotulo": ROTULO}

    def hash_modelo(self):
        base = json.dumps(
            {"projeto": self.projeto, "uso": self.uso, "lote": self.lote,
             "norte": self.norte.rotulo(),
             "elementos": sorted((e.guid, e.modulo, e.tipo,
                                  [list(pt) for pt in e.polilinha])
                                 for e in self.elementos),
             "pranchas": sorted((p.codigo, p.formato, p.escala, p.revisao,
                                 tuple(sorted(p.guids))) for p in self.pranchas)},
            ensure_ascii=False, sort_keys=True)
        return hashlib.sha256(base.encode()).hexdigest()

def selo_texto(c: Conjunto, p: Prancha) -> list:
    return [
        f"SELO GENÉRICO DECLARADO — modelo oficial {c.municipio} não localizado",
        f"Projeto: {c.projeto} · {c.municipio}/{c.uf} · lote {c.lote} · uso {c.uso}",
        f"Prancha {p.codigo} · {p.modulo} · {p.titulo} · {p.formato} · escala {p.escala} · rev {p.revisao}",
        f"Orientação: {c.norte.rotulo()}",
        "Responsável técnico (RT): ______________________  ART/RRT: __________",
        "Prefeitura: [ caixa vazia ] AGUARDANDO PROTOCOLO — NÃO APROVADO",
        f"Hash do modelo: {c.hash_modelo()[:16]}… · {ROTULO}",
    ]

def _vista_svg(c: Conjunto, p: Prancha, w: int, h: int) -> str:
    """Vista geométrica ensaio: polilinhas escaladas ao quadro, norte p/ cima."""
    els = [e for e in c.elementos if e.guid in set(p.guids) and e.polilinha]
    if not els:
        return (f'<text x="30" y="180" font-size="13" font-family="sans-serif">'
                f'Sem geometria nesta prancha — ausência declarada</text>')
    xs = [x for e in els for x, _ in e.polilinha]
    ys = [y for e in els for _, y in e.polilinha]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    largura, altura = 30, 150
    qw, qh = w - 60, h - 320
    sx = qw / max(x1 - x0, 1e-9); sy = qh / max(y1 - y0, 1e-9)
    s = min(sx, sy)
    partes = [f'<rect x="{largura}" y="{altura}" width="{qw}" height="{qh}" '
              f'fill="none" stroke="#999"/>',
              f'<text x="{w-70}" y="{altura-12}" font-size="13" '
              f'font-family="sans-serif">N ↑ {escape(c.norte.referencia)}</text>']
    for e in els:
        pts = " ".join(f"{largura + (x - x0) * s:.1f},{altura + qh - (y - y0) * s:.1f}"
                       for x, y in e.polilinha)
        partes.append(f'<polyline points="{pts}" fill="none" stroke="black" '
                      f'stroke-width="1.5"/>')
        gx, gy = e.polilinha[0]
        partes.append(f'<text x="{largura + (gx - x0) * s + 3:.1f}" '
                      f'y="{altura + qh - (gy - y0) * s - 3:.1f}" font-size="10" '
                      f'font-family="monospace">{escape(e.guid)}</text>')
    return "".join(partes)

def prancha_svg(c: Conjunto, p: Prancha) -> str:
    c.validar()
    w, h = FORMATOS[p.formato]
    els = [e for e in c.elementos if e.guid in set(p.guids)]
    selo = "".join(
        f'<text x="30" y="{h - 126 + 16 * i}" font-size="12" font-family="monospace">'
        f'{escape(t)}</text>' for i, t in enumerate(selo_texto(c, p)))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" '
            f'viewBox="0 0 {w} {h}"><rect x="10" y="10" width="{w-20}" height="{h-20}" '
            f'fill="white" stroke="black" stroke-width="2"/>'
            f'<text x="30" y="60" font-size="26" font-family="sans-serif">'
            f'{escape(p.codigo)} — {escape(p.titulo)}</text>'
            f'<text x="30" y="90" font-size="15" font-family="sans-serif">'
            f'{escape(p.modulo)} · {escape(c.projeto)} · {p.formato} · {p.escala} · rev {p.revisao}</text>'
            f'<text x="30" y="118" font-size="13" font-family="sans-serif">'
            f'Vista ensaio declarada · {len(els)} elementos mesmo GUID · {escape(c.norte.rotulo())}</text>'
            f'{_vista_svg(c, p, w, h)}'
            f'<rect x="20" y="{h-146}" width="{w-40}" height="128" fill="none" '
            f'stroke="black"/>{selo}</svg>')

def _pdf_texto(paginas: list) -> bytes:
    objetos, conteudos = [], []
    for linhas in paginas:
        txt = "BT /F1 11 Tf 40 1130 Td " + " ".join(
            f"({t.replace(chr(92), '/').replace('(', '[').replace(')', ']')}) Tj 0 -16 Td"
            for t in linhas) + " ET"
        conteudos.append(txt.encode("latin-1", "replace"))
    n = len(paginas)
    kids = " ".join(f"{4 + 2 * i} 0 R" for i in range(n))
    objetos.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objetos.append(f"<< /Type /Pages /Kids [{kids}] /Count {n} >>".encode())
    objetos.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    for i, conteudo in enumerate(conteudos):
        objetos.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 842 1191] "
                       f"/Resources << /Font << /F1 3 0 R >> >> "
                       f"/Contents {5 + 2 * i} 0 R >>".encode())
        objetos.append(b"<< /Length " + str(len(conteudo)).encode() +
                       b" >>\nstream\n" + conteudo + b"\nendstream")
    saida = bytearray(b"%PDF-1.4\n"); offsets = []
    for i, obj in enumerate(objetos, 1):
        offsets.append(len(saida))
        saida += f"{i} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref = len(saida)
    saida += f"xref\n0 {len(objetos) + 1}\n0000000000 65535 f \n".encode()
    for off in offsets:
        saida += f"{off:010d} 00000 n \n".encode()
    saida += (f"trailer << /Size {len(objetos) + 1} /Root 1 0 R >>\n"
              f"startxref\n{xref}\n%%EOF").encode()
    return bytes(saida)

def conjunto_pdf(c: Conjunto) -> bytes:
    c.validar()
    paginas = []
    for p in c.pranchas:
        els = [e for e in c.elementos if e.guid in set(p.guids)]
        paginas.append([f"{p.codigo} - {p.titulo} ({p.modulo})",
                        f"{c.projeto} - {c.municipio}/{c.uf} - {p.formato} {p.escala} rev {p.revisao}",
                        f"Elementos mesmo GUID: {len(els)}"] +
                       [f"{e.guid} {e.tipo} {e.rotulo}" for e in els[:40]] +
                       [""] + [t.replace("—", "-").replace("·", "-").replace("↑", "^")
                               for t in selo_texto(c, p)])
    return _pdf_texto(paginas)

def conjunto_dxf(c: Conjunto) -> str:
    """DXF ASCII R12: camada por prefixo + geometria POLYLINE + selo/norte."""
    c.validar()
    camadas = sorted({PREFIXOS[p.modulo] for p in c.pranchas} |
                     {"SELO_GENERICO", "PREFEITURA_NAO_APROVADO", "NORTE"})
    out = ["0", "SECTION", "2", "HEADER", "9", "$ACADVER", "1", "AC1009",
           "9", "$INSUNITS", "70", "6", "0", "ENDSEC",
           "0", "SECTION", "2", "TABLES", "0", "TABLE", "2", "LAYER",
           "70", str(len(camadas))]
    for nome in camadas:
        out += ["0", "LAYER", "2", nome, "70", "0", "62", "7", "6", "CONTINUOUS"]
    out += ["0", "ENDTAB", "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES"]
    for e in c.elementos:
        if len(e.polilinha) >= 2:
            out += ["0", "POLYLINE", "8", PREFIXOS[e.modulo], "66", "1",
                    "10", "0.0", "20", "0.0", "30", "0.0"]
            for x, y in e.polilinha:
                out += ["0", "VERTEX", "8", PREFIXOS[e.modulo],
                        "10", f"{x:.3f}", "20", f"{y:.3f}", "30", "0.0"]
            out += ["0", "SEQEND"]
    y = -2.0
    for p in c.pranchas:
        for t in [f"{p.codigo} {p.titulo} {p.formato} {p.escala} rev {p.revisao}"] + \
                 selo_texto(c, p):
            ascii_t = t.encode("ascii", "backslashreplace").decode()
            camada = ("PREFEITURA_NAO_APROVADO" if "APROVADO" in ascii_t else
                      "NORTE" if "NORTE" in ascii_t else
                      "SELO_GENERICO" if "SELO" in t else PREFIXOS[p.modulo])
            out += ["0", "TEXT", "8", camada, "10", "0.0", "20", f"{y:.2f}",
                    "30", "0.0", "40", "0.25", "1", ascii_t]
            y -= 0.4
        y -= 0.6
    out += ["0", "ENDSEC", "0", "EOF"]
    return "\n".join(out) + "\n"

def lista_pranchas(c: Conjunto) -> list:
    c.validar()
    return [{"codigo": p.codigo, "modulo": p.modulo, "titulo": p.titulo,
             "formato": p.formato, "escala": p.escala, "revisao": p.revisao,
             "elementos_guid": len(p.guids),
             "protocolo_formato_ok": p.formato in FORMATOS_PROTOCOLO,
             "norte_referencia": c.norte.referencia,
             "status": p.status, "rt": "", "prefeitura": ""}
            for p in sorted(c.pranchas, key=lambda p: p.codigo)]

def gerar_pacote(c: Conjunto, destino) -> dict:
    destino = Path(destino); destino.mkdir(parents=True, exist_ok=True)
    arquivos = {}
    for p in c.pranchas:
        nome = f"{p.codigo}.svg"
        (destino / nome).write_text(prancha_svg(c, p), encoding="utf-8")
        arquivos[nome] = hashlib.sha256((destino / nome).read_bytes()).hexdigest()
    (destino / "conjunto-terreno.pdf").write_bytes(conjunto_pdf(c))
    (destino / "conjunto-terreno.dxf").write_text(conjunto_dxf(c), encoding="ascii")
    lista = lista_pranchas(c)
    (destino / "lista-pranchas.json").write_text(
        json.dumps({"projeto": c.projeto, "hash_modelo": c.hash_modelo(),
                    "cobertura": c.cobertura(), "pranchas": lista,
                    "rotulo": ROTULO}, ensure_ascii=False, indent=2), encoding="utf-8")
    buf = io.StringIO(); w = csv.DictWriter(buf, fieldnames=list(lista[0]))
    w.writeheader(); w.writerows(lista)
    (destino / "lista-pranchas.csv").write_text(buf.getvalue(), encoding="utf-8")
    for nome in ("conjunto-terreno.pdf", "conjunto-terreno.dxf",
                 "lista-pranchas.json", "lista-pranchas.csv"):
        arquivos[nome] = hashlib.sha256((destino / nome).read_bytes()).hexdigest()
    manifesto = {"hash_modelo": c.hash_modelo(), "cobertura": c.cobertura(),
                 "arquivos_sha256": arquivos, "rotulo": ROTULO,
                 "dwg": "não gerado — DXF ASCII R12 aberto; DWG só convertido/conferido pelo RT"}
    (destino / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifesto

def prova_kitnets() -> Conjunto:
    """Prova ensaio kitnets 12x25: terreno/paisagismo/vias/lago E1–E7."""
    elementos = [
        Elemento("TOP-0001", "Topos", "curva_nivel", "cota 100,0 m",
                 [(0, 2), (4, 3), (8, 2.5), (12, 3.5)]),
        Elemento("TOP-0002", "Topos", "curva_nivel", "cota 101,0 m",
                 [(0, 9), (4, 10), (8, 9.5), (12, 10.5)]),
        Elemento("TOP-0003", "Topos", "curva_nivel", "cota 102,0 m",
                 [(0, 17), (4, 18), (8, 17.5), (12, 18.5)]),
        Elemento("TOP-0004", "Topos", "plataforma", "plato edificio cota 101",
                 [(2, 6), (10, 6), (10, 16), (2, 16), (2, 6)]),
        Elemento("PAI-0001", "Flora", "canteiro", "canteiro 24 m2 mistura 50/30/20",
                 [(1, 19), (7, 19), (7, 23), (1, 23), (1, 19)]),
        Elemento("PAI-0002", "Flora", "gramado", "gramado permeavel",
                 [(8, 19), (11.5, 19), (11.5, 24), (8, 24), (8, 19)]),
        Elemento("PAI-0003", "Flora", "caminho_plantas", "6 plantas caminho frente",
                 [(1, 1), (11, 1)]),
        Elemento("VIA-0001", "Vias", "eixo_via", "eixo ensaio declividade max 2,0%",
                 [(0, 0), (6, 0.5), (12, 0)]),
        Elemento("VIA-0002", "Vias", "rampa", "rampa acessivel premissa 8,33%",
                 [(10, 2), (11.5, 5)]),
        Elemento("PIS-0001", "Naiade", "contorno_lago", "espelho 72,5 m2 vol 63,6432 m3",
                 [(2, 8), (5, 6.5), (9, 7), (10, 10), (7, 13), (3, 12), (2, 8)]),
        Elemento("PIS-0002", "Naiade", "borda_praia", "praia entrada zero areia 2,7 m3",
                 [(3, 12), (7, 13)]),
        Elemento("IRR-0001", "Irrigacao", "zona_irrigacao", "3 zonas 506,67 L/dia",
                 [(1, 20), (11, 20), (11, 24)]),
    ]
    pranchas = [
        Prancha("TOP-01", "Topos", "Terreno, curvas de nível e plataformas",
                "A1", "1:100", "R00", ["TOP-0001", "TOP-0002", "TOP-0003", "TOP-0004"]),
        Prancha("PAI-01", "Flora", "Paisagismo, canteiros e permeável",
                "A1", "1:100", "R00", ["PAI-0001", "PAI-0002", "PAI-0003", "IRR-0001"]),
        Prancha("VIA-01", "Vias", "Vias, eixo e rampa acessível",
                "A1", "1:100", "R00", ["VIA-0001", "VIA-0002", "TOP-0004"]),
        Prancha("PIS-01", "Naiade", "Lago orgânico e borda praia",
                "A1", "1:50", "R00", ["PIS-0001", "PIS-0002", "TOP-0002"]),
        Prancha("CMP-01", "Mercurio", "Compatibilização exterior federada",
                "A1", "1:100", "R00",
                ["TOP-0004", "PAI-0001", "VIA-0001", "PIS-0001"]),
    ]
    return Conjunto("Kitnets ensaio 12x25 exterior", elementos=elementos,
                    pranchas=pranchas)

if __name__ == "__main__":
    c = prova_kitnets()
    m = gerar_pacote(c, Path(__file__).parent / "exemplos")
    print(json.dumps({"cobertura": m["cobertura"], "hash_modelo": m["hash_modelo"]},
                     ensure_ascii=False, indent=2))
