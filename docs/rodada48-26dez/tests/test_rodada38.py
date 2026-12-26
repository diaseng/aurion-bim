#!/usr/bin/env python3
"""Rodada 38: resistencia/secoes so com RT declarado com fonte,
no mesmo federado um GUID; exemplo ficticio rotulado confere a
aritmetica, sem declaracao ausencia, recusa sem clamp, prancha
EST-06 e viewport."""
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

import carga_vertical as cg  # noqa: E402
import pranchas_rodada38 as pr38  # noqa: E402
import resistencia_secoes as rs  # noqa: E402
from comum import guid  # noqa: E402

AUS = "ausencia_declarada"


def _modelo():
    return rs.modelo_caso_resistencia()


def test_demandas_do_mesmo_federado():
    dem = rs.demandas(_modelo())
    assert dem["caibro"]["momento_knm"] == 0.196
    assert dem["escada"]["momento_knm"] == 10.915
    assert dem["rampa"]["momento_knm"] == 10.547
    assert dem["diagonal"]["axial_kn"] == 4.227
    assert dem["fundacao"]["reacao_total_kn"] == 93.322
    assert dem["escada"]["guid"] == guid("escada-interna-casa")
    assert dem["fundacao"]["guid"] == guid("sapata-cozinha")


def test_sem_declaracao_tudo_ausencia_sem_veredito():
    mem = rs.memoria(_modelo())
    assert mem["elementos_declarados"] == []
    assert mem["elementos_ausencia_declarada"] == list(rs.ELEMENTOS)
    assert mem["passos"] == []
    for r in mem["resultados"].values():
        assert r["estado"] == AUS and r["utilizacao"] == AUS
    assert AUS in mem["veredito"]


def test_exemplo_ficticio_flexao_conta_a_mao():
    ex = rs.memoria_exemplo_ficticio(_modelo())["resultados"]
    # caibro 5x10 cm: W=0,05*0,10^2/6; sigma=0,196/W/1000
    w = 0.05 * 0.10 ** 2 / 6
    assert ex["caibro"]["modulo_resistente_m3"] == round(w, 8)
    assert ex["caibro"]["tensao_mpa"] == round(0.196 / w / 1000, 3) == 2.352
    assert ex["caibro"]["utilizacao"] == round(2.352 / 10.0, 3)
    assert ex["caibro"]["w_requerido_m3"] == round(0.196 / 10000, 8)
    # escada 90x12 cm, rampa 120x12 cm
    assert ex["escada"]["tensao_mpa"] == \
        round(10.915 / (0.90 * 0.12 ** 2 / 6) / 1000, 3) == 5.053
    assert ex["escada"]["utilizacao"] == round(5.053 / 12.0, 3) == 0.421
    assert ex["rampa"]["tensao_mpa"] == \
        round(10.547 / (1.20 * 0.12 ** 2 / 6) / 1000, 3) == 3.662
    assert ex["rampa"]["utilizacao"] == round(3.662 / 12.0, 3) == 0.305
    for e in ("caibro", "escada", "rampa"):
        assert "ficticia" in ex[e]["fonte"]
        assert ex[e]["estado"] == "dentro_do_limite_rt"


def test_exemplo_ficticio_flecha_diagonal_solo():
    ex = rs.memoria_exemplo_ficticio(_modelo())["resultados"]
    i_esc = 0.90 * 0.12 ** 3 / 12
    assert ex["escada"]["flecha_mm"] == round(
        5 * 4.95 * 4.20 ** 4 / (384 * 25000 * 1000 * i_esc) * 1000, 3)
    assert ex["escada"]["flecha_mm"] == 6.19
    i_ram = 1.20 * 0.12 ** 3 / 12
    assert ex["rampa"]["flecha_mm"] == round(
        5 * 6.0 * 3.75 ** 4 / (384 * 25000 * 1000 * i_ram) * 1000, 3)
    assert ex["diagonal"]["tensao_mpa"] == \
        round(4.227 / (0.05 * 0.10) / 1000, 3) == 0.845
    assert ex["diagonal"]["flambagem"] == AUS
    assert ex["fundacao"]["pressao_media_kpa"] == \
        round(93.322 / 2.56, 3) == 36.454
    assert ex["fundacao"]["utilizacao"] == round(36.454 / 100.0, 3)
    assert ex["fundacao"]["a_requerida_m2"] == round(93.322 / 100.0, 4)
    assert ex["fundacao"]["distribuicao_entre_sapatas"] == AUS


def test_exemplo_nao_aplicado_ao_modelo():
    m = _modelo()
    rs.memoria_exemplo_ficticio(m)
    assert m.declaracao_rt == {}
    assert rs.memoria(m)["elementos_declarados"] == []


def test_declaracao_parcial_e_fora_do_limite_rt():
    m = _modelo()
    decl = {"escada": {"b_m": 0.90, "h_m": 0.12,
                       "sigma_adm_mpa": 4.0,
                       "fonte": "campo do RT (ficticio no teste)"}}
    mem = rs.declarar_rt(m, decl)
    assert mem["elementos_declarados"] == ["escada"]
    assert mem["resultados"]["escada"]["estado"] == \
        "fora_do_limite_rt"
    assert mem["resultados"]["escada"]["flecha_mm"] == AUS  # sem E
    assert mem["resultados"]["caibro"]["estado"] == AUS
    assert "RT" in mem["resultados"]["escada"]["fonte"]
    assert AUS in mem["veredito"]  # veredito segue do RT


def test_recusa_sem_clamp_sem_alterar():
    m = _modelo()
    boa = {"escada": {"b_m": 0.90, "h_m": 0.12,
                      "sigma_adm_mpa": 12.0, "fonte": "RT teste"}}
    rs.declarar_rt(m, boa)
    ruins = [
        {"escada": {"b_m": 0, "h_m": 0.12, "sigma_adm_mpa": 12.0,
                    "fonte": "x"}},
        {"escada": {"b_m": "0,90", "h_m": 0.12,
                    "sigma_adm_mpa": 12.0, "fonte": "x"}},
        {"escada": {"b_m": True, "h_m": 0.12,
                    "sigma_adm_mpa": 12.0, "fonte": "x"}},
        {"escada": {"b_m": 0.90, "h_m": 0.12,
                    "sigma_adm_mpa": 12.0}},  # sem fonte
        {"escada": {"b_m": 0.90, "h_m": 0.12,
                    "sigma_adm_mpa": 12.0, "fonte": "  "}},
        {"escada": {"b_m": 0.90, "sigma_adm_mpa": 12.0,
                    "fonte": "x"}},  # incompleta
        {"pilar": {"b_m": 0.2, "h_m": 0.2, "sigma_adm_mpa": 12.0,
                   "fonte": "x"}},  # elemento fora do escopo
        {"escada": {"b_m": 0.90, "h_m": 0.12, "sigma_adm_mpa": 12.0,
                    "fonte": "x", "armadura": 2.0}},  # campo fora
        {"fundacao": {"area_apoio_total_m2": -1,
                      "sigma_adm_solo_kpa": 100.0, "fonte": "x"}},
    ]
    for decl in ruins:
        try:
            rs.declarar_rt(m, decl)
            raise AssertionError(decl)
        except ValueError:
            pass
    assert m.declaracao_rt == boa


def test_propaga_demanda_com_declaracao_mesmo_guid():
    m = _modelo()
    rs.declarar_rt(m, rs.declaracao_exemplo_ficticia())
    antes = rs.memoria(m)["resultados"]["escada"]["tensao_mpa"]
    cg.mover_nivel_carga(m, "cobertura", 3.0)
    depois = rs.memoria(m)["resultados"]["escada"]
    # 17 degraus: M = 4,95*4,76^2/8 = 14,022 kN.m
    assert depois["demanda"]["momento_knm"] == \
        round(4.95 * 4.76 ** 2 / 8, 3)
    assert depois["tensao_mpa"] > antes
    assert depois["guid"] == guid("escada-interna-casa") in m.instancias


def test_guids_normas_ausencias_proxy():
    m = _modelo()
    mem = rs.memoria(m)
    for nome in ("telhado-cozinha", "escada-interna-casa",
                 "rampa-acesso-casa", "verificacao-secoes-rt",
                 "sapata-cozinha"):
        assert mem["guids"][nome] == guid(nome)
    texto = " ".join(mem["normas_citadas"])
    for n in ("6118", "7190", "8800", "6122", "6492"):
        assert n in texto
    assert any("armadura" in a for a in mem["ausencias_declaradas"])
    assert any("flambagem" in a for a in mem["ausencias_declaradas"])
    assert mem["triangulos_modelo_leve"] < mem["triangulos_render"]
    assert all(p["guids_no_modelo"]
               for p in rs.matriz_par_a_par_secoes(m)["pares"])
    assert len(rs.matriz_par_a_par_secoes(m)["pares"]) == 6


def test_orcamento_sem_preco():
    v = rs.vista_orcamento_secoes(_modelo())
    assert v["total"] == AUS and v["bdi"] == AUS
    for item in v["itens"]:
        assert item["preco"]["preco"] is None
        assert item["quantidade"] == AUS  # sem declaracao do RT


def test_prancha_est06_sem_e_com_declaracao():
    m = _modelo()
    svg = pr38.pranchas_rodada38(m)["EST-06-secoes-rt-declarado.svg"]
    assert "EST-06" in svg and "Rev. R38" in svg
    assert guid("escada-interna-casa") in svg
    assert guid("verificacao-secoes-rt") in svg
    assert "ausencia declarada" in svg and "____" in svg
    assert "Assinatura do RT / ART-RRT: ___" in svg
    assert "Anteprojeto" in svg
    rs.declarar_rt(m, {"escada": {
        "b_m": 0.90, "h_m": 0.12, "sigma_adm_mpa": 12.0,
        "fonte": "campo do RT (ficticio no teste)"}})
    svg2 = pr38.pranchas_rodada38(m)["EST-06-secoes-rt-declarado.svg"]
    assert "secao declarada 0.90 x 0.12" in svg2
    assert "utilizacao 0.421" in svg2


def test_memoria_md_json_e_viewport():
    m = _modelo()
    md = pr38.memoria_markdown(m)
    assert "Exemplo ficticio" in md and "ausencia" in md.lower()
    dados = json.loads(json.dumps(rs.memoria(m)))
    assert dados["elementos_declarados"] == []
    html = (BASE / "index.html").read_text(encoding="utf-8")
    assert 'data-aba="resistencia-secoes"' in html
    assert "Resistência e seções — RT declarado" in html
    assert "EST-06" in html and "93,32 kN" in html
    for bastidor in ("Colab", "Cartografia", "Instagram"):
        assert bastidor not in html
