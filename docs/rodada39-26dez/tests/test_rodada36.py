#!/usr/bin/env python3
"""Rodada 36: contraventamento/caminho horizontal + cozinha sala
inteira (resumo por grupo, vao vivo, rodape de alvenaria, nicho) no
mesmo federado um GUID; contas a mao, recusa sem clamp."""
import json
import math
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

import contraventamento as cv  # noqa: E402
import cozinha_sala as cs  # noqa: E402
import pranchas_rodada36 as pr36  # noqa: E402
import torre_quente as tq  # noqa: E402
import vento  # noqa: E402
from comum import guid  # noqa: E402

AUS = "ausencia_declarada"


def _modelo():
    return cs.modelo_caso_sala()


def test_contraventamento_conta_a_mao():
    r = cv.memoria(_modelo())["resultados"]
    forca = 0.613 * 30 ** 2 * 1.2 * (3.6 * 2.8) / 1000   # 6,673 kN
    assert r["cortante_base_kn"] == round(forca, 3)
    assert r["fluxo_diafragma_kn_m"] == round(round(forca, 3) / 2.4, 3) == 2.78
    assert r["cortante_por_linha_kn"] == round(round(forca, 3) / 2, 3)
    diag = math.hypot(3.6, 2.8)
    assert r["diagonal_m"] == round(diag, 3) == 4.561
    assert r["angulo_diagonal_graus"] == round(
        math.degrees(math.atan2(2.8, 3.6)), 2) == 37.87
    axial = (round(forca, 3) / 2) / (3.6 / diag)
    assert r["axial_diagonal_kn"] == round(axial, 3) == 4.227
    assert r["componente_vertical_kn"] == round(
        axial * 2.8 / diag, 3) == 2.595
    assert r["binario_fundacao_kn"] == round(round(forca * 1.4, 3) / 3.6, 3)
    assert r["deslocamento_estimado_mm"] == round(
        (round(forca, 3) / 2) / 5000 * 1000, 3) == 0.667
    assert r["conferencia_soma_cortantes_kn"] == r["cortante_base_kn"]


def test_contraventamento_sem_limite_sem_veredito():
    m = cv.memoria(_modelo())
    for c in m["comparacoes_rt"].values():
        assert c["limite"] == AUS and c["estado"] == AUS
    assert m["resultados"]["resistencia_secao"] == AUS
    assert m["resultados"]["ligacoes_ancoragem"] == AUS
    assert AUS in m["veredito"]
    com = cv.memoria(_modelo(), {"axial_diagonal_max_kn": 5.0,
                                 "deslocamento_max_mm": 0.5})
    assert com["comparacoes_rt"]["axial_diagonal"]["estado"] == \
        "dentro_do_limite_rt"
    assert com["comparacoes_rt"]["deslocamento"]["estado"] == \
        "fora_do_limite_rt"
    assert "RT" in com["comparacoes_rt"]["axial_diagonal"]["fonte"]


def test_contraventamento_guids_e_sistemas_intactos():
    m = _modelo()
    mem = cv.memoria(m)
    assert mem["guids"]["contraventamento-cozinha"] == \
        guid("contraventamento-cozinha")
    assert mem["guids"]["torre-quente-cozinha"] == \
        guid("torre-quente-cozinha")
    assert vento.memoria(m)["resultados"]["forca_fachada_kn"] == 6.673
    assert tq.memoria(m)["resultados"]["mascara_calculada_mm"] == 850
    assert all(p["guids_no_modelo"] for p in
               cv.matriz_par_a_par_contraventamento(m)["pares"])
    assert len(cv.matriz_par_a_par_contraventamento(m)["pares"]) == 6


def test_editar_linhas_recalcula_mesmo_guid():
    m = _modelo()
    antes = guid("contraventamento-cozinha")
    r = cv.editar_premissa(m, linhas_contraventamento=3)["resultados"]
    assert r["cortante_por_linha_kn"] == round(6.673 / 3, 3)
    assert guid("contraventamento-cozinha") == antes
    assert antes in m.instancias


def test_contraventamento_recusa_sem_clamp_sem_alterar():
    m = _modelo()
    for kw in ({"linhas_contraventamento": 0},
               {"linhas_contraventamento": 1.5},
               {"rigidez_linha_kn_m": -1},
               {"largura_painel_m": 0},
               {"desconhecida": 1}):
        try:
            cv.editar_premissa(m, **kw)
            raise AssertionError(kw)
        except ValueError:
            pass
    assert m.contraventamento_premissas == cv.PREMISSAS_CASO


def test_sala_resumo_conta_a_mao():
    r = cs.memoria(_modelo())["resultados"]
    assert r["modulos"] == {"inferiores": 3, "superiores": 2,
                            "nicho": 1, "torre_quente": 1, "total": 7}
    assert r["soma_inferiores_torre_mm"] == 2 * 800 + 500 + 800 == 2900
    assert r["vao_inferiores_mm"] == 3600 - 2900 == 700
    assert r["vao_superiores_mm"] == 3600 - (2 * 800 + 500) == 1500
    assert r["grupos"]["torre_quente"]["pecas"] == 14
    assert r["total_pecas"] == sum(
        g["pecas"] for g in r["grupos"].values()) == 59
    assert r["total_chapas"] == 9
    assert r["ferragens"]["total_itens_contados"] == 27
    assert r["ferragens"]["modelo_carga"] == AUS


def test_vao_vivo_alerta_e_editar_recalcula():
    m = _modelo()
    r = cs.memoria(m)["resultados"]
    assert "alerta_vao_acima_do_declarado" in r["estado_vao"]
    r2 = cs.editar_premissa(m, gaveteiro_largura_mm=900)["resultados"]
    assert r2["vao_inferiores_mm"] == 300
    assert r2["estado_vao"] == "vao_dentro_do_alerta"
    assert guid("nicho-cozinha") in m.instancias


def test_sala_recusa_vao_negativo_sem_clamp():
    m = _modelo()
    try:
        cs.editar_premissa(m, balcao_largura_mm=1600)
        raise AssertionError("soma maior que parede")
    except ValueError:
        pass
    assert m.sala_premissas == cs.PREMISSAS_CASO
    try:
        cs.editar_premissa(m, parede_mm=0)
        raise AssertionError("parede zero")
    except ValueError:
        pass
    assert m.sala_premissas == cs.PREMISSAS_CASO


def test_nicho_variante_destaque_e_confirmacao():
    m = _modelo()
    n = cs.memoria(m)["resultados"]["nicho"]
    assert (n["largura_mm"], n["altura_mm"], n["profundidade_mm"]) == \
        (500, 730, 368)
    assert n["prateleiras"] == 2 and n["portas"] == 0
    assert "Pau Ferro" in n["acabamento_individual"]
    n2 = cs.editar_premissa(
        m, nicho_individual_confirmado=False)["resultados"]["nicho"]
    assert AUS in n2["acabamento_individual"]


def test_rodape_alvenaria_elemento_do_projeto():
    r = cs.memoria(_modelo())["resultados"]["rodape_alvenaria"]
    assert r["comprimento_m"] == 2.9 and r["altura_mm"] == 150
    assert r["volume_m3"] == round(2.9 * 0.15 * 0.10, 4) == 0.0435
    assert r["area_revestimento_m2"] == round(2.9 * 0.15, 3)
    assert r["impermeabilizacao"] == AUS
    assert guid("rodape-alvenaria-cozinha") in _modelo().instancias


def test_plano_corte_por_grupo_sem_preco():
    m = _modelo()
    r = cs.memoria(m)["resultados"]
    for g in r["grupos"].values():
        assert g["chapas"] > 0 and g["fita_borda_m"] > 0
    orc = cs.vista_orcamento_sala(m)
    assert orc["total"] == AUS and orc["bdi"] == AUS
    assert all(i["preco"]["preco"] is None for i in orc["itens"])
    orc2 = cv.vista_orcamento_contraventamento(m)
    assert orc2["total"] == AUS
    assert all(i["preco"]["preco"] is None for i in orc2["itens"])


def test_normas_ausencias_proxy_render():
    for mem in (cv.memoria(_modelo()), cs.memoria(_modelo())):
        assert any("6492" in n for n in mem["normas_citadas"])
        assert mem["ausencias_declaradas"]
        assert "anteprojeto" in mem["selo"]
    rc = cv.memoria(_modelo())["resultados"]
    rs = cs.memoria(_modelo())["resultados"]
    assert rc["triangulos_modelo_leve"] < rc["triangulos_render"]
    assert rs["triangulos_modelo_leve"] < rs["triangulos_render"]


def test_matriz_sala_guids_no_modelo():
    m = _modelo()
    pares = cs.matriz_par_a_par_sala(m)["pares"]
    assert len(pares) == 6 and all(p["guids_no_modelo"] for p in pares)


def test_pranchas_est04_mar02_mesmo_guid_selo_rt():
    folhas = pr36.pranchas_rodada36(_modelo())
    assert set(folhas) == {"EST-04-contraventamento.svg",
                           "MAR-02-cozinha-sala-inteira.svg"}
    est, mar = folhas.values()
    for svg in (est, mar):
        assert "Rev. R36" in svg and "1:20" in svg
        assert guid("parede-cozinha") in svg
        assert "ART/RRT" in svg
    assert guid("contraventamento-cozinha") in est
    assert "4,23" in est or "4.23" in est or "axial" in est
    assert guid("nicho-cozinha") in mar
    assert "700" in mar


def test_memoria_md_json_rodada36():
    import tempfile
    tmp_path = Path(tempfile.mkdtemp())
    saida = pr36.gerar(_modelo(), destino=tmp_path)
    assert "memoria-contraventamento-sala.md" in saida["arquivos"]
    dados = json.loads((tmp_path /
                        "memoria-contraventamento-sala.json")
                       .read_text(encoding="utf-8"))
    assert dados["contraventamento"]["resultados"][
        "axial_diagonal_kn"] == 4.227
    assert dados["cozinha_sala"]["resultados"]["total_pecas"] == 59
    md = (tmp_path / "memoria-contraventamento-sala.md").read_text(
        encoding="utf-8")
    assert "Ausencias declaradas" in md and "anteprojeto" in md


def test_viewport_contraventamento_sala():
    html = (BASE / "index.html").read_text(encoding="utf-8")
    assert "Contraventamento e cozinha inteira" in html
    assert "contraventamento em X, cozinha inteira" in html
    assert "EST-04" in html and "700 mm" in html
    for bastidor in ("Cartografia", "Instagram"):
        assert bastidor not in html
