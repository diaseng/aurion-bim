#!/usr/bin/env python3
"""Rodada 40: fundacao/solo so com RT declarado com fonte, no
mesmo federado um GUID; exemplo ficticio rotulado confere
q/razao/volumes, sem declaracao ausencia, recusa sem clamp,
prancha EST-08 e viewport."""
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

import fundacao_solo as fs  # noqa: E402
import pranchas_rodada40 as pr40  # noqa: E402
from comum import guid  # noqa: E402

AUS = "ausencia_declarada"


def _modelo():
    return fs.modelo_caso_fundacao_solo()


def test_demanda_do_mesmo_federado():
    dem = fs.demanda(_modelo())
    assert dem["reacao_total_kn"] == 93.322
    assert dem["guid"] == guid("sapata-cozinha")


def test_sem_declaracao_ausencia_sem_veredito():
    mem = fs.memoria(_modelo())
    r = mem["resultado"]
    assert mem["declarado"] is False
    assert r["estado"] == AUS and r["pressao_contato"] == AUS
    assert r["tensao_admissivel"] == AUS
    assert mem["passos"] == []
    assert mem["veredito"].startswith(AUS)


def test_exemplo_ficticio_conferido_a_mao():
    ex = fs.memoria_exemplo_ficticio(_modelo())
    r = ex["resultado"]
    # recomputacao independente
    area = 1.20 * 1.20
    q = 93.322 / area
    assert r["area_contato_m2"] == round(area, 4) == 1.44
    assert r["pressao_contato_kpa"] == round(q, 3) == 64.807
    assert r["razao_q_qadm"] == round(q / 150.0, 6) == 0.432046
    assert r["volume_concreto_m3"] == 0.576
    assert r["volume_escavacao_m3"] == 1.44
    assert r["estado"] == "declarado_rt_sem_veredito"
    assert r["recalque"] == AUS and r["puncao"] == AUS


def test_exemplo_nao_aplicado_ao_modelo():
    m = _modelo()
    fs.memoria_exemplo_ficticio(m)
    assert m.declaracao_fundacao_solo_rt == {}
    assert fs.memoria(m)["declarado"] is False


def test_declaracao_registrada_calcula_sem_veredito():
    m = _modelo()
    decl = {**fs.declaracao_exemplo_ficticia(),
            "fonte": "sondagem ficticia de teste"}
    mem = fs.declarar_rt(m, decl)
    assert mem["declarado"] is True
    assert mem["resultado"]["pressao_contato_kpa"] == 64.807
    assert "nao e veredito" in mem["resultado"]["aviso"]


def test_recusa_sem_clamp_sem_alterar():
    m = _modelo()
    boa = fs.declaracao_exemplo_ficticia()
    fs.declarar_rt(m, boa)
    ruins = [
        {**boa, "fonte": "  "},
        {k: v for k, v in boa.items()
         if k != "tensao_admissivel_kpa"},
        {**boa, "largura_m": 0},
        {**boa, "altura_m": -0.4},
        {**boa, "profundidade_assentamento_m": "1,00"},
        {**boa, "campo_inventado": 1},
        {**boa, "tipo": ""},
        "nao-objeto",
    ]
    for ruim in ruins:
        try:
            fs.declarar_rt(m, ruim)
            raise AssertionError(f"aceitou {ruim!r}")
        except ValueError as e:
            assert "sem clamp" in str(e)
    assert m.declaracao_fundacao_solo_rt == boa


def test_guids_normas_ausencias_proxy():
    m = _modelo()
    mem = fs.memoria(m)
    assert mem["guids"]["fundacao-solo-rt"] == \
        guid("fundacao-solo-rt")
    assert mem["guids"]["fundacao-solo-rt"] in m.instancias
    normas = " ".join(mem["normas_citadas"])
    for n in ("6122", "6484", "6118", "6120", "8681", "6492"):
        assert n in normas
    assert any("sondagem" in a
               for a in mem["ausencias_declaradas"])
    assert mem["triangulos_modelo_leve"] < \
        mem["triangulos_render"]


def test_orcamento_sem_preco():
    orc = fs.vista_orcamento_fundacao_solo(_modelo())
    assert orc["total"] == AUS and orc["bdi"] == AUS
    for item in orc["itens"]:
        assert item["quantidade"] == AUS
        assert item["preco"]["estado"] == AUS
        assert item["preco"]["preco"] is None


def test_matriz_par_a_par():
    mat = fs.matriz_par_a_par_fundacao_solo(_modelo())
    assert len(mat["pares"]) == 6
    assert all(p["guids_no_modelo"] for p in mat["pares"])


def test_prancha_est08_sem_e_com_declaracao():
    m = _modelo()
    svg = pr40.pranchas_rodada40(m)[
        "EST-08-fundacao-solo-rt-declarado.svg"]
    assert "EST-08" in svg and "Rev. R40" in svg
    assert "93.32" in svg and "ausencia declarada" in svg
    assert "sapata ficticia" not in svg
    fs.declarar_rt(m, {**fs.declaracao_exemplo_ficticia(),
                       "tipo": "sapata declarada de teste",
                       "fonte": "sondagem ficticia de teste"})
    svg2 = pr40.pranchas_rodada40(m)[
        "EST-08-fundacao-solo-rt-declarado.svg"]
    assert "64.81" in svg2 and "sem veredito" in svg2


def test_memoria_md_json():
    import tempfile
    tmp_path = Path(tempfile.mkdtemp())
    pr40.gerar(_modelo(), tmp_path)
    md = (tmp_path / "memoria-fundacao-solo.md").read_text(
        encoding="utf-8")
    assert "FICTICIO" in md and "64.8069" in md
    dados = json.loads((tmp_path / "memoria-fundacao-solo.json")
                       .read_text(encoding="utf-8"))
    assert dados["fundacao_solo"]["declarado"] is False
    assert dados["exemplo_ficticio"]["resultado"][
        "razao_q_qadm"] == 0.432046


def test_viewport_aba_fundacao_solo():
    html = (BASE / "index.html").read_text(encoding="utf-8")
    assert 'data-aba="fundacao-solo-rt"' in html
    assert "Fundação e solo — RT declarado" in html
    assert "93,32 kN" in html and "EST-08" in html
    assert "sapata e solo do RT" in html
