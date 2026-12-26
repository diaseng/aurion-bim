#!/usr/bin/env python3
"""Rodada 43: calculo completo RT por disciplinas (quadro geral
EST/HID/ELE/ARQ 16 linhas + comercial/real so com RT declarado +
indice R43 das 20 folhas com hash) no mesmo federado um GUID; sem
declaracao ausencia, recusa sem clamp, CAL-01/HID-03/ELE-03 e
viewport."""
import csv
import hashlib
import io
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

import calculo_disciplinas as cd  # noqa: E402
import pranchas_rodada43 as pr43  # noqa: E402

AUS = "ausencia_declarada"


def _modelo():
    return cd.modelo_caso_disciplinas()


def _conteudos(modelo):
    conteudos = dict(pr43.pranchas_rodada43(modelo))
    for _c, _d, arquivo, _p in cd.FOLHAS_R43:
        caminho = BASE / "pranchas" / arquivo
        if arquivo not in conteudos and caminho.exists():
            conteudos[arquivo] = caminho.read_text(
                encoding="utf-8")
    return conteudos


def test_quadro_16_linhas_4_disciplinas_sem_espelho():
    q = cd.quadro_disciplinas(_modelo())
    assert q["total_linhas"] == 16
    assert q["disciplinas"] == ["Arquitetura", "Eletrica",
                                "Estrutural", "Hidraulica"]
    valores = {(l["disciplina"], l["item"]): l["valor"]
               for l in q["linhas"]}
    assert valores[("Estrutural", "momento da viga")] == 18.144
    assert valores[("Estrutural",
                    "P3 fundacao, reacao total")] == 93.322
    assert valores[("Hidraulica",
                    "diametro requerido do ramal")] == 17.84
    assert valores[("Hidraulica",
                    "volume requerido do reservatorio")] == 1200.0
    assert valores[("Eletrica",
                    "corrente de projeto da tomada")] == 16.577
    assert valores[("Eletrica",
                    "secao requerida do circuito")] == 2.763
    assert valores[("Arquitetura",
                    "fachadas, area total")] == 16.8


def test_sem_declaracao_ausencia_sem_veredito():
    m = _modelo()
    det = cd.comercial_declarado(m)
    assert len(det) == 5
    assert all(d["estado"] == AUS for d in det.values())
    assert cd.memoria(m)["declarado"] is False
    assert AUS in cd.memoria(m)["veredito"]


def test_exemplo_ficticio_conferido_a_mao():
    m = _modelo()
    ex = cd.memoria_exemplo_ficticio(m)
    assert [p["valor"] for p in ex["passos"]] == [7.16, 300.0,
                                                  1.237]
    assert ex["aplicado_ao_modelo"] is False
    assert cd.memoria(m)["declarado"] is False


def test_declaracao_registrada_diferenca_sem_veredito():
    m = _modelo()
    cd.declarar_comercial_rt(m, {
        "secao_comercial_circuito_mm2": 4.0,
        "fonte": "declaracao de teste com fonte nomeada"})
    det = cd.comercial_declarado(m)
    secao = det["secao_comercial_circuito_mm2"]
    assert secao["estado"] == "declarado_rt"
    assert secao["diferenca_aritmetica"] == 1.237
    assert secao["veredito"] == AUS
    # parcial vale: os demais seguem ausencia declarada
    assert det["diametro_comercial_ramal_mm"]["estado"] == AUS


def test_recusa_sem_clamp_sem_alterar():
    m = _modelo()
    cd.declarar_comercial_rt(m, {
        "secao_comercial_circuito_mm2": 4.0,
        "fonte": "declaracao de teste com fonte nomeada"})
    antes = dict(m.declaracao_comercial_disciplinas_rt)
    casos = [
        {"secao_comercial_circuito_mm2": 4.0},  # sem fonte
        {"fonte": "x"},  # sem item
        {"campo_inventado": 1.0, "fonte": "x"},  # fora do escopo
        {"secao_comercial_circuito_mm2": 0, "fonte": "x"},
        {"secao_comercial_circuito_mm2": -2.5, "fonte": "x"},
        {"secao_comercial_circuito_mm2": "4", "fonte": "x"},
        {"secao_comercial_circuito_mm2": True, "fonte": "x"},
        {"secao_comercial_circuito_mm2": float("inf"),
         "fonte": "x"},
        "nao-objeto",
        {},
    ]
    for caso in casos:
        try:
            cd.declarar_comercial_rt(m, caso)
        except ValueError:
            pass
        else:
            raise AssertionError(f"aceitou invalido: {caso!r}")
        assert m.declaracao_comercial_disciplinas_rt == antes


def test_indice_r43_20_folhas_hash_e_bloqueio():
    m = _modelo()
    conteudos = _conteudos(m)
    idx = cd.indice_r43(m, conteudos)
    assert idx["total_folhas"] == 20
    codigos = [f["folha"] for f in idx["folhas"]]
    assert codigos[-3:] == ["CAL-01", "HID-03", "ELE-03"]
    for folha in idx["folhas"]:
        assert folha["revisao_pacote"] == "R43"
        assert folha["estado"] == "anteprojeto"
        assert folha["executivo"] == \
            "bloqueado_sem_assinatura_rt_art_rrt"
        arquivo = folha["arquivo"].split("/", 1)[1]
        esperado = hashlib.sha256(
            conteudos[arquivo].encode("utf-8")).hexdigest()
        assert folha["sha256"] == esperado


def test_indice_csv_20_linhas():
    m = _modelo()
    texto = pr43.indice_csv(m, _conteudos(m))
    linhas = list(csv.DictReader(io.StringIO(texto)))
    assert len(linhas) == 20
    assert linhas[-1]["folha"] == "ELE-03"
    gravado = (BASE / "indice-disciplinas-rt.csv").read_text(
        encoding="utf-8")
    assert gravado == texto


def test_guids_normas_ausencias_proxy():
    m = _modelo()
    mem = cd.memoria(m)
    nomes = {i["nome"]: i["guid"] for i in m.instancias.values()}
    assert mem["guids"]["calculo-disciplinas-rt"] == \
        nomes["calculo-disciplinas-rt"]
    for linha in mem["quadro_disciplinas"]["linhas"]:
        assert linha["guid"] in set(nomes.values()) | \
            set(m.paredes)
    normas = " ".join(mem["normas_citadas"])
    for numero in ("6118", "6122", "5626", "8160", "5410",
                   "6492"):
        assert numero in normas
    assert mem["triangulos_modelo_leve"] == 220
    assert mem["triangulos_render"] == 16000
    assert len(mem["ausencias_declaradas"]) == 9


def test_orcamento_sem_preco():
    orc = cd.vista_orcamento(_modelo())
    assert orc["itens_declarados"] == 0
    assert orc["itens_total"] == 5
    assert orc["preco"]["preco"] is None
    assert orc["preco"]["estado"] == AUS


def test_matriz_par_a_par_no_modelo():
    matriz = cd.matriz_par_a_par(_modelo())
    assert len(matriz) == 18
    assert all(p["no_modelo"] for p in matriz)


def test_pranchas_sem_e_com_declaracao():
    m = _modelo()
    folhas = pr43.pranchas_rodada43(m)
    assert set(folhas) == {
        "CAL-01-quadro-disciplinas-rt.svg",
        "HID-03-calculo-hidraulico-rt.svg",
        "ELE-03-calculo-eletrico-rt.svg"}
    for svg in folhas.values():
        assert "Rev. R43" in svg
        assert "Assinatura do RT / ART-RRT: ____" in svg
        assert "Anteprojeto" in svg
    assert "____ mm (RT)" in \
        folhas["HID-03-calculo-hidraulico-rt.svg"]
    assert "____ mm2 (RT)" in \
        folhas["ELE-03-calculo-eletrico-rt.svg"]
    assert "25.000" not in "".join(folhas.values())
    cd.declarar_comercial_rt(m, {
        "diametro_comercial_ramal_mm": 25.0,
        "fonte": "declaracao de teste com fonte nomeada"})
    hid = pr43.pranchas_rodada43(m)[
        "HID-03-calculo-hidraulico-rt.svg"]
    assert "25.000 mm declarado" in hid
    assert "diferenca 7.160 mm" in hid


def test_memoria_md_json_gerados():
    md = (BASE / "memoria-disciplinas-rt.md").read_text(
        encoding="utf-8")
    assert "20 folhas" in md and "CAL-01" in md
    assert "nao aplicado" in md
    dados = json.loads((BASE / "memoria-disciplinas-rt.json")
                       .read_text(encoding="utf-8"))
    assert dados["indice_r43"]["total_folhas"] == 20
    assert dados["exemplo_ficticio"]["aplicado_ao_modelo"] \
        is False


def test_viewport_aba_disciplinas_rt():
    html = (BASE / "index.html").read_text(encoding="utf-8")
    assert 'data-aba="calculo-disciplinas"' in html
    assert "Cálculo completo — disciplinas RT" in html
    assert "20 folhas" in html and "CAL-01" in html
    assert "quadro geral das disciplinas" in html
    assert "Minerva" in html
    for bastidor in ("Cartografia", "Instagram"):
        assert bastidor not in html


def test_lavras_regua_e_selo():
    m = _modelo()
    mem = cd.memoria(m)
    assert "10x20" in mem["projeto_tipo"]
    assert "projetista" in mem["selo"]
    assert "ART/RRT" in mem["veredito"]
