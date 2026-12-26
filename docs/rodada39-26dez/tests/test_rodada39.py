#!/usr/bin/env python3
"""Rodada 39: armadura/detalhamento so com RT declarado com
fonte, no mesmo federado um GUID; exemplo ficticio rotulado
confere As/massa, sem declaracao ausencia, recusa sem clamp,
prancha EST-07 e viewport."""
import json
import math
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

import armadura as arm  # noqa: E402
import carga_vertical as cg  # noqa: E402
import pranchas_rodada39 as pr39  # noqa: E402
from comum import guid  # noqa: E402

AUS = "ausencia_declarada"


def _modelo():
    return arm.modelo_caso_armadura()


def test_demandas_do_mesmo_federado():
    dem = arm.demandas(_modelo())
    assert dem["escada"]["momento_knm"] == 10.915
    assert dem["rampa"]["momento_knm"] == 10.547
    assert dem["fundacao"]["reacao_total_kn"] == 93.322
    assert dem["escada"]["guid"] == guid("escada-interna-casa")
    assert dem["rampa"]["guid"] == guid("rampa-acesso-casa")
    assert dem["fundacao"]["guid"] == guid("sapata-cozinha")


def test_sem_declaracao_quadro_ausencia_sem_veredito():
    mem = arm.memoria(_modelo())
    assert mem["elementos_declarados"] == []
    assert mem["elementos_ausencia_declarada"] == list(arm.ELEMENTOS)
    assert mem["passos"] == [] and mem["massa_total_kg"] == AUS
    assert [q["posicao"] for q in mem["quadro_barras"]] == \
        ["P1", "P2", "P3"]
    for r in mem["resultados"].values():
        assert r["estado"] == AUS and r["as_mm2"] == AUS
        assert r["bitola"] == AUS and r["massa_kg"] == AUS
    assert AUS in mem["veredito"]


def test_exemplo_ficticio_as_e_massa_conta_a_mao():
    ex = arm.memoria_exemplo_ficticio(_modelo())
    r = ex["resultados"]
    a_barra = math.pi * 10.0 ** 2 / 4
    assert r["escada"]["area_barra_mm2"] == round(a_barra, 3)
    assert r["escada"]["as_mm2"] == round(10 * a_barra, 3) == 785.398
    assert r["escada"]["as_cm2"] == 7.854
    assert r["escada"]["comprimento_total_m"] == 45.0
    assert r["escada"]["massa_kg"] == \
        round(10 * a_barra * 1e-6 * 4.50 * 7850, 3) == 27.744
    assert r["rampa"]["as_mm2"] == round(12 * a_barra, 3) == 942.478
    assert r["rampa"]["massa_kg"] == 29.594
    assert r["fundacao"]["as_mm2"] == round(8 * a_barra, 3) == 628.319
    assert r["fundacao"]["massa_kg"] == 7.892
    assert ex["massa_total_kg"] == 65.23
    for e in arm.ELEMENTOS:
        assert "ficticia" in r[e]["fonte"]
        assert r[e]["estado"] == "declarado_rt_sem_veredito"
        assert r[e]["as_requerido"] == AUS
        assert r[e]["ancoragem_emenda"] == AUS


def test_exemplo_taxa_geometrica_e_quadro():
    ex = arm.memoria_exemplo_ficticio(_modelo())
    r = ex["resultados"]
    assert r["escada"]["taxa_geometrica"] == \
        round(785.398 / (900 * 90), 6) == 0.009696
    assert r["rampa"]["taxa_geometrica"] == \
        round(942.478 / (1200 * 90), 6) == 0.008727
    assert r["fundacao"]["taxa_geometrica"] == AUS
    quadro = {q["posicao"]: q for q in ex["quadro_barras"]}
    assert quadro["P1"]["quantidade"] == 10
    assert quadro["P2"]["comprimento_total_m"] == 48.0
    assert quadro["P3"]["cobrimento_mm"] == 25.0
    assert quadro["P1"]["guid"] == guid("escada-interna-casa")


def test_exemplo_nao_aplicado_ao_modelo():
    m = _modelo()
    arm.memoria_exemplo_ficticio(m)
    assert m.declaracao_armadura_rt == {}
    assert arm.memoria(m)["elementos_declarados"] == []


def test_declaracao_parcial_e_sem_densidade():
    m = _modelo()
    decl = {"escada": {"quantidade_barras": 6, "bitola_mm": 8.0,
                       "comprimento_barra_m": 4.50,
                       "cobrimento_mm": 30.0,
                       "fonte": "fonte nomeada do RT (teste)"}}
    mem = arm.declarar_rt(m, decl)
    assert mem["elementos_declarados"] == ["escada"]
    assert mem["elementos_ausencia_declarada"] == \
        ["rampa", "fundacao"]
    r = mem["resultados"]["escada"]
    assert r["as_mm2"] == round(6 * math.pi * 64 / 4, 3)
    assert r["massa_kg"] == AUS  # sem densidade declarada
    assert mem["massa_total_kg"] == AUS


def test_recusa_sem_clamp_sem_alterar():
    m = _modelo()
    boa = arm.declaracao_exemplo_ficticia()
    arm.declarar_rt(m, boa)
    ruins = [
        {"escada": {**boa["escada"], "fonte": "  "}},
        {"escada": {k: v for k, v in boa["escada"].items()
                    if k != "bitola_mm"}},
        {"escada": {**boa["escada"], "quantidade_barras": 10.5}},
        {"escada": {**boa["escada"], "quantidade_barras": 0}},
        {"escada": {**boa["escada"], "bitola_mm": -10.0}},
        {"escada": {**boa["escada"], "bitola_mm": "10"}},
        {"escada": {**boa["escada"], "fyk_mpa": 500.0}},
        {"escada": {k: v for k, v in boa["escada"].items()
                    if k != "d_util_m"}},
        {"caibro": boa["escada"]},
        "nao-objeto",
    ]
    for ruim in ruins:
        try:
            arm.declarar_rt(m, ruim)
        except ValueError as e:
            assert "sem clamp" in str(e)
        else:
            raise AssertionError(f"aceitou declaracao ruim: {ruim}")
        assert m.declaracao_armadura_rt == boa


def test_propaga_demanda_com_declaracao_mesmo_guid():
    m = _modelo()
    arm.declarar_rt(m, arm.declaracao_exemplo_ficticia())
    antes = arm.memoria(m)["resultados"]["escada"]
    cg.mover_nivel_carga(m, "cobertura", 3.0)
    depois = arm.memoria(m)["resultados"]["escada"]
    assert depois["demanda"]["momento_knm"] == 14.019
    assert depois["demanda"]["momento_knm"] > \
        antes["demanda"]["momento_knm"]
    # armadura declarada nao muda sozinha: decisao do RT
    assert depois["as_mm2"] == antes["as_mm2"] == 785.398
    assert depois["guid"] == guid("escada-interna-casa") \
        in m.instancias


def test_guids_normas_ausencias_proxy():
    m = _modelo()
    mem = arm.memoria(m)
    assert mem["guids"]["armadura-detalhamento-rt"] in m.instancias
    normas = " ".join(mem["normas_citadas"])
    for n in ("6118", "7480", "6122", "6492"):
        assert n in normas
    aus = " ".join(mem["ausencias_declaradas"])
    for t in ("As requerido", "ancoragem", "estribos",
              "agressividade", "preco"):
        assert t in aus
    assert mem["triangulos_modelo_leve"] < \
        mem["triangulos_render"]
    matriz = arm.matriz_par_a_par_armadura(m)
    assert len(matriz["pares"]) == 6
    assert all(p["guids_no_modelo"] for p in matriz["pares"])


def test_orcamento_sem_preco():
    orc = arm.vista_orcamento_armadura(_modelo())
    assert orc["total"] == AUS and orc["bdi"] == AUS
    for item in orc["itens"]:
        assert item["quantidade"] == AUS
        assert item["preco"]["estado"] == AUS
        assert item["preco"]["preco"] is None


def test_prancha_est07_sem_e_com_declaracao():
    m = _modelo()
    svg = pr39.pranchas_rodada39(m)[
        "EST-07-armadura-rt-declarado.svg"]
    for t in ("EST-07", "Rev. R39", "P1", "P2", "P3",
              "ausencia declarada", "10.91", "93.32"):
        assert t in svg, t
    assert "785" not in svg  # exemplo ficticio fora da folha
    arm.declarar_rt(m, arm.declaracao_exemplo_ficticia())
    svg2 = pr39.pranchas_rodada39(m)[
        "EST-07-armadura-rt-declarado.svg"]
    assert "10 barras" in svg2 and "785.4 mm2" in svg2
    assert "65.23 kg" in svg2


def test_memoria_md_json_e_viewport():
    m = _modelo()
    md = pr39.memoria_markdown(m)
    assert "FICTICIO" in md and "785.398" in md
    assert "ausencia" in md.lower()
    dados = json.loads(json.dumps(
        {"armadura": arm.memoria(m),
         "exemplo_ficticio": arm.memoria_exemplo_ficticio(m)}))
    assert dados["exemplo_ficticio"]["massa_total_kg"] == 65.23
    html = (BASE / "index.html").read_text(encoding="utf-8")
    for t in ("Armadura e detalhamento — RT declarado",
              "EST-07", "P1 escada", "93,32 kN",
              "quadro P1-P3"):
        assert t in html, t
    for bastidor in ("GUID", "SINAPI", "Colab", "Cartografia"):
        assert bastidor not in html
