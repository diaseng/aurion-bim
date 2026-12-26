#!/usr/bin/env python3
"""Rodada 47: IFC4 exportado + viewer proprio + validacao
estrutural independente sobre o mesmo federado um GUID;
round-trip GUID<->GlobalId, recusa sem clamp, IFC-01/IFC-02,
indice R47 das 31 folhas e viewport."""
import csv
import hashlib
import io
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

import ifc_viewer as iv  # noqa: E402
import pranchas_rodada47 as pr47  # noqa: E402

AUS = "ausencia_declarada"


def _modelo():
    return iv.modelo_caso_ifc()


def _conteudos(modelo):
    conteudos = dict(pr47.pranchas_rodada47(modelo))
    for _c, _d, arquivo, _p in iv.FOLHAS_R47:
        caminho = BASE / "pranchas" / arquivo
        if arquivo not in conteudos and caminho.exists():
            conteudos[arquivo] = caminho.read_text(
                encoding="utf-8")
    return conteudos


def _recusa(fn):
    try:
        fn()
    except ValueError:
        return True
    return False


def test_globalid_bijecao():
    m = _modelo()
    for g in iv.guids_do_modelo(m):
        gid = iv.guid_para_globalid(g)
        assert len(gid) == 22 and gid[0] in "0123"
        assert iv.globalid_para_guid(gid) == g
    assert _recusa(lambda: iv.globalid_para_guid("curto"))
    assert _recusa(lambda: iv.globalid_para_guid("9" + "0" * 21))


def test_exportacao_deterministica_e_cabecalho():
    m = _modelo()
    a, b = iv.exportar_ifc(m), iv.exportar_ifc(_modelo())
    assert a == b
    assert a.startswith("ISO-10303-21;")
    assert "FILE_SCHEMA(('IFC4'));" in a
    assert a.rstrip().endswith("END-ISO-10303-21;")
    assert "anteprojeto" in a and "ART/RRT" in a


def test_round_trip_completo():
    m = _modelo()
    rt = iv.round_trip(m)
    assert rt["faltando"] == []
    assert rt["guids_no_ifc_do_modelo"] == rt["guids_modelo"] == 67
    assert rt["paredes_ifc"] == rt["paredes_modelo"] == 1
    assert rt["proxies_ifc"] == rt["instancias_modelo"] == 65
    assert rt["pavimentos_ifc"] == 2
    assert rt["total_entidades"] == 104


def test_espessura_ausente_sem_solido_inventado():
    m = _modelo()
    texto = iv.exportar_ifc(m)
    assert "IFCEXTRUDEDAREASOLID" not in texto
    assert "espessura: ausencia declarada" in texto
    v = iv.viewer(m, texto)
    assert v["parede"]["espessura_m"] == AUS
    assert v["parede"]["comprimento_m"] == 3.6
    assert v["parede"]["altura_m"] == 2.8
    assert v["parede"]["area_m2"] == 10.08


def test_espessura_declarada_gera_solido():
    m = _modelo()
    parede = next(iter(m.paredes.values()))
    parede["espessura_m"] = 0.15
    texto = iv.exportar_ifc(m)
    assert "IFCEXTRUDEDAREASOLID" in texto
    assert iv.round_trip(m, texto)["faltando"] == []


def test_viewer_arvore_e_ausencias():
    v = iv.viewer(_modelo())
    assert v["elementos"] == 66
    assert v["viewer_terceiro"] == AUS
    assert any("10x20" in n for n in v["arvore"])
    assert v["contagem_por_tipo"]["IFCPROJECT"] == 1
    assert v["contagem_por_tipo"]["IFCBUILDINGSTOREY"] == 2


def test_recusa_sem_clamp_sem_alterar():
    m = _modelo()
    bom = iv.exportar_ifc(m)
    iv.importar_ifc(m, bom)
    antes = dict(m.ifc_importado)
    casos = [
        "", "   ", bom[:200],
        bom.replace("IFC4", "IFC2X3"),
        bom.replace("#2=IFCORGANIZATION", "#1=IFCORGANIZATION"),
        bom.replace("(#{0})".format(2), "(#9999)", 1)
        if "(#2)" in bom else bom + "#999=IFCWALL(#888);",
        bom.replace("END-ISO-10303-21;", ""),
    ]
    # referencia quebrada garantida:
    casos.append(bom.replace("DATA;", "DATA;\n#900=IFCWALL("
                             "'0aaaaaaaaaaaaaaaaaaaaa',#888,"
                             "$,$,$,$,$,$,$);"))
    for texto in casos:
        assert _recusa(lambda t=texto: iv.importar_ifc(m, t)), texto[:60]
        assert m.ifc_importado == antes


def test_importacao_valida_registra_hash():
    m = _modelo()
    texto = iv.exportar_ifc(m)
    iv.importar_ifc(m, texto)
    assert m.ifc_importado["sha256_arquivo"] == hashlib.sha256(
        texto.encode("utf-8")).hexdigest()
    assert m.ifc_importado["total_entidades"] == 104


def test_arquivo_ifc_gerado_igual_exportacao():
    caminho = BASE / "modelo-anteprojeto.ifc"
    assert caminho.read_text(encoding="utf-8") == \
        iv.exportar_ifc(_modelo())


def test_indice_r47_31_folhas_hash_e_bloqueio():
    m = _modelo()
    idx = iv.indice_r47(m, _conteudos(m))
    assert idx["total_folhas"] == 31
    codigos = [f["folha"] for f in idx["folhas"]]
    assert codigos[-2:] == ["IFC-01", "IFC-02"]
    assert "ORC-02" in codigos
    for f in idx["folhas"]:
        assert f["estado"] == "anteprojeto"
        assert f["executivo"] == \
            "bloqueado_sem_assinatura_rt_art_rrt"
        assert f["revisao_pacote"] == "R47"
        svg = (BASE / f["arquivo"]).read_text(encoding="utf-8")
        assert f["sha256"] == hashlib.sha256(
            svg.encode("utf-8")).hexdigest()


def test_indice_csv_31_linhas():
    m = _modelo()
    linhas = list(csv.reader(io.StringIO(
        pr47.indice_csv(m, _conteudos(m)))))
    assert len(linhas) == 32
    assert linhas[-1][0] == "IFC-02"


def test_guids_normas_ausencias_proxy():
    mem = iv.memoria(_modelo())
    assert any("16739" in n for n in mem["normas_citadas"])
    assert any("terceiro" in a
               for a in mem["ausencias_declaradas"])
    assert mem["triangulos_modelo_leve"] == 220
    assert mem["triangulos_render"] == 16000
    assert mem["consolidado_r45"]["campos_rt_declarados"] == 0
    assert mem["consolidado_r45"]["campos_rt_total"] == 21
    assert mem["orcamento_r46"]["precificados"] == 0


def test_matriz_par_a_par_no_modelo():
    pares = iv.matriz_par_a_par(_modelo())
    assert len(pares) == 4
    assert all(p["no_modelo"] for p in pares)


def test_pranchas_ifc_selo_e_campo_vazio():
    folhas = pr47.pranchas_rodada47(_modelo())
    assert set(folhas) == {"IFC-01-exportacao-validacao.svg",
                           "IFC-02-viewer-arvore-espacial.svg"}
    for svg in folhas.values():
        assert "Rev. R47" in svg
        assert "anteprojeto" in svg.lower()
        assert "____" in svg
    assert "67/67" in folhas["IFC-01-exportacao-validacao.svg"] \
        or "67" in folhas["IFC-01-exportacao-validacao.svg"]


def test_memoria_md_json_gerados():
    md = (BASE / "memoria-ifc-viewer.md").read_text(
        encoding="utf-8")
    dados = json.loads((BASE / "memoria-ifc-viewer.json")
                       .read_text(encoding="utf-8"))
    assert "31 folhas" in md and "ausencia declarada" in md
    assert dados["indice_r47"]["total_folhas"] == 31
    assert dados["ifc_viewer"]["round_trip"]["faltando"] == []


def test_viewport_aba_modelo_aberto():
    html = (BASE / "index.html").read_text(encoding="utf-8")
    assert 'data-aba="modelo-aberto"' in html
    assert "Modelo aberto — exportação e leitura" in html
    assert "31 folhas" in html and "IFC-02" in html
    assert "67/67" in html
    for bastidor in ("SINAPI", "Cartografia", "Instagram"):
        assert bastidor not in html


def test_lavras_regua_e_selo():
    mem = iv.memoria(_modelo())
    assert "10x20" in mem["projeto_tipo"]
    assert "anteprojeto" in mem["selo"]
    assert "projetista" in mem["selo"]
