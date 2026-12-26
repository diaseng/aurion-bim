#!/usr/bin/env python3
"""Rodada 44: combinacoes e vaos RT declarados (7 acoes EST do
quadro geral R43 + coeficiente/vao so com RT declarado + indice
R44 das 22 folhas com hash) no mesmo federado um GUID; sem
declaracao ausencia, recusa sem clamp, EST-11/CAL-02 e viewport."""
import csv
import hashlib
import io
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

import calculo_combinacoes as cc  # noqa: E402
import pranchas_rodada44 as pr44  # noqa: E402

AUS = "ausencia_declarada"


def _modelo():
    return cc.modelo_caso_combinacoes()


def _conteudos(modelo):
    conteudos = dict(pr44.pranchas_rodada44(modelo))
    for _c, _d, arquivo, _p in cc.FOLHAS_R44:
        caminho = BASE / "pranchas" / arquivo
        if arquivo not in conteudos and caminho.exists():
            conteudos[arquivo] = caminho.read_text(
                encoding="utf-8")
    return conteudos


def test_acoes_7_demanda_do_quadro_r43():
    acoes = cc.acoes_do_modelo(_modelo())
    assert len(acoes) == 7
    assert acoes["momento_viga"]["demanda"] == 18.144
    assert acoes["normal_pilar"]["demanda"] == 24.08
    assert acoes["reacao_fundacao_p3"]["demanda"] == 93.322
    assert acoes["pressao_sapata"]["unidade"] == "kPa"


def test_sem_declaracao_ausencia_sem_veredito():
    m = _modelo()
    comb = cc.combinacoes_declaradas(m)
    assert all(a["estado"] == AUS
               for a in comb["acoes"].values())
    assert comb["soma_aritmetica_por_unidade"] == {}
    assert cc.vaos_declarados(m) == []
    assert cc.memoria(m)["declarado"] is False
    assert AUS in cc.memoria(m)["veredito"]


def test_exemplo_ficticio_conferido_a_mao():
    m = _modelo()
    ex = cc.memoria_exemplo_ficticio(m)
    assert [p["valor"] for p in ex["passos"]] == [
        22.68, 30.1, 0.1225, 0.7]
    assert ex["aplicado_ao_modelo"] is False
    assert cc.memoria(m)["declarado"] is False


def test_declaracao_combinada_e_soma_sem_veredito():
    m = _modelo()
    cc.declarar_combinacoes_rt(m, {
        "coeficientes": {"momento_viga": 1.25,
                         "momento_escada_p1": 1.25},
        "fonte": "declaracao de teste com fonte nomeada"})
    comb = cc.combinacoes_declaradas(m)
    viga = comb["acoes"]["momento_viga"]
    assert viga["estado"] == "declarado_rt"
    assert viga["demanda_combinada"] == 22.68
    assert viga["veredito"] == AUS
    # soma aritmetica por unidade: 22,68 + 1,25 x 10,915
    assert comb["soma_aritmetica_por_unidade"] == {
        "kN.m": 36.32375}
    # parcial vale: as demais seguem ausencia declarada
    assert comb["acoes"]["normal_pilar"]["estado"] == AUS


def test_vao_declarado_momento_reacao_a_mao():
    m = _modelo()
    cc.declarar_combinacoes_rt(m, {
        "vaos": [{"nome": "vao de teste", "vao_m": 4.0,
                  "carga_linear_kn_m": 3.0}],
        "fonte": "declaracao de teste com fonte nomeada"})
    vao = cc.vaos_declarados(m)[0]
    assert vao["momento_knm"] == 6.0  # 3 x 4^2 / 8
    assert vao["reacao_kn"] == 6.0  # 3 x 4 / 2
    assert "biapoiada" in vao["premissa"]
    assert vao["veredito"] == AUS


def test_recusa_sem_clamp_sem_alterar():
    m = _modelo()
    cc.declarar_combinacoes_rt(m, {
        "coeficientes": {"momento_viga": 1.25},
        "fonte": "declaracao de teste com fonte nomeada"})
    antes = json.loads(json.dumps(m.declaracao_combinacoes_rt))
    casos = [
        {"coeficientes": {"momento_viga": 1.25}},  # sem fonte
        {"fonte": "x"},  # sem coeficiente nem vao
        {"campo_inventado": 1.0, "fonte": "x"},
        {"coeficientes": {"acao_inventada": 1.0}, "fonte": "x"},
        {"coeficientes": {"momento_viga": 0}, "fonte": "x"},
        {"coeficientes": {"momento_viga": -1.0}, "fonte": "x"},
        {"coeficientes": {"momento_viga": "1.25"},
         "fonte": "x"},
        {"coeficientes": {"momento_viga": True}, "fonte": "x"},
        {"coeficientes": {"momento_viga": float("inf")},
         "fonte": "x"},
        {"vaos": [{"nome": "v", "vao_m": 0,
                   "carga_linear_kn_m": 1.0}], "fonte": "x"},
        {"vaos": [{"nome": "v", "vao_m": 1.0}], "fonte": "x"},
        {"vaos": [{"nome": "v", "vao_m": 1.0,
                   "carga_linear_kn_m": 1.0},
                  {"nome": "v", "vao_m": 2.0,
                   "carga_linear_kn_m": 1.0}], "fonte": "x"},
        "nao-objeto",
        {},
    ]
    for caso in casos:
        try:
            cc.declarar_combinacoes_rt(m, caso)
        except ValueError:
            pass
        else:
            raise AssertionError(f"aceitou invalido: {caso!r}")
        assert m.declaracao_combinacoes_rt == antes


def test_indice_r44_22_folhas_hash_e_bloqueio():
    m = _modelo()
    conteudos = _conteudos(m)
    idx = cc.indice_r44(m, conteudos)
    assert idx["total_folhas"] == 22
    codigos = [f["folha"] for f in idx["folhas"]]
    assert codigos[-2:] == ["EST-11", "CAL-02"]
    for folha in idx["folhas"]:
        assert folha["revisao_pacote"] == "R44"
        assert folha["estado"] == "anteprojeto"
        assert folha["executivo"] == \
            "bloqueado_sem_assinatura_rt_art_rrt"
        arquivo = folha["arquivo"].split("/", 1)[1]
        esperado = hashlib.sha256(
            conteudos[arquivo].encode("utf-8")).hexdigest()
        assert folha["sha256"] == esperado


def test_indice_csv_22_linhas():
    m = _modelo()
    texto = pr44.indice_csv(m, _conteudos(m))
    linhas = list(csv.DictReader(io.StringIO(texto)))
    assert len(linhas) == 22
    assert linhas[-1]["folha"] == "CAL-02"
    gravado = (BASE / "indice-combinacoes-rt.csv").read_text(
        encoding="utf-8")
    assert gravado == texto


def test_guids_normas_ausencias_proxy():
    m = _modelo()
    mem = cc.memoria(m)
    nomes = {i["nome"]: i["guid"] for i in m.instancias.values()}
    assert mem["guids"]["combinacoes-vaos-rt"] == \
        nomes["combinacoes-vaos-rt"]
    for base in cc.acoes_do_modelo(m).values():
        assert base["guid"] in set(nomes.values()) | \
            set(m.paredes)
    normas = " ".join(mem["normas_citadas"])
    for numero in ("8681", "6118", "6122", "6492"):
        assert numero in normas
    assert mem["triangulos_modelo_leve"] == 220
    assert mem["triangulos_render"] == 16000
    assert len(mem["ausencias_declaradas"]) == 8


def test_orcamento_sem_preco():
    orc = cc.vista_orcamento(_modelo())
    assert orc["acoes_declaradas"] == 0
    assert orc["acoes_total"] == 7
    assert orc["vaos_declarados"] == 0
    assert orc["preco"]["preco"] is None
    assert orc["preco"]["estado"] == AUS


def test_matriz_par_a_par_no_modelo():
    matriz = cc.matriz_par_a_par(_modelo())
    assert len(matriz) == 9
    assert all(p["no_modelo"] for p in matriz)


def test_pranchas_sem_e_com_declaracao():
    m = _modelo()
    folhas = pr44.pranchas_rodada44(m)
    assert set(folhas) == {
        "EST-11-combinacoes-vaos-rt.svg",
        "CAL-02-quadro-combinacoes-rt.svg"}
    for svg in folhas.values():
        assert "Rev. R44" in svg
        assert "Assinatura do RT / ART-RRT: ____" in svg
        assert "Anteprojeto" in svg
    assert "coeficiente ____ (RT)" in \
        folhas["EST-11-combinacoes-vaos-rt.svg"]
    assert "22.680" not in "".join(folhas.values())
    cc.declarar_combinacoes_rt(m, {
        "coeficientes": {"momento_viga": 1.25},
        "fonte": "declaracao de teste com fonte nomeada"})
    est = pr44.pranchas_rodada44(m)[
        "EST-11-combinacoes-vaos-rt.svg"]
    assert "22.680 kN.m (sem veredito)" in est


def test_memoria_md_json_gerados():
    md = (BASE / "memoria-combinacoes-rt.md").read_text(
        encoding="utf-8")
    assert "22 folhas" in md and "EST-11" in md
    assert "nao aplicado" in md
    dados = json.loads((BASE / "memoria-combinacoes-rt.json")
                       .read_text(encoding="utf-8"))
    assert dados["indice_r44"]["total_folhas"] == 22
    assert dados["exemplo_ficticio"]["aplicado_ao_modelo"] \
        is False


def test_viewport_aba_combinacoes_rt():
    html = (BASE / "index.html").read_text(encoding="utf-8")
    assert 'data-aba="combinacoes-rt"' in html
    assert "Combinações e vãos — RT declarado" in html
    assert "22 folhas" in html and "EST-11" in html
    assert "combinações e vãos do RT" in html
    assert "Minerva" in html
    for bastidor in ("Cartografia", "Instagram"):
        assert bastidor not in html


def test_lavras_regua_e_selo():
    m = _modelo()
    mem = cc.memoria(m)
    assert "10x20" in mem["projeto_tipo"]
    assert "projetista" in mem["selo"]
    assert "ART/RRT" in mem["veredito"]
