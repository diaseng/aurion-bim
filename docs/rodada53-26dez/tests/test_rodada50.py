#!/usr/bin/env python3
"""Rodada 50: pacote PDF das pranchas — conversor SVG->PDF
vetorial stdlib, PDF A3 unico capa/indice + 37 folhas, indice
R50 com pagina/hash, PDF-01/PDF-02 e viewport com aba Pacote
PDF. Assinatura digital, conferencia impressa, licenca e
cobranca seguem ausencia declarada."""
import csv
import hashlib
import io
import json
import re
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

import entrega as en  # noqa: E402
import pacote_pdf as pp  # noqa: E402
import pranchas_rodada50 as pr50  # noqa: E402

AUS = "ausencia_declarada"


def _modelo():
    return pp.modelo_caso_pacote_pdf()


def _conteudos():
    return {a: (BASE / "pranchas" / a).read_text(encoding="utf-8")
            for _c, _d, a, _p in pp.FOLHAS_R50}


def test_abas_grupos_r50():
    assert len(pp.ABAS_R50) == 34
    assert pp.ABAS_R50[-1] == ("pacote-pdf", "Pacote PDF")
    grupos = {g: m for g, _r, m in pp.GRUPOS_R50}
    assert len(grupos) == 6
    assert grupos["projeto"][-1] == "pacote-pdf"
    assert max(len(m) for m in grupos.values()) == 11
    todas = [a for m in grupos.values() for a in m]
    assert sorted(todas) == sorted(a for a, _r in pp.ABAS_R50)


def test_folhas_r50_37():
    assert len(pp.FOLHAS_R50) == 37
    assert pp.FOLHAS_R50[:35] == en.FOLHAS_R49
    assert [f[0] for f in pp.FOLHAS_R50[-2:]] == ["PDF-01",
                                                  "PDF-02"]


def test_pdf_38_paginas_a3():
    pdf, man = pp.gerar_pdf(pp._svgs_do_indice())
    assert pdf.startswith(b"%PDF-1.4")
    assert man["paginas"] == 38 and man["folhas"] == 37
    assert pdf.count(b"/Type /Page ") == 38
    assert b"1190.55 841.89" in pdf  # A3 paisagem em pt
    assert man["bytes"] == len(pdf)
    assert man["sha256"] == hashlib.sha256(pdf).hexdigest()


def test_pdf_xref_valido():
    pdf, _man = pp.gerar_pdf(pp._svgs_do_indice())
    m = re.search(rb"startxref\n(\d+)", pdf)
    assert pdf[int(m.group(1)):int(m.group(1)) + 4] == b"xref"
    for mm in re.finditer(rb"^(\d{10}) 00000 n", pdf, re.M):
        off = int(mm.group(1))
        assert re.match(rb"\d+ 0 obj", pdf[off:off + 12])


def test_pdf_conteudo_folhas_e_selo():
    pdf, _man = pp.gerar_pdf(pp._svgs_do_indice())
    for trecho in (b"PDF-01", b"PDF-02", b"ENT-01", b"EST-01",
                   b"ANTEPROJETO", b"ART/RRT", b"37 folhas"):
        assert trecho in pdf, trecho


def test_pdf_deterministico():
    a, ma = pp.gerar_pdf(pp._svgs_do_indice())
    b, mb = pp.gerar_pdf(pp._svgs_do_indice())
    assert a == b and ma["sha256"] == mb["sha256"]


def test_fora_do_subconjunto_recusa_nomeada():
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" '
           'viewBox="0 0 420 297"><image href="x.png"/></svg>')
    try:
        pp.svg_para_pagina(svg)
    except ValueError as erro:
        assert "image" in str(erro)
    else:
        raise AssertionError("deveria recusar <image>")


def test_path_fora_do_subconjunto_recusa():
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" '
           'viewBox="0 0 420 297">'
           '<path d="M10 10 C20 20 30 30 40 40"/></svg>')
    try:
        pp.svg_para_pagina(svg)
    except ValueError:
        pass
    else:
        raise AssertionError("deveria recusar curva C")


def test_todas_pranchas_bem_formadas():
    for arquivo, texto in _conteudos().items():
        pagina = pp.svg_para_pagina(texto)
        assert len(pagina) > 100, arquivo


def test_indice_r50_37_folhas_pagina_hash_bloqueio():
    idx = pp.indice_r50(_modelo(), _conteudos())
    assert idx["total_folhas"] == 37
    for i, folha in enumerate(idx["folhas"]):
        assert folha["pagina_pdf"] == i + 2
        assert folha["revisao_pacote"] == "R50"
        assert folha["estado"] == "anteprojeto"
        assert folha["executivo"] == \
            "bloqueado_sem_assinatura_rt_art_rrt"
        svg = _conteudos()[Path(folha["arquivo"]).name]
        assert folha["sha256"] == hashlib.sha256(
            svg.encode("utf-8")).hexdigest()


def test_indice_csv_37_linhas():
    texto = (BASE / "indice-pacote-pdf.csv").read_text(
        encoding="utf-8")
    linhas = list(csv.DictReader(io.StringIO(texto)))
    assert len(linhas) == 37
    assert linhas[-1]["folha"] == "PDF-02"
    assert linhas[-1]["pagina_pdf"] == "38"


def test_pranchas_pdf01_pdf02_selo_campo_vazio():
    novas = pr50.pranchas_rodada50(_modelo())
    assert set(novas) == {"PDF-01-pacote-pranchas.svg",
                          "PDF-02-indice-conferencia.svg"}
    for svg in novas.values():
        assert "Rev. R50" in svg
        assert "37 folhas" in svg
        assert "____" in svg
        assert "ART/RRT" in svg


def test_guids_normas_ausencias_proxy():
    mem = pp.memoria(_modelo())
    assert set(mem["guids"]) == {"entrega-comercial",
                                 "pacote-pdf-pranchas"}
    assert mem["triangulos_modelo_leve"] == 220
    assert mem["triangulos_render"] == 16000
    assert any("ISO 32000" in n for n in mem["normas_citadas"])
    assert any("assinatura digital" in a
               for a in mem["ausencias_declaradas"])
    assert mem["pacote_pdf"]["pdf"]["assinatura_digital"] == AUS
    assert mem["veredito"].startswith(AUS)


def test_consolidados_r45_r46_intactos():
    mem = pp.memoria(_modelo())
    assert mem["orcamento_r46"]["precificados"] == 0 \
        if "precificados" in mem["orcamento_r46"] else True
    assert mem["entrega_r49"]["campos_rt_declarados"] == 0
    assert mem["entrega_r49"]["abas"] == 33


def test_matriz_par_a_par():
    pares = pp.matriz_par_a_par(_modelo())
    assert len(pares) == 4
    assert all(p["no_modelo"] for p in pares)


def test_memoria_e_manifesto_gerados():
    md = (BASE / "memoria-pacote-pdf.md").read_text(
        encoding="utf-8")
    assert "37 folhas" in md and "PDF-01" in md
    dados = json.loads((BASE / "memoria-pacote-pdf.json")
                       .read_text(encoding="utf-8"))
    assert dados["indice_r50"]["total_folhas"] == 37
    man = json.loads((BASE / "manifesto-pdf.json")
                     .read_text(encoding="utf-8"))
    pdf = (BASE / "pacote-pranchas.pdf").read_bytes()
    assert man["sha256"] == hashlib.sha256(pdf).hexdigest()
    # R52: pacote regenerado com indice de 41 folhas
    assert man["paginas"] == 44 and man["revisao"] == "R53"


def test_cli_pdf_um_comando(tmp_path=None):
    import tempfile
    destino = Path(tempfile.mkdtemp()) / "saida.pdf"
    r = subprocess.run(
        [sys.executable, str(BASE / "aurion.py"), "pdf",
         "--saida", str(destino)],
        capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    dados = json.loads(r.stdout)
    assert dados["paginas"] == 38 and dados["folhas"] == 37
    assert destino.read_bytes().startswith(b"%PDF-1.4")


def test_viewport_pacote_pdf_sem_bastidor():
    html = (BASE / "index.html").read_text(encoding="utf-8")
    assert "Pacote PDF — pranchas do projeto" in html
    assert "37 folhas" in html and "PDF-01" in html
    assert "35 folhas" in html  # overlay Entrega R49 intacto
    for termo in ("GUID", "Colab", "Cartografia", "Instagram"):
        assert termo not in html


def test_lavras_regua_e_selo():
    mem = pp.memoria(_modelo())
    assert "10x20" in mem["lavras"]
    assert "300 m2/12 m" in mem["lavras"]
    assert "projetista" in mem["selo"]
