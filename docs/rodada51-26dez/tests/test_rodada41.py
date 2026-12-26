#!/usr/bin/env python3
"""Rodada 41: pranchas executivas-ready (fachadas derivadas dos
niveis + detalhes de dobra so com RT declarado + indice das 16
folhas com hash) no mesmo federado um GUID; sem declaracao
ausencia, recusa sem clamp, ARQ-01/EST-09 e viewport."""
import csv
import hashlib
import io
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

import pranchas_executivas as pe  # noqa: E402
import pranchas_rodada41 as pr41  # noqa: E402
from comum import guid  # noqa: E402

AUS = "ausencia_declarada"


def _modelo():
    return pe.modelo_caso_executivas()


def test_fachadas_derivadas_dos_niveis():
    f = pe.fachadas(_modelo())
    assert f["frontal"] == {"largura_m": 3.6, "altura_m": 2.8,
                            "area_m2": 10.08}
    assert f["lateral"]["area_m2"] == 6.72
    assert f["area_total_m2"] == 16.8
    assert f["guid_parede"] == guid("parede-cozinha")
    assert f["aberturas"] == AUS and f["revestimento"] == AUS


def test_mover_nivel_propaga_fachada_mesmo_guid():
    m = _modelo()
    antes = pe.fachadas(m)
    m.mover_nivel("cobertura", 3.0)
    depois = pe.fachadas(m)
    assert depois["guid_parede"] == antes["guid_parede"]
    assert depois["frontal"]["altura_m"] == 3.0
    assert depois["frontal"]["area_m2"] == 10.8


def test_sem_declaracao_dobra_ausencia_sem_veredito():
    mem = pe.memoria(_modelo())
    assert mem["declarado"] is False
    for d in mem["detalhes_dobra"].values():
        assert d["estado"] == AUS
    assert mem["veredito"].startswith(AUS)


def test_exemplo_ficticio_conferido_a_mao():
    m = _modelo()
    ex = pe.memoria_exemplo_ficticio(m)
    # a mao: 4,20 + 0,30 + 0,20 = 4,70
    assert ex["passos"][0]["valor"] == 4.20 + 0.30 + 0.20 == 4.70
    assert ex["aplicado_ao_modelo"] is False
    assert pe.memoria(m)["declarado"] is False


def test_declaracao_registrada_soma_sem_veredito():
    m = _modelo()
    pe.declarar_dobra_rt(m, pe.declaracao_exemplo_ficticia())
    d = pe.detalhes_dobra(m)["escada"]
    assert d["estado"] == "declarado_rt"
    assert d["comprimento_desenvolvido_m"] == 4.70
    assert d["veredito"] == AUS
    assert pe.detalhes_dobra(m)["rampa"]["estado"] == AUS


def test_recusa_sem_clamp_sem_alterar():
    m = _modelo()
    boa = pe.declaracao_exemplo_ficticia()
    pe.declarar_dobra_rt(m, boa)
    ruins = [
        {"escada": {**boa["escada"], "fonte": ""}},
        {"escada": {k: v for k, v in boa["escada"].items()
                    if k != "raio_interno_mm"}},
        {"escada": {**boa["escada"], "campo_x": 1}},
        {"escada": {**boa["escada"], "angulo_graus": 270}},
        {"escada": {**boa["escada"], "comprimento_reto_m": -1}},
        {"escada": {**boa["escada"], "raio_interno_mm": "40"}},
        {"telhado": boa["escada"]},
        "nao-objeto",
    ]
    for ruim in ruins:
        try:
            pe.declarar_dobra_rt(m, ruim)
            raise AssertionError(f"aceitou {ruim!r}")
        except ValueError:
            pass
        assert m.declaracao_dobra_rt == boa


def test_indice_16_folhas_hash_e_bloqueio_executivo():
    m = _modelo()
    conteudos = {}
    for _c, _d, arquivo, _p in pe.FOLHAS:
        caminho = BASE / "pranchas" / arquivo
        if caminho.exists():
            conteudos[arquivo] = caminho.read_text(encoding="utf-8")
    idx = pe.indice(m, conteudos)
    assert idx["total_folhas"] == 16
    codigos = [f["folha"] for f in idx["folhas"]]
    assert codigos[-2:] == ["ARQ-01", "EST-09"]
    for f in idx["folhas"]:
        assert f["estado"] == "anteprojeto"
        assert f["executivo"] == \
            "bloqueado_sem_assinatura_rt_art_rrt"
        assert f["pendencia_rt"]
        arquivo = f["arquivo"].split("/")[-1]
        esperado = hashlib.sha256(
            conteudos[arquivo].encode("utf-8")).hexdigest()
        assert f["sha256"] == esperado
    assert idx["manifesto_modelo"]["guid"] == m.guid


def test_indice_csv_16_linhas():
    m = _modelo()
    conteudos = pr41.pranchas_rodada41(m)
    linhas = list(csv.DictReader(io.StringIO(
        pr41.indice_csv(m, conteudos))))
    assert len(linhas) == 16
    assert linhas[-1]["folha"] == "EST-09"


def test_guids_normas_ausencias_proxy():
    mem = pe.memoria(_modelo())
    assert mem["guids"]["pranchas-executivas-rt"] == \
        guid("pranchas-executivas-rt")
    assert any("6492" in n for n in mem["normas_citadas"])
    assert any("ART/RRT" in a
               for a in mem["ausencias_declaradas"])
    assert mem["triangulos_modelo_leve"] == 200
    assert mem["triangulos_render"] == 14000


def test_orcamento_sem_preco():
    orc = pe.vista_orcamento(_modelo())
    assert orc["comprimento_desenvolvido_total_m"] is None
    assert orc["preco"]["preco"] is None
    assert orc["preco"]["estado"] == AUS


def test_matriz_par_a_par_no_modelo():
    pares = pe.matriz_par_a_par(_modelo())
    assert len(pares) == 6
    assert all(p["no_modelo"] for p in pares)


def test_pranchas_arq01_est09_sem_e_com_declaracao():
    m = _modelo()
    folhas = pr41.pranchas_rodada41(m)
    arq = folhas["ARQ-01-fachadas.svg"]
    est = folhas["EST-09-detalhes-dobra-rt.svg"]
    for svg in (arq, est):
        assert "Rev. R41" in svg and "1:20" in svg
        assert "Anteprojeto" in svg and "ART-RRT" in svg
        assert "4.70" not in svg  # exemplo ficticio fora da folha
    assert "10.08" in arq and "ausencia declarada" in arq
    assert "dobra ____" in est
    pe.declarar_dobra_rt(m, pe.declaracao_exemplo_ficticia())
    est2 = pr41.pranchas_rodada41(m)["EST-09-detalhes-dobra-rt.svg"]
    assert "4.70 m" in est2 and "sem veredito" in est2
    # tipo declarado pelo RT aparece como declarado, sem selo ficticio da folha-base
    assert "declarado: sim" in est2


def test_memoria_md_json_gerados():
    md = (BASE / "memoria-pranchas-executivas.md").read_text(
        encoding="utf-8")
    dados = json.loads((BASE / "memoria-pranchas-executivas.json")
                       .read_text(encoding="utf-8"))
    assert "16 folhas" in md and "ARQ-01" in md
    assert dados["indice"]["total_folhas"] == 16
    assert dados["exemplo_ficticio"]["aplicado_ao_modelo"] is False


def test_viewport_aba_executivas():
    html = (BASE / "index.html").read_text(encoding="utf-8")
    assert 'data-aba="pranchas-executivas"' in html
    assert "Pranchas executivas — fachadas e dobra" in html
    assert "16 folhas" in html and "ARQ-01" in html
    assert "EST-09" in html
    for bastidor in ("GUID", "SINAPI", "rodada", "Cartografia"):
        assert bastidor not in html
