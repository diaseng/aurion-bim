#!/usr/bin/env python3
"""Rodada 42: calculo RT consolidado (quadro demanda x declaracao
+ ancoragem/estribos so com RT declarado + indice R42 das 17
folhas com hash) no mesmo federado um GUID; sem declaracao
ausencia, recusa sem clamp, EST-10 e viewport."""
import csv
import hashlib
import io
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

import calculo_rt as cr  # noqa: E402
import pranchas_rodada42 as pr42  # noqa: E402

AUS = "ausencia_declarada"


def _modelo():
    return cr.modelo_caso_calculo_rt()


def test_quadro_demanda_do_modelo_sem_espelho():
    q = cr.quadro_demanda(_modelo())
    assert q["escada"]["momento_knm"] == 10.915
    assert q["rampa"]["momento_knm"] == 10.547
    assert q["fundacao"]["reacao_total_kn"] == 93.322
    assert q["fachada_frontal_m2"] == 10.08
    assert q["fachada_total_m2"] == 16.8


def test_sem_declaracao_ausencia_sem_veredito():
    m = _modelo()
    det = cr.ancoragem_estribos(m)
    assert all(d["estado"] == AUS for d in det.values())
    assert cr.memoria(m)["declarado"] is False
    assert AUS in cr.memoria(m)["veredito"]


def test_exemplo_ficticio_conferido_a_mao():
    m = _modelo()
    ex = cr.memoria_exemplo_ficticio(m)
    assert ex["aplicado_ao_modelo"] is False
    valores = [p["valor"] for p in ex["passos"]]
    # 10 x 0,40 = 4,00; teto(4,20/0,15)+1 = 29; 29 x 0,80 = 23,20
    assert valores == [4.0, 29, 23.2]
    assert cr.memoria(m)["declarado"] is False


def test_declaracao_registrada_soma_sem_veredito():
    m = _modelo()
    cr.declarar_ancoragem_estribos_rt(
        m, cr.declaracao_exemplo_ficticia())
    det = cr.ancoragem_estribos(m)["escada"]
    assert det["estado"] == "declarado_rt"
    assert det["ancoragem_total_m"] == 4.0
    assert det["quantidade_estribos"] == 29
    assert det["comprimento_estribos_m"] == 23.2
    assert det["veredito"] == AUS
    # declaracao parcial vale: rampa/fundacao seguem ausencia
    assert cr.ancoragem_estribos(m)["rampa"]["estado"] == AUS


def test_recusa_sem_clamp_sem_alterar():
    m = _modelo()
    boa = cr.declaracao_exemplo_ficticia()
    cr.declarar_ancoragem_estribos_rt(m, boa)
    casos = []
    sem_fonte = json.loads(json.dumps(boa))
    sem_fonte["escada"]["fonte"] = ""
    casos.append(sem_fonte)
    incompleta = json.loads(json.dumps(boa))
    del incompleta["escada"]["perimetro_estribo_m"]
    casos.append(incompleta)
    fora = json.loads(json.dumps(boa))
    fora["escada"]["coeficiente"] = 1.4
    casos.append(fora)
    nao_positivo = json.loads(json.dumps(boa))
    nao_positivo["escada"]["comprimento_ancoragem_m"] = 0
    casos.append(nao_positivo)
    nao_numerico = json.loads(json.dumps(boa))
    nao_numerico["escada"]["espacamento_estribo_m"] = "15cm"
    casos.append(nao_numerico)
    qtd_frac = json.loads(json.dumps(boa))
    qtd_frac["escada"]["quantidade_barras"] = 10.5
    casos.append(qtd_frac)
    esp_maior = json.loads(json.dumps(boa))
    esp_maior["escada"]["espacamento_estribo_m"] = 9.99
    casos.append(esp_maior)
    casos.append({"telhado": boa["escada"]})
    for caso in casos:
        try:
            cr.declarar_ancoragem_estribos_rt(m, caso)
        except ValueError:
            pass
        else:
            raise AssertionError(f"aceitou invalido: {caso}")
        assert m.declaracao_ancoragem_estribos_rt == boa


def test_indice_r42_17_folhas_hash_e_bloqueio():
    m = _modelo()
    conteudos = {}
    for _c, _d, arquivo, _p in cr.FOLHAS_R42:
        conteudos[arquivo] = (BASE / "pranchas" / arquivo).read_text(
            encoding="utf-8")
    idx = cr.indice_r42(m, conteudos)
    assert idx["total_folhas"] == 17
    assert idx["folhas"][-1]["folha"] == "EST-10"
    for folha in idx["folhas"]:
        assert folha["revisao_pacote"] == "R42"
        assert folha["estado"] == "anteprojeto"
        assert folha["executivo"] == \
            "bloqueado_sem_assinatura_rt_art_rrt"
        nome = folha["arquivo"].split("/")[-1]
        assert folha["sha256"] == hashlib.sha256(
            conteudos[nome].encode("utf-8")).hexdigest()


def test_indice_csv_17_linhas():
    texto = (BASE / "indice-calculo-rt.csv").read_text(
        encoding="utf-8")
    linhas = list(csv.DictReader(io.StringIO(texto)))
    assert len(linhas) == 17
    assert linhas[-1]["folha"] == "EST-10"
    assert all(len(l["sha256"]) == 64 for l in linhas)


def test_guids_normas_ausencias_proxy():
    mem = cr.memoria(_modelo())
    assert len(set(mem["guids"].values())) == 4
    assert any("6118" in n for n in mem["normas_citadas"])
    assert any("ancoragem" in a
               for a in mem["ausencias_declaradas"])
    assert mem["triangulos_modelo_leve"] == 220
    assert mem["triangulos_render"] == 16000


def test_orcamento_sem_preco():
    m = _modelo()
    orc = cr.vista_orcamento(m)
    assert orc["ancoragem_total_m"] is None
    assert orc["preco"]["preco"] is None
    assert orc["preco"]["estado"] == AUS
    cr.declarar_ancoragem_estribos_rt(
        m, cr.declaracao_exemplo_ficticia())
    orc = cr.vista_orcamento(m)
    assert orc["ancoragem_total_m"] == 4.0
    assert orc["comprimento_estribos_total_m"] == 23.2
    assert orc["preco"]["preco"] is None


def test_matriz_par_a_par_no_modelo():
    pares = cr.matriz_par_a_par(_modelo())
    assert len(pares) == 6
    assert all(p["no_modelo"] for p in pares)


def test_prancha_est10_sem_e_com_declaracao():
    m = _modelo()
    svg = pr42.pranchas_rodada42(m)["EST-10-calculo-rt.svg"]
    assert "EST-10" in svg and "Rev. R42" in svg
    assert "93.322" in svg and "ausencia declarada" in svg
    assert "ancoragem ____" in svg
    cr.declarar_ancoragem_estribos_rt(
        m, cr.declaracao_exemplo_ficticia())
    svg = pr42.pranchas_rodada42(m)["EST-10-calculo-rt.svg"]
    assert "29 estribos" in svg and "sem veredito" in svg


def test_memoria_md_json_gerados():
    md = (BASE / "memoria-calculo-rt.md").read_text(
        encoding="utf-8")
    dados = json.loads((BASE / "memoria-calculo-rt.json").read_text(
        encoding="utf-8"))
    assert "17 folhas" in md and "EST-10" in md
    assert dados["indice_r42"]["total_folhas"] == 17
    assert dados["exemplo_ficticio"]["aplicado_ao_modelo"] is False
    assert dados["calculo_rt"]["quadro_demanda"]["fundacao"][
        "reacao_total_kn"] == 93.322


def test_viewport_aba_calculo_rt():
    html = (BASE / "index.html").read_text(encoding="utf-8")
    assert 'data-aba="calculo-rt"' in html
    assert "Cálculo RT — demanda e ancoragem" in html
    assert "17 folhas" in html and "EST-10" in html
    for bastidor in ("GUID", "SINAPI", "rodada", "Cartografia"):
        assert bastidor not in html


def test_lavras_regua_e_selo():
    mem = cr.memoria(_modelo())
    assert "10x20" in mem["projeto_tipo"]
    assert "projetista" in mem["selo"]
    assert "ART/RRT" in mem["selo"]
