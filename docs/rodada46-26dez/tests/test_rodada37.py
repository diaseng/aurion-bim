#!/usr/bin/env python3
"""Rodada 37: cobertura/escada/rampa no caminho de carga vertical
do mesmo federado um GUID; contas a mao, propagacao nivel/edicao,
recusa sem clamp, prancha EST-05 e viewport."""
import json
import math
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

import carga_vertical as cg  # noqa: E402
import cobertura  # noqa: E402
import contraventamento as cv  # noqa: E402
import escada  # noqa: E402
import pranchas_rodada37 as pr37  # noqa: E402
import rampa  # noqa: E402
from comum import guid  # noqa: E402

AUS = "ausencia_declarada"


def _modelo():
    return cg.modelo_caso_carga()


def test_cobertura_conta_a_mao():
    r = cg.memoria(_modelo())["resultados"]["cobertura"]
    assert r["area_projecao_m2"] == round(4.6 * 3.4, 3) == 15.64
    assert r["carga_total_kn"] == round((0.80 + 0.50) * 15.64, 3) == 20.332
    assert r["reacao_por_linha_kn"] == round(20.332 / 2, 3) == 10.166
    assert r["carga_linear_apoio_kn_m"] == round(10.166 / 4.6, 3) == 2.21
    assert r["caibros_por_agua"] == math.ceil(4.6 / 0.50) + 1 == 11
    assert r["carga_por_caibro_kn"] == round(10.166 / 11, 3) == 0.924
    w = (10.166 / 11) / 1.70
    assert r["momento_caibro_knm"] == round(w * 1.70 ** 2 / 8, 3) == 0.196


def test_escada_conta_a_mao():
    r = cg.memoria(_modelo())["resultados"]["escada"]
    assert r["area_projecao_m2"] == 3.78 and r["degraus"] == 15
    assert r["carga_total_kn"] == round((3.00 + 2.50) * 3.78, 3) == 20.79
    assert r["carga_linear_kn_m"] == round(20.79 / 4.20, 3) == 4.95
    assert r["reacao_apoio_kn"] == round(4.95 * 4.20 / 2, 3) == 10.395
    assert r["momento_maximo_knm"] == round(4.95 * 4.20 ** 2 / 8, 3) == 10.915
    assert r["carga_por_degrau_kn"] == round(20.79 / 15, 3) == 1.386


def test_rampa_conta_a_mao():
    r = cg.memoria(_modelo())["resultados"]["rampa"]
    assert r["area_lances_m2"] == 7.50 * 1.20 == 9.0
    assert r["area_patamar_m2"] == 1.20 * 1.20 == 1.44
    assert r["carga_total_kn"] == round((2.00 + 3.00) * 10.44, 3) == 52.2
    assert r["carga_linear_lance_kn_m"] == 5.00 * 1.20 == 6.0
    assert r["vao_lance_m"] == 3.75
    assert r["reacao_apoio_lance_kn"] == round(6.0 * 3.75 / 2, 3) == 11.25
    assert r["momento_lance_knm"] == round(6.0 * 3.75 ** 2 / 8, 3) == 10.547
    assert r["momento_patamar_knm"] == round(6.0 * 1.20 ** 2 / 8, 3) == 1.08


def test_total_fundacao_e_conferencia():
    r = cg.memoria(_modelo())["resultados"]
    assert r["total_fundacao_kn"] == round(20.332 + 20.79 + 52.2, 3) == 93.322
    assert r["conferencia_soma_reacoes_kn"] == r["total_fundacao_kn"]
    assert r["solo_sapata"] == AUS


def test_sem_limite_sem_veredito_e_com_limite_rt():
    m = cg.memoria(_modelo())
    for c in m["comparacoes_rt"].values():
        assert c["limite"] == AUS and c["estado"] == AUS
    for parte in ("cobertura", "escada", "rampa"):
        assert m["resultados"][parte]["resistencia_secao"] == AUS
    assert AUS in m["veredito"]
    com = cg.memoria(_modelo(), {"momento_escada_max_knm": 12.0,
                                 "total_fundacao_max_kn": 90.0})
    assert com["comparacoes_rt"]["momento_escada"]["estado"] == \
        "dentro_do_limite_rt"
    assert com["comparacoes_rt"]["total_fundacao"]["estado"] == \
        "fora_do_limite_rt"
    assert "RT" in com["comparacoes_rt"]["momento_escada"]["fonte"]


def test_guids_e_rodadas_anteriores_intactas():
    m = _modelo()
    mem = cg.memoria(m)
    for nome in ("telhado-cozinha", "escada-interna-casa",
                 "rampa-acesso-casa", "caminho-carga-vertical",
                 "sapata-cozinha", "parede-cozinha"):
        assert mem["guids"][nome] == guid(nome)
    assert cv.memoria(m)["resultados"]["axial_diagonal_kn"] == 4.227
    assert all(p["guids_no_modelo"]
               for p in cg.matriz_par_a_par_carga(m)["pares"])
    assert len(cg.matriz_par_a_par_carga(m)["pares"]) == 6


def test_editar_premissa_recalcula_mesmo_guid():
    m = _modelo()
    antes = guid("caminho-carga-vertical")
    r = cg.editar_premissa(m, q_escada_kn_m2=3.50)["resultados"]
    assert r["escada"]["carga_total_kn"] == round(6.50 * 3.78, 3)
    assert guid("caminho-carga-vertical") == antes in m.instancias


def test_recusa_sem_clamp_sem_alterar():
    m = _modelo()
    for kw in ({"g_cobertura_kn_m2": 0}, {"q_rampa_kn_m2": -1},
               {"espacamento_caibro_m": "0,50"},
               {"g_escada_kn_m2": True}, {"desconhecida": 1}):
        try:
            cg.editar_premissa(m, **kw)
            raise AssertionError(kw)
        except ValueError:
            pass
    assert m.carga_premissas == cg.PREMISSAS_CASO


def test_mover_nivel_propaga_escada_e_total():
    m = _modelo()
    r = cg.mover_nivel_carga(m, "cobertura", 3.0)["carga"]
    # desnivel 3,00: 18 espelhos, 17 degraus, projecao 4,76 m
    assert r["escada"]["degraus"] == 17
    assert r["escada"]["carga_total_kn"] == round(5.50 * 4.284, 3)
    assert r["total_fundacao_kn"] == round(20.332 + 23.562 + 52.2, 3)
    assert guid("escada-interna-casa") in m.instancias


def test_editar_geometria_propaga_solicitacao():
    m = _modelo()
    escada.editar_escada(m, pisada_m=0.30)
    r = cg.memoria(m)["resultados"]["escada"]
    assert r["vao_horizontal_m"] == 4.50
    assert r["carga_total_kn"] == round(5.50 * 4.50 * 0.90, 3)
    rampa.editar_rampa(m, inclinacao=0.10)
    rr = cg.memoria(m)["resultados"]["rampa"]
    assert rr["area_lances_m2"] == round(6.00 * 1.20, 3)
    cobertura.editar_telhado(m, inclinacao_pct=40.0)
    rc = cg.memoria(m)["resultados"]["cobertura"]
    assert rc["area_inclinada_m2"] > 16.329
    assert rc["carga_total_kn"] == 20.332  # carga sobre a projecao


def test_normas_ausencias_proxy_render():
    m = cg.memoria(_modelo())
    texto = " ".join(m["normas_citadas"])
    for n in ("6120", "8681", "6118", "9050", "6492"):
        assert n in texto
    assert any("sapata" in a for a in m["ausencias_declaradas"])
    assert any("armadura" in a for a in m["ausencias_declaradas"])
    r = m["resultados"]
    assert r["triangulos_modelo_leve"] < r["triangulos_render"]


def test_orcamento_quantidades_sem_preco():
    v = cg.vista_orcamento_carga(_modelo())
    assert v["total"] == AUS and v["bdi"] == AUS
    for item in v["itens"]:
        assert item["preco"]["preco"] is None
        assert item["preco"]["estado"] == AUS
    assert any(i["quantidade"] == 22 for i in v["itens"])


def test_prancha_est05_mesmo_guid_selo_rt():
    m = _modelo()
    svg = pr37.pranchas_rodada37(m)[
        "EST-05-carga-cobertura-escada-rampa.svg"]
    assert "EST-05" in svg and "Rev. R37" in svg
    assert guid("telhado-cozinha") in svg
    assert guid("escada-interna-casa") in svg
    assert guid("rampa-acesso-casa") in svg
    assert "93.32" in svg and "ausencia declarada" in svg
    assert "Assinatura do RT / ART-RRT: ___" in svg
    assert "Anteprojeto" in svg


def test_memoria_md_json_e_viewport():
    m = _modelo()
    md = pr37.memoria_markdown(m)
    assert "93.322" in md and "ausencia" in md.lower()
    dados = json.loads(json.dumps(cg.memoria(m)))
    assert dados["resultados"]["total_fundacao_kn"] == 93.322
    html = (BASE / "index.html").read_text(encoding="utf-8")
    assert 'data-aba="carga-vertical"' in html
    assert "Carga vertical — cobertura, escada e rampa" in html
    assert "93,32 kN" in html
    for bastidor in ("Colab", "Cartografia", "Instagram"):
        assert bastidor not in html
