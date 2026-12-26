#!/usr/bin/env python3
"""Rodada 45: calculo completo RT consolidado (limites de servico
declarados 9 itens + consolidado por disciplinas + indice R45 das
27 folhas com hash) no mesmo federado um GUID; sem declaracao
ausencia, recusa sem clamp, EST-12/HID-04/ELE-04/ARQ-02/CAL-03 e
viewport."""
import csv
import hashlib
import io
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

import calculo_completo as cx  # noqa: E402
import pranchas_rodada45 as pr45  # noqa: E402

AUS = "ausencia_declarada"


def _modelo():
    return cx.modelo_caso_completo()


def _conteudos(modelo):
    conteudos = dict(pr45.pranchas_rodada45(modelo))
    for _c, _d, arquivo, _p in cx.FOLHAS_R45:
        caminho = BASE / "pranchas" / arquivo
        if arquivo not in conteudos and caminho.exists():
            conteudos[arquivo] = caminho.read_text(
                encoding="utf-8")
    return conteudos


def test_demandas_9_itens_do_quadro_r43():
    demandas = cx.demandas_limite(_modelo())
    assert len(demandas) == 9
    assert demandas["limite_momento_viga_knm"]["demanda"] == 18.144
    assert demandas["limite_normal_pilar_kn"]["demanda"] == 24.08
    assert demandas["limite_reacao_fundacao_p3_kn"][
        "demanda"] == 93.322
    assert demandas["limite_pressao_residual_mca"][
        "demanda"] == 1.297
    assert demandas["limite_queda_tensao_v"]["unidade"] == "V"


def test_sem_declaracao_ausencia_sem_veredito():
    m = _modelo()
    limites = cx.limites_declarados(m)
    assert all(d["estado"] == AUS
               for d in limites["itens"].values())
    assert cx.memoria(m)["declarado"] is False
    assert AUS in cx.memoria(m)["veredito"]


def test_exemplo_ficticio_conferido_a_mao():
    m = _modelo()
    ex = cx.memoria_exemplo_ficticio(m)
    assert [p["valor"] for p in ex["passos"]] == [
        6.856, 5.92, 4.94]
    assert ex["aplicado_ao_modelo"] is False
    assert cx.memoria(m)["declarado"] is False


def test_limite_declarado_margem_sem_veredito_e_parcial():
    m = _modelo()
    cx.declarar_limites_rt(m, {
        "limites": {"limite_momento_viga_knm": 25.0,
                    "limite_queda_tensao_v": 6.0},
        "fonte": "declaracao de teste com fonte nomeada"})
    itens = cx.limites_declarados(m)["itens"]
    viga = itens["limite_momento_viga_knm"]
    assert viga["estado"] == "declarado_rt"
    assert viga["margem_aritmetica"] == 6.856
    assert viga["veredito"] == AUS
    # parcial vale: os demais seguem ausencia declarada
    assert itens["limite_normal_pilar_kn"]["estado"] == AUS


def test_consolidado_contagem_por_disciplina():
    cons = cx.consolidado_disciplinas(_modelo())
    d = cons["disciplinas"]
    assert d["Estrutural"]["linhas_demanda"] == 7
    assert d["Hidraulica"]["linhas_demanda"] == 4
    assert d["Eletrica"]["linhas_demanda"] == 3
    assert d["Arquitetura"]["linhas_demanda"] == 2
    # campos RT: comercial 5 + coeficientes 7 + limites 9
    assert cons["campos_rt_total"] == 21
    assert cons["campos_rt_declarados"] == 0
    assert cons["campos_rt_ausentes"] == 21
    assert "0/21" in cons["completude_contagem"]
    assert "nao conformidade" in cons["completude_contagem"]
    assert all(v["veredito"] == AUS for v in d.values())


def test_consolidado_sobe_com_declaracao():
    m = _modelo()
    cx.declarar_limites_rt(m, {
        "limites": {"limite_momento_viga_knm": 25.0},
        "fonte": "declaracao de teste com fonte nomeada"})
    cons = cx.consolidado_disciplinas(m)
    assert cons["campos_rt_declarados"] == 1
    assert cons["disciplinas"]["Estrutural"][
        "campos_rt_declarados"] == 1
    assert cons["disciplinas"]["Estrutural"][
        "campos_rt_total"] == 14


def test_recusa_sem_clamp_sem_alterar():
    m = _modelo()
    cx.declarar_limites_rt(m, {
        "limites": {"limite_momento_viga_knm": 25.0},
        "fonte": "declaracao de teste com fonte nomeada"})
    antes = json.loads(json.dumps(m.declaracao_limites_rt))
    casos = [
        {"limites": {"limite_momento_viga_knm": 25.0}},  # sem fonte
        {"fonte": "x"},  # sem limite
        {"limites": {}, "fonte": "x"},
        {"campo_inventado": 1.0, "fonte": "x"},
        {"limites": {"item_inventado": 1.0}, "fonte": "x"},
        {"limites": {"limite_momento_viga_knm": 0}, "fonte": "x"},
        {"limites": {"limite_momento_viga_knm": -1.0},
         "fonte": "x"},
        {"limites": {"limite_momento_viga_knm": "25"},
         "fonte": "x"},
        {"limites": {"limite_momento_viga_knm": True},
         "fonte": "x"},
        {"limites": {"limite_momento_viga_knm": float("inf")},
         "fonte": "x"},
        {"limites": [25.0], "fonte": "x"},
        {"limites": {"limite_momento_viga_knm": 25.0},
         "fonte": "  "},
        "nao-objeto",
        {},
    ]
    for caso in casos:
        try:
            cx.declarar_limites_rt(m, caso)
        except ValueError:
            pass
        else:
            raise AssertionError(f"aceitou invalido: {caso!r}")
        assert m.declaracao_limites_rt == antes


def test_indice_r45_27_folhas_hash_e_bloqueio():
    m = _modelo()
    conteudos = _conteudos(m)
    idx = cx.indice_r45(m, conteudos)
    assert idx["total_folhas"] == 27
    codigos = [f["folha"] for f in idx["folhas"]]
    assert codigos[-5:] == ["EST-12", "HID-04", "ELE-04",
                            "ARQ-02", "CAL-03"]
    for folha in idx["folhas"]:
        assert folha["revisao_pacote"] == "R45"
        assert folha["estado"] == "anteprojeto"
        assert folha["executivo"] == \
            "bloqueado_sem_assinatura_rt_art_rrt"
        arquivo = folha["arquivo"].split("/", 1)[1]
        esperado = hashlib.sha256(
            conteudos[arquivo].encode("utf-8")).hexdigest()
        assert folha["sha256"] == esperado


def test_indice_csv_27_linhas():
    m = _modelo()
    texto = pr45.indice_csv(m, _conteudos(m))
    linhas = list(csv.DictReader(io.StringIO(texto)))
    assert len(linhas) == 27
    assert linhas[-1]["folha"] == "CAL-03"
    gravado = (BASE / "indice-calculo-completo-rt.csv").read_text(
        encoding="utf-8")
    assert gravado == texto


def test_guids_normas_ausencias_proxy():
    m = _modelo()
    mem = cx.memoria(m)
    nomes = {i["nome"]: i["guid"] for i in m.instancias.values()}
    assert mem["guids"]["calculo-completo-rt"] == \
        nomes["calculo-completo-rt"]
    for base in cx.demandas_limite(m).values():
        assert base["guid"] in set(nomes.values()) | \
            set(m.paredes)
    normas = " ".join(mem["normas_citadas"])
    for numero in ("8681", "6118", "6122", "5626", "8160",
                   "5410", "6492"):
        assert numero in normas
    assert mem["triangulos_modelo_leve"] == 220
    assert mem["triangulos_render"] == 16000
    assert len(mem["ausencias_declaradas"]) == 7


def test_orcamento_sem_preco():
    orc = cx.vista_orcamento(_modelo())
    assert orc["campos_rt_declarados"] == 0
    assert orc["campos_rt_total"] == 21
    assert orc["preco"]["preco"] is None
    assert orc["preco"]["estado"] == AUS


def test_matriz_par_a_par_no_modelo():
    matriz = cx.matriz_par_a_par(_modelo())
    assert len(matriz) == 12
    assert all(p["no_modelo"] for p in matriz)


def test_pranchas_sem_e_com_declaracao():
    m = _modelo()
    folhas = pr45.pranchas_rodada45(m)
    assert set(folhas) == {
        "EST-12-limites-servico-rt.svg",
        "HID-04-calculo-completo-rt.svg",
        "ELE-04-calculo-completo-rt.svg",
        "ARQ-02-calculo-completo-rt.svg",
        "CAL-03-consolidado-completo-rt.svg"}
    for svg in folhas.values():
        assert "Rev. R45" in svg
        assert "Assinatura do RT / ART-RRT: ____" in svg
        assert "Anteprojeto" in svg
        assert "ausencia declarada" in svg
    assert "limite ____ (RT)" in \
        folhas["EST-12-limites-servico-rt.svg"]
    # exemplo ficticio nao entra nas folhas
    assert "6.856" not in "".join(folhas.values())
    cx.declarar_limites_rt(m, {
        "limites": {"limite_momento_viga_knm": 25.0},
        "fonte": "declaracao de teste com fonte nomeada"})
    est = pr45.pranchas_rodada45(m)[
        "EST-12-limites-servico-rt.svg"]
    assert "margem 6.856 kN.m (sem veredito)" in est


def test_memoria_md_json_gerados():
    md = (BASE / "memoria-calculo-completo-rt.md").read_text(
        encoding="utf-8")
    assert "27 folhas" in md and "CAL-03" in md
    assert "nao aplicado" in md
    dados = json.loads(
        (BASE / "memoria-calculo-completo-rt.json").read_text(
            encoding="utf-8"))
    assert dados["indice_r45"]["total_folhas"] == 27
    assert dados["exemplo_ficticio"]["aplicado_ao_modelo"] \
        is False


def test_viewport_aba_calculo_completo_rt():
    html = (BASE / "index.html").read_text(encoding="utf-8")
    assert 'data-aba="calculo-completo-rt"' in html
    assert "Cálculo completo RT — consolidado" in html
    assert "27 folhas" in html and "CAL-03" in html
    assert "consolidado completo das disciplinas" in html
    assert "Minerva" in html
    for bastidor in ("Cartografia", "Instagram"):
        assert bastidor not in html


def test_lavras_regua_e_selo():
    m = _modelo()
    mem = cx.memoria(m)
    assert "10x20" in mem["projeto_tipo"]
    assert "projetista" in mem["selo"]
    assert "ART/RRT" in mem["veredito"]
