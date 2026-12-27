"""Aurion documentação OA — item 5 fila OA (27/12/2026).

Fluxo OA (engenharia reversa limpa, sem copiar Archicad/Revit):
modelo federado -> vistas por disciplina -> pranchas ABNT mesmo GUID ->
selo -> lista de pranchas/revisão -> export PDF/DXF/SVG com hash.

Regras pétreas: selo Lavras genérico declarado (modelo oficial não
localizado), caixa da prefeitura vazia NÃO APROVADO, RT vazio 0/21,
veredito do RT/prefeitura, ausência declarada nunca inventada.
SINAPI não entra em prancha; quando orçamento acompanha, vale a regra
permanente do dono: SINAPI sempre por estado (UF+regime+data-base).
Interface congelada: módulo atrás da tela.
"""
from __future__ import annotations
import csv, hashlib, io, json
from dataclasses import dataclass, field
from pathlib import Path
from xml.sax.saxutils import escape

ROTULO = "anteprojeto/ensaio; selo genérico declarado; NÃO APROVADO; RT vazio 0/21"
# Série A (ISO 216), mm — dimensões físicas declaradas, sem norma paga transcrita.
FORMATOS = {"A0": (841, 1189), "A1": (594, 841), "A2": (420, 594),
            "A3": (297, 420), "A4": (210, 297)}
ESCALAS = {"1:1", "1:20", "1:25", "1:50", "1:100", "1:200", "1:500"}
# LC 425/2021 Lavras: físico protocolo A1/A0; digital 1:1 ou 1:100.
FORMATOS_PROTOCOLO = {"A0", "A1"}
DISCIPLINAS = {  # módulo Aurion -> prefixo de prancha
    "Vesta": "ARQ", "Vulcano": "EST", "Jupiter": "ELE", "Netuno": "HID",
    "MEP": "MEP", "Flora": "PAI", "Naiade": "PIS", "Apolo": "SOL",
    "Topos": "TOP", "Stadium": "ESP", "Saturno": "ORC", "Mercurio": "CMP",
}

class Recusa(ValueError):
    pass

@dataclass
class Elemento:
    guid: str; modulo: str; tipo: str; rotulo: str = ""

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
    elementos: list = field(default_factory=list)
    pranchas: list = field(default_factory=list)

    def validar(self):
        if self.uso in ("multifamiliar", "kitnets", "misto") and self.lote == "10x20":
            raise Recusa("USO_RECUSADO_LOTE_10X20: multifamiliar/misto/kitnets "
                         "exige 300 m2/12 m (LC 156/2008 Anexo III)")
        guids = {}
        for e in self.elementos:
            if not e.guid:
                raise Recusa("ELEMENTO_SEM_GUID")
            if e.guid in guids:
                raise Recusa(f"GUID_DUPLICADO:{e.guid}")
            if e.modulo not in DISCIPLINAS:
                raise Recusa(f"MODULO_DESCONHECIDO:{e.modulo}")
            guids[e.guid] = e
        codigos = set()
        for p in self.pranchas:
            if p.codigo in codigos:
                raise Recusa(f"PRANCHA_DUPLICADA:{p.codigo}")
            codigos.add(p.codigo)
            if p.modulo not in DISCIPLINAS:
                raise Recusa(f"MODULO_DESCONHECIDO:{p.modulo}")
            if not p.codigo.startswith(DISCIPLINAS[p.modulo] + "-"):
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
        """Reconciliação: todo elemento em >=1 prancha; GUID idêntico."""
        guids = self.validar()
        vistos = {}
        for p in self.pranchas:
            for g in p.guids:
                vistos.setdefault(g, []).append(p.codigo)
        sem = sorted(g for g in guids if g not in vistos)
        return {"elementos": len(guids), "pranchas": len(self.pranchas),
                "elementos_documentados": len(vistos),
                "sem_prancha": sem,
                "por_disciplina": {m: sum(1 for p in self.pranchas if p.modulo == m)
                                   for m in sorted({p.modulo for p in self.pranchas})},
                "rotulo": ROTULO}

    def hash_modelo(self):
        base = json.dumps(
            {"projeto": self.projeto, "uso": self.uso, "lote": self.lote,
             "elementos": sorted((e.guid, e.modulo, e.tipo) for e in self.elementos),
             "pranchas": sorted((p.codigo, p.formato, p.escala, p.revisao,
                                 tuple(sorted(p.guids))) for p in self.pranchas)},
            ensure_ascii=False, sort_keys=True)
        return hashlib.sha256(base.encode()).hexdigest()

def selo_texto(c: Conjunto, p: Prancha) -> list:
    return [
        f"SELO GENÉRICO DECLARADO — modelo oficial {c.municipio} não localizado",
        f"Projeto: {c.projeto} · {c.municipio}/{c.uf} · lote {c.lote} · uso {c.uso}",
        f"Prancha {p.codigo} · {p.modulo} · {p.titulo} · {p.formato} · escala {p.escala} · rev {p.revisao}",
        "Responsável técnico (RT): ______________________  ART/RRT: __________",
        "Prefeitura: [ caixa vazia ] AGUARDANDO PROTOCOLO — NÃO APROVADO",
        f"Hash do modelo: {c.hash_modelo()[:16]}… · {ROTULO}",
    ]

def prancha_svg(c: Conjunto, p: Prancha) -> str:
    c.validar()
    w, h = FORMATOS[p.formato]
    els = [e for e in c.elementos if e.guid in set(p.guids)]
    linhas = "".join(
        f'<text x="30" y="{150 + 18 * i}" font-size="13" font-family="monospace">'
        f'{escape(e.guid)} · {escape(e.tipo)} · {escape(e.rotulo)}</text>'
        for i, e in enumerate(els[:28]))
    if len(els) > 28:
        linhas += (f'<text x="30" y="{150 + 18 * 28}" font-size="13" '
                   f'font-family="monospace">+ {len(els) - 28} elementos na lista (GUID)</text>')
    selo = "".join(
        f'<text x="30" y="{h - 110 + 16 * i}" font-size="12" font-family="monospace">'
        f'{escape(t)}</text>' for i, t in enumerate(selo_texto(c, p)))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" '
            f'viewBox="0 0 {w} {h}"><rect x="10" y="10" width="{w-20}" height="{h-20}" '
            f'fill="white" stroke="black" stroke-width="2"/>'
            f'<text x="30" y="60" font-size="26" font-family="sans-serif">'
            f'{escape(p.codigo)} — {escape(p.titulo)}</text>'
            f'<text x="30" y="90" font-size="15" font-family="sans-serif">'
            f'{escape(p.modulo)} · {escape(c.projeto)} · {p.formato} · {p.escala} · rev {p.revisao}</text>'
            f'<text x="30" y="120" font-size="13" font-family="sans-serif">'
            f'Elementos pelo mesmo GUID do modelo federado ({len(els)}):</text>'
            f'{linhas}<rect x="20" y="{h-130}" width="{w-40}" height="112" fill="none" '
            f'stroke="black"/>{selo}</svg>')

def _pdf_texto(paginas: list) -> bytes:
    """PDF mínimo stdlib, 1 página A3 ensaio por prancha (não é protocolo)."""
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
                       [""] + [t.replace("—", "-").replace("·", "-") for t in selo_texto(c, p)])
    return _pdf_texto(paginas)

def conjunto_dxf(c: Conjunto) -> str:
    """DXF ASCII R12: camada por disciplina + selo genérico declarado."""
    c.validar()
    camadas = sorted({DISCIPLINAS[p.modulo] for p in c.pranchas} |
                     {"SELO_GENERICO", "PREFEITURA_NAO_APROVADO", "TEXTO"})
    out = ["0", "SECTION", "2", "HEADER", "9", "$ACADVER", "1", "AC1009",
           "9", "$INSUNITS", "70", "6", "0", "ENDSEC",
           "0", "SECTION", "2", "TABLES", "0", "TABLE", "2", "LAYER",
           "70", str(len(camadas))]
    for nome in camadas:
        out += ["0", "LAYER", "2", nome, "70", "0", "62", "7", "6", "CONTINUOUS"]
    out += ["0", "ENDTAB", "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES"]
    y = 0.0
    for p in c.pranchas:
        textos = [f"{p.codigo} {p.titulo} {p.formato} {p.escala} rev {p.revisao}"] + \
                 selo_texto(c, p)
        for t in textos:
            ascii_t = t.encode("ascii", "backslashreplace").decode()
            camada = "PREFEITURA_NAO_APROVADO" if "NÃO APROVADO" in t or "NAO" in ascii_t \
                else ("SELO_GENERICO" if "SELO" in t else DISCIPLINAS[p.modulo])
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
             "status": p.status, "rt": "", "prefeitura": ""}
            for p in sorted(c.pranchas, key=lambda p: p.codigo)]

def gerar_pacote(c: Conjunto, destino) -> dict:
    destino = Path(destino); destino.mkdir(parents=True, exist_ok=True)
    arquivos = {}
    for p in c.pranchas:
        nome = f"{p.codigo}.svg"
        (destino / nome).write_text(prancha_svg(c, p), encoding="utf-8")
        arquivos[nome] = hashlib.sha256((destino / nome).read_bytes()).hexdigest()
    (destino / "conjunto-pranchas.pdf").write_bytes(conjunto_pdf(c))
    (destino / "conjunto-pranchas.dxf").write_text(conjunto_dxf(c), encoding="ascii")
    lista = lista_pranchas(c)
    (destino / "lista-pranchas.json").write_text(
        json.dumps({"projeto": c.projeto, "hash_modelo": c.hash_modelo(),
                    "cobertura": c.cobertura(), "pranchas": lista,
                    "rotulo": ROTULO}, ensure_ascii=False, indent=2), encoding="utf-8")
    buf = io.StringIO(); w = csv.DictWriter(buf, fieldnames=list(lista[0]))
    w.writeheader(); w.writerows(lista)
    (destino / "lista-pranchas.csv").write_text(buf.getvalue(), encoding="utf-8")
    for nome in ("conjunto-pranchas.pdf", "conjunto-pranchas.dxf",
                 "lista-pranchas.json", "lista-pranchas.csv"):
        arquivos[nome] = hashlib.sha256((destino / nome).read_bytes()).hexdigest()
    manifesto = {"hash_modelo": c.hash_modelo(), "cobertura": c.cobertura(),
                 "arquivos_sha256": arquivos, "rotulo": ROTULO,
                 "dwg": "não gerado — DXF ASCII R12 aberto; DWG só convertido/conferido pelo RT"}
    (destino / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifesto

def prova_kitnets() -> Conjunto:
    """Prova ensaio kitnets 12x25 (dentro do mínimo Lavras), GUID estável."""
    plano = [("Vesta", "ARQ-01", "Planta baixa e cortes", 24),
              ("Vulcano", "EST-01", "Forma e armadura conceitual", 30),
              ("Jupiter", "ELE-01", "Pontos, circuitos e unifilar", 24),
              ("Netuno", "HID-01", "Redes AF/AQ/esgoto e isométrico", 40),
              ("MEP", "MEP-01", "Incêndio e rota de fuga", 12),
              ("Flora", "PAI-01", "Permeável e paisagismo", 8),
              ("Apolo", "SOL-01", "Fotovoltaico e ligação", 6),
              ("Topos", "TOP-01", "Terreno, recuos e certidão", 4)]
    elementos, pranchas = [], []
    for modulo, codigo, titulo, qtd in plano:
        guids = []
        for i in range(1, qtd + 1):
            guid = f"{DISCIPLINAS[modulo]}-{i:04d}"
            elementos.append(Elemento(guid, modulo, "elemento", f"{modulo} {i}"))
            guids.append(guid)
        pranchas.append(Prancha(codigo, modulo, titulo, "A1", "1:100", "R00", guids))
    # Mesmo GUID em duas disciplinas: parede Vesta aparece na compatibilização.
    pranchas.append(Prancha("CMP-01", "Mercurio", "Compatibilização federada",
                            "A1", "1:100", "R00", ["ARQ-0001", "EST-0001", "ELE-0001"]))
    return Conjunto("Kitnets ensaio 12x25", elementos=elementos, pranchas=pranchas)

if __name__ == "__main__":
    c = prova_kitnets()
    m = gerar_pacote(c, Path(__file__).parent / "exemplos")
    print(json.dumps({"cobertura": m["cobertura"], "hash_modelo": m["hash_modelo"]},
                     ensure_ascii=False, indent=2))
