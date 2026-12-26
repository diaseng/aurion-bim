#!/usr/bin/env python3
"""Rodada 46: SINAPI mensal importado (base com fonte/mes/UF +
vinculo item-codigo + BDI declarado) sobre o quantitativo Saturno
no mesmo federado um GUID; sem base ausencia, recusa sem clamp,
ORC-01/ORC-02, indice R46 das 29 folhas e viewport."""
import csv
import hashlib
import io
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

import pranchas_rodada46 as pr46  # noqa: E402
import sinapi_mensal as sm  # noqa: E402

AUS = "ausencia_declarada"
CSV_OK = ("codigo;descricao;unidade;preco\n"
          "1001;revestimento declarado;m2;120,50\n"
          "1002;pintura declarada;m2;40.00\n"
          "1003;rodape declarado;m;25,00\n")


def _modelo():
    return sm.modelo_caso_sinapi()


def _conteudos(modelo):
    conteudos = dict(pr46.pranchas_rodada46(modelo))
    for _c, _d, arquivo, _p in sm.FOLHAS_R46:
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


def test_quantitativo_5_itens_do_modelo():
    quant = sm.quantitativo(_modelo())
    assert len(quant) == 5
    assert quant["revestimento-ceramico-parede"]["quantidade"] \
        == 5.4
    assert quant["pintura-parede"]["quantidade"] == 1.32
    assert quant["rodape-parede"]["unidade_base"] == "m"
    assert len({d["guid"] for d in quant.values()}) == 5


def test_sem_base_ausencia_sem_preco_zero():
    orc = sm.orcamento(_modelo())
    assert orc["base"] == AUS and orc["precificados"] == 0
    assert orc["total_parcial"] == AUS
    assert orc["soma_itens_vinculados"] == AUS
    assert orc["bdi"] == AUS
    for det in orc["itens"].values():
        assert det["estado"] == AUS
        assert det["preco"]["preco"] is None


def test_importacao_valida_registra_fonte_mes_uf_hash():
    m = _modelo()
    sm.importar_base(m, CSV_OK, "arquivo do orcamentista",
                     "2026-11", "mg")
    base = sm.orcamento(m)["base"]
    assert base["mes_ref"] == "2026-11" and base["uf"] == "MG"
    assert base["total_linhas"] == 3
    assert base["sha256_arquivo"] == hashlib.sha256(
        CSV_OK.encode("utf-8")).hexdigest()
    # sem vinculo, preco segue ausente
    assert sm.orcamento(m)["precificados"] == 0


def test_vinculo_subtotal_e_total_parcial_a_mao():
    m = _modelo()
    sm.importar_base(m, CSV_OK, "arquivo do orcamentista",
                     "2026-11", "MG")
    sm.vincular(m, {"revestimento-ceramico-parede": "1001",
                    "pintura-parede": "1002",
                    "rodape-parede": "1003"})
    orc = sm.orcamento(m)
    # 5,40 x 120,50 = 650,70; 1,32 x 40 = 52,80; 3,60 x 25 = 90
    assert orc["itens"]["revestimento-ceramico-parede"][
        "subtotal"] == 650.70
    assert orc["itens"]["pintura-parede"]["subtotal"] == 52.80
    assert orc["itens"]["rodape-parede"]["subtotal"] == 90.00
    assert orc["total_parcial"] == 793.50
    assert orc["precificados"] == 3
    assert orc["soma_itens_vinculados"] == AUS
    preco = orc["itens"]["pintura-parede"]["preco"]
    assert "2026-11" in preco["fonte"] and "1002" in preco["fonte"]


def test_soma_completa_e_bdi_declarado_sem_veredito():
    m = _modelo()
    csv5 = CSV_OK + ("1004;nicho declarado;un;300,00\n"
                     "1005;ripado declarado;m2;200,00\n")
    sm.importar_base(m, csv5, "arquivo do orcamentista",
                     "2026-11", "MG")
    sm.vincular(m, {"revestimento-ceramico-parede": "1001",
                    "nicho-embutido-parede": "1004",
                    "painel-ripado": "1005",
                    "rodape-parede": "1003",
                    "pintura-parede": "1002"})
    orc = sm.orcamento(m)
    # 793,50 + 1x300 + 3,36x200=672 -> 1765,50
    assert orc["soma_itens_vinculados"] == 1765.50
    assert orc["total_parcial"] == AUS
    assert orc["total_com_bdi_declarado"] == AUS
    sm.declarar_bdi(m, {"fonte": "declaracao do orcamentista",
                        "percentual": 20})
    total = sm.orcamento(m)["total_com_bdi_declarado"]
    assert total["valor"] == 2118.60
    assert "sem_veredito" in total["estado"]


def test_exemplo_ficticio_conferido_a_mao():
    m = _modelo()
    ex = sm.memoria_exemplo_ficticio(m)
    assert [p["valor"] for p in ex["passos"]] == [540.0, 66.0,
                                                  606.0]
    assert ex["aplicado_ao_modelo"] is False
    assert sm.orcamento(m)["precificados"] == 0


def test_recusa_importacao_sem_clamp_sem_alterar():
    m = _modelo()
    sm.importar_base(m, CSV_OK, "fonte", "2026-11", "MG")
    antes = dict(m.base_sinapi)
    casos = [
        ("", "fonte", "2026-11", "MG"),
        (CSV_OK, "", "2026-11", "MG"),
        (CSV_OK, "fonte", "2026-13", "MG"),
        (CSV_OK, "fonte", "11/2026", "MG"),
        (CSV_OK, "fonte", "2026-11", "XX"),
        ("a;b;c;d\n1;x;m2;10\n", "fonte", "2026-11", "MG"),
        ("codigo;descricao;unidade;preco\n", "fonte",
         "2026-11", "MG"),
        ("codigo;descricao;unidade;preco\n1;x;m2;0\n", "fonte",
         "2026-11", "MG"),
        ("codigo;descricao;unidade;preco\n1;x;m2;-5\n", "fonte",
         "2026-11", "MG"),
        ("codigo;descricao;unidade;preco\n1;x;m2;abc\n", "fonte",
         "2026-11", "MG"),
        ("codigo;descricao;unidade;preco\n1;x;m2;10\n1;y;m2;20\n",
         "fonte", "2026-11", "MG"),
        ("codigo;descricao;unidade;preco\n1;;m2;10\n", "fonte",
         "2026-11", "MG"),
        ("codigo;descricao;unidade;preco\n1;x;m2\n", "fonte",
         "2026-11", "MG"),
    ]
    for texto, fonte, mes, uf in casos:
        assert _recusa(lambda t=texto, f=fonte, me=mes, u=uf:
                       sm.importar_base(m, t, f, me, u))
        assert m.base_sinapi == antes


def test_recusa_vinculo_e_bdi_sem_clamp_sem_alterar():
    m = _modelo()
    assert _recusa(lambda: sm.vincular(
        m, {"pintura-parede": "1002"}))  # sem base
    sm.importar_base(m, CSV_OK, "fonte", "2026-11", "MG")
    sm.vincular(m, {"pintura-parede": "1002"})
    antes = dict(m.vinculos_sinapi)
    for vinculos in ({}, {"item-x": "1002"},
                     {"pintura-parede": "9999"},
                     {"rodape-parede": "1002"}):  # m x m2
        assert _recusa(lambda v=vinculos: sm.vincular(m, v))
        assert m.vinculos_sinapi == antes
    for decl in ({}, {"fonte": "", "percentual": 20},
                 {"fonte": "x", "percentual": -1},
                 {"fonte": "x", "percentual": True},
                 {"fonte": "x", "percentual": 20, "extra": 1}):
        assert _recusa(lambda d=decl: sm.declarar_bdi(m, d))
        assert m.declaracao_bdi == {}


def test_indice_r46_29_folhas_hash_e_bloqueio():
    m = _modelo()
    idx = sm.indice_r46(m, _conteudos(m))
    assert idx["total_folhas"] == 29
    codigos = [f["folha"] for f in idx["folhas"]]
    assert codigos[-2:] == ["ORC-01", "ORC-02"]
    for folha in idx["folhas"]:
        assert folha["revisao_pacote"] == "R46"
        assert folha["estado"] == "anteprojeto"
        assert folha["executivo"] == \
            "bloqueado_sem_assinatura_rt_art_rrt"
        svg = (BASE / folha["arquivo"]).read_text(
            encoding="utf-8")
        assert folha["sha256"] == hashlib.sha256(
            svg.encode("utf-8")).hexdigest()


def test_indice_csv_29_linhas():
    m = _modelo()
    linhas = list(csv.reader(io.StringIO(
        pr46.indice_csv(m, _conteudos(m)))))
    assert len(linhas) == 30
    assert linhas[-1][0] == "ORC-02"
    assert linhas[-1][4] == "R46"


def test_guids_normas_ausencias_proxy():
    m = _modelo()
    mem = sm.memoria(m)
    nomes = {i["nome"]: i["guid"] for i in m.instancias.values()}
    assert mem["guids"]["orcamento-sinapi-mensal"] == \
        nomes["orcamento-sinapi-mensal"]
    normas = " ".join(mem["normas_citadas"])
    assert "6492" in normas and "SINAPI" in normas
    assert "nao embutida" in normas
    assert mem["triangulos_modelo_leve"] == 220
    assert mem["triangulos_render"] == 16000
    assert len(mem["ausencias_declaradas"]) == 6
    assert mem["consolidado_r45"]["campos_rt_declarados"] == 0
    assert mem["consolidado_r45"]["campos_rt_total"] == 21


def test_matriz_par_a_par_no_modelo():
    matriz = sm.matriz_par_a_par(_modelo())
    assert len(matriz) == 8
    assert all(par["no_modelo"] for par in matriz)


def test_orcamento_vista_sem_preco():
    vista = sm.vista_orcamento(_modelo())
    assert vista["precificados"] == 0
    assert vista["total_itens"] == 5
    assert vista["preco"]["preco"] is None


def test_pranchas_sem_e_com_base():
    m = _modelo()
    folhas = pr46.pranchas_rodada46(m)
    assert len(folhas) == 2
    for svg in folhas.values():
        assert "Rev. R46" in svg
        assert "29 folhas" in svg
        assert "anteprojeto" in svg.lower()
    assert "ausencia declarada" in folhas[
        "ORC-01-base-mensal-importada.svg"]
    assert "preco ____" in folhas[
        "ORC-02-quantitativo-precificado-parcial.svg"]
    sm.importar_base(m, CSV_OK, "fonte declarada", "2026-11",
                     "MG")
    sm.vincular(m, {"pintura-parede": "1002"})
    folhas = pr46.pranchas_rodada46(m)
    assert "2026-11" in folhas["ORC-01-base-mensal-importada.svg"]
    assert "52.80" in folhas[
        "ORC-02-quantitativo-precificado-parcial.svg"]


def test_memoria_md_json_gerados():
    md = (BASE / "memoria-sinapi-mensal.md").read_text(
        encoding="utf-8")
    assert "29 folhas" in md and "ORC-02" in md
    assert "ficticio" in md and "ausencia declarada" in md
    dados = json.loads((BASE / "memoria-sinapi-mensal.json")
                       .read_text(encoding="utf-8"))
    assert dados["indice_r46"]["total_folhas"] == 29
    assert dados["exemplo_ficticio"]["aplicado_ao_modelo"] \
        is False


def test_viewport_aba_orcamento_mensal():
    html = (BASE / "index.html").read_text(encoding="utf-8")
    assert 'data-aba="orcamento-mensal"' in html
    assert "Orçamento mensal — base importada" in html
    assert "29 folhas" in html and "ORC-02" in html
    assert "base mensal importada" in html
    assert "Minerva" in html
    for bastidor in ("SINAPI", "Cartografia", "Instagram"):
        assert bastidor not in html


def test_lavras_regua_e_selo():
    mem = sm.memoria(_modelo())
    assert "10x20" in mem["projeto_tipo"]
    assert "projetista" in mem["selo"]
    assert "ART/RRT" in mem["veredito"]
