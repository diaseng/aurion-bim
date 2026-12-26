#!/usr/bin/env python3
"""Rodada 35: vento (acoes horizontais) + torre quente parametrica
no mesmo federado um GUID; contas conferidas a mao com recomputacao
independente, folga declarada/ausente, recusa sem clamp."""
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

import calculo  # noqa: E402
import sistemas  # noqa: E402
import torre_quente as tq  # noqa: E402
import vento  # noqa: E402
from comum import guid  # noqa: E402

AUS = "ausencia_declarada"


def _modelo():
    return tq.modelo_caso_torre()


def test_vento_conta_a_mao():
    r = vento.memoria(_modelo())["resultados"]
    q = 0.613 * 30 ** 2                       # 551,7 N/m2
    forca = q * 1.2 * (3.6 * 2.8) / 1000      # 6,673 kN
    assert r["pressao_dinamica_n_m2"] == round(q, 1) == 551.7
    assert r["area_fachada_m2"] == 10.08
    assert r["forca_fachada_kn"] == round(forca, 3)
    assert r["cortante_base_kn"] == r["forca_fachada_kn"]
    assert r["momento_tombamento_knm"] == round(forca * 2.8 / 2, 3)
    nd = calculo.memoria(_modelo())["resultados"]["nd_pilar_kn"]
    assert r["nd_pilar_kn"] == nd
    assert r["excentricidade_m"] == round(forca * 2.8 / 2 / nd, 3)


def test_vento_succao_cobertura():
    r = vento.memoria(_modelo())["resultados"]
    succao = 551.7 * 0.8 * 8.64 / 1000
    assert r["area_cobertura_m2"] == 8.64
    assert r["succao_cobertura_kn"] == round(succao, 3)
    assert r["peso_cobertura_kn"] == round(0.50 * 8.64, 3)
    assert r["levantamento_liquido_kn"] == round(succao - 4.32, 3)
    assert r["levantamento_liquido_kn"] < 0
    assert r["ancoragem_cobertura"] == AUS
    assert r["contraventamento"] == AUS


def test_vento_sem_limite_sem_veredito_e_com_limite_rt():
    mem = vento.memoria(_modelo())
    for c in mem["comparacoes_rt"].values():
        assert c["estado"] == AUS and c["limite"] == AUS
    assert AUS in mem["veredito"]
    mem2 = vento.memoria(_modelo(), limites_rt={
        "cortante_max_kn": 10.0, "momento_tombamento_max_knm": 5.0,
        "excentricidade_max_m": 0.5})
    assert mem2["comparacoes_rt"]["cortante"]["estado"] == \
        "dentro_do_limite_rt"
    assert mem2["comparacoes_rt"]["tombamento"]["estado"] == \
        "fora_do_limite_rt"
    assert "RT" in mem2["comparacoes_rt"]["cortante"]["fonte"]


def test_vento_guids_e_sistemas_intactos():
    m = _modelo()
    mem = vento.memoria(m)
    assert mem["guids"]["parede-cozinha"] == guid("parede-cozinha")
    assert all(x["guids_no_modelo"]
               for x in vento.matriz_par_a_par_vento(m)["pares"])
    rs = sistemas.memoria(m)["resultados"]
    assert rs["diametro_ramal_requerido_mm"] == 17.84
    assert rs["corrente_tomada_a"] == 16.577


def test_vento_editar_e_mover_nivel_propaga():
    m = _modelo()
    r = vento.editar_premissa(
        m, velocidade_caracteristica_m_s=20.0)["resultados"]
    assert r["pressao_dinamica_n_m2"] == round(0.613 * 400, 1)
    m2 = _modelo()
    r2 = vento.mover_nivel_vento(m2, "cobertura", 3.0)["vento"]
    assert r2["area_fachada_m2"] == round(3.6 * 3.0, 2)
    assert r2["forca_fachada_kn"] > 6.673


def test_vento_recusa_sem_clamp_sem_alterar():
    m = _modelo()
    for kw in ({"velocidade_caracteristica_m_s": 0},
               {"coeficiente_succao_cobertura": 0.8},
               {"peso_cobertura_kn_m2": 0.10},   # succao vence peso
               {"premissa_inventada": 1.0}):
        try:
            vento.editar_premissa(m, **kw)
            raise AssertionError(f"deveria recusar {kw}")
        except ValueError:
            pass
    assert m.vento_premissas == vento.PREMISSAS_CASO


def test_torre_mascara_e_vao_a_mao():
    r = tq.memoria(_modelo())["resultados"]
    assert r["mascara_calculada_mm"] == 2100 - 150 - 650 - 450 == 850
    assert r["largura_interna_mm"] == 800 - 36 == 764
    assert r["vao"]["precisa_largura_mm"] == 595 + 40 == 635
    assert r["vao"]["precisa_altura_mm"] == 595 + 30 == 625
    assert r["vao"]["precisa_profundidade_mm"] == 550 + 40 == 590
    assert r["vao"]["sobra_profundidade_mm"] == 10
    assert r["encaixe_aparelho"] == "cabe_com_folga_declarada"
    assert "manual ficticio" in r["folga_aparelho"]["fonte"]


def test_torre_sem_folga_ausencia_sem_encaixe():
    m = _modelo()
    r = tq.editar_premissa(m, folga_lateral_mm=None,
                           folga_fonte=None)["resultados"]
    assert r["folga_aparelho"] == AUS
    assert r["encaixe_aparelho"] == AUS
    assert r["mascara_calculada_mm"] == 850  # mascara segue calculada


def test_torre_editar_inferior_recalcula_mascara_mesmo_guid():
    m = _modelo()
    r = tq.editar_premissa(m, modulo_inferior_mm=800.0)["resultados"]
    assert r["mascara_calculada_mm"] == 700
    assert r["altura_mm"] == 2100
    inst = m.instancias[guid("torre-quente-cozinha")]
    assert inst["hospedeiro_guid"] == guid("parede-cozinha")
    assert all(x["guids_no_modelo"]
               for x in tq.matriz_par_a_par_torre(m)["pares"])


def test_torre_tamponamento_e_acabamento_camadas():
    r = tq.memoria(_modelo())["resultados"]
    nomes = {p["nome"] for p in r["pecas"]}
    assert {"tamponamento_faixa_lateral",
            "tamponamento_faixa_superior",
            "tamponamento_painel_inferior"} <= nomes
    assert r["tamponamento"]["faixa_lateral_mm"] == 70
    assert "desligada" in r["tamponamento"]["lateral_encostada_na_torre"]
    assert "Pau Ferro Natural" in r["acabamento"]["geral_externo"]
    assert "Branco TX" in r["acabamento"]["interno_grupo"]
    assert r["acabamento"]["textura_fabricante"] == AUS
    m = _modelo()
    r2 = tq.editar_premissa(
        m, acabamento_individual="Pau Ferro Natural por dentro"
    )["resultados"]
    assert AUS in r2["acabamento"]["individual"]  # sem confirmacao
    r3 = tq.editar_premissa(
        m, acabamento_individual_confirmado=True)["resultados"]
    assert "por dentro" in r3["acabamento"]["individual"]


def test_torre_fundo_recalcula_pecas_e_ferragens():
    m = _modelo()
    base = tq.memoria(m)["resultados"]
    assert base["fundo"] == "15mm" and base["total_pecas"] == 14
    trav = tq.editar_premissa(m, fundo="travessa")["resultados"]
    assert trav["total_pecas"] == 15
    assert "cantoneiras" in trav["ferragens"]["fixacao_fundo"]
    sem = tq.editar_premissa(m, fundo="sem_fundo")["resultados"]
    assert sem["total_pecas"] == 13
    assert sem["chapas_total"] < base["chapas_total"]


def test_torre_plano_corte_e_quantitativo():
    r = tq.memoria(_modelo())["resultados"]
    assert r["plano_corte"]["pecas_fora_da_chapa"] == []
    assert r["plano_corte"]["veio_respeitado"] is True
    assert r["plano_corte"]["kerf_mm"] == 4
    assert r["chapas_total"] == sum(
        v["chapas"] for v in r["plano_corte"]["por_material"].values())
    assert r["fita_borda_m"] > 0
    assert r["ferragens"]["pares_corredica"] == 3
    assert r["ferragens"]["modelo_carga"] == AUS
    assert r["circuito_eletrico_aparelho"] == AUS
    orc = tq.vista_orcamento_torre(_modelo())
    assert orc["total"] == AUS and orc["bdi"] == AUS
    assert all(i["preco"]["estado"] == AUS for i in orc["itens"])


def test_torre_recusa_sem_clamp_sem_alterar():
    m = _modelo()
    for kw in ({"modulo_inferior_mm": 1600.0},        # mascara negativa
               {"aparelho_largura_mm": 900.0},        # nao cabe c/ folga
               {"ajuste_tamponamento_mm": 20.0},      # fora de +-15
               {"fundo": "papelao"},
               {"largura_mm": 0}):
        try:
            tq.editar_premissa(m, **kw)
            raise AssertionError(f"deveria recusar {kw}")
        except ValueError:
            pass
    assert m.torre_premissas == tq.PREMISSAS_CASO


def test_normas_ausencias_proxy_render():
    for mem in (vento.memoria(_modelo()), tq.memoria(_modelo())):
        assert any("NBR 6492" in n for n in mem["normas_citadas"])
        assert len(mem["ausencias_declaradas"]) >= 8
        assert AUS in mem["veredito"]
    assert any("6123" in n for n in vento.NORMAS)
    assert any("14033" in n for n in tq.NORMAS)
    r = tq.memoria(_modelo())["resultados"]
    assert r["triangulos_modelo_leve"] < r["triangulos_render"]


def test_pranchas_est03_mar01_mesmo_guid_selo_rt():
    for nome, folha, trecho in (
            ("EST-03-vento-fachada.svg", "EST-03", "6.67"),
            ("MAR-01-torre-quente.svg", "MAR-01", "850")):
        svg = (BASE / "pranchas" / nome).read_text(encoding="utf-8")
        assert folha in svg and "Rev. R35" in svg
        assert guid("parede-cozinha") in svg
        assert "ausencia declarada" in svg
        assert trecho in svg
    svg = (BASE / "pranchas" / "MAR-01-torre-quente.svg").read_text(
        encoding="utf-8")
    assert guid("torre-quente-cozinha") in svg


def test_memoria_md_json_e_viewport():
    dados = json.loads((BASE / "memoria-vento-torre.json")
                       .read_text(encoding="utf-8"))
    assert dados["vento"]["resultados"]["forca_fachada_kn"] == 6.673
    assert dados["torre_quente"]["resultados"][
        "mascara_calculada_mm"] == 850
    md = (BASE / "memoria-vento-torre.md").read_text(encoding="utf-8")
    assert "0,613*Vk^2" in md and "mascara" in md
    html = (BASE / "index.html").read_text(encoding="utf-8")
    assert "Vento e torre quente" in html
    assert "vento na fachada e torre quente" in html
    for bastidor in ("Cartografia", "Instagram"):
        assert bastidor not in html
