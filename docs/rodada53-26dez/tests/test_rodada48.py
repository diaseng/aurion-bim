#!/usr/bin/env python3
"""Rodada 48: agrupamento da barra de disciplinas (6 grupos,
32 abas) sobre o mesmo federado um GUID; mapa validado,
recusa sem clamp, busca sem acento, contraste calculado sem
veredito, INT-01/INT-02, indice R48 das 33 folhas e viewport."""
import csv
import hashlib
import io
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

import navegacao as nv  # noqa: E402
import pranchas_rodada48 as pr48  # noqa: E402

AUS = "ausencia_declarada"


def _modelo():
    return nv.modelo_caso_navegacao()


def _conteudos(modelo):
    conteudos = dict(pr48.pranchas_rodada48(modelo))
    for _c, _d, arquivo, _p in nv.FOLHAS_R48:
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


def test_mapa_6_grupos_32_abas_cobertura_total():
    v = nv.validar_grupos()
    assert v["grupos"] == 6 and v["abas"] == 32
    assert v["maior_grupo"] == 11
    membros = [a for _g, _r, m in nv.GRUPOS for a in m]
    assert sorted(membros) == sorted(a for a, _r in nv.ABAS)
    assert len(set(membros)) == 32


def test_grupos_por_disciplina_ordem_da_tela():
    mapa = {g: m for g, _r, m in nv.GRUPOS}
    assert mapa["projeto"][0] == "arquitetura"
    assert "navegacao" in mapa["projeto"]
    assert mapa["estrutura"][0] == "estrutura"
    assert "armadura-rt" in mapa["estrutura"]
    assert mapa["instalacoes"] == ["instalacoes", "mep",
                                   "apolo", "naiade"]
    assert mapa["orcamento"] == ["orcamento",
                                 "orcamento-mensal"]


def test_recusa_mapa_invalido_sem_clamp():
    abas = nv.ABAS
    assert _recusa(lambda: nv.validar_grupos(
        [("g", "G", ["arquitetura", "arquitetura"])], abas))
    assert _recusa(lambda: nv.validar_grupos(
        [("g", "G", ["aba-inventada"])], abas))
    assert _recusa(lambda: nv.validar_grupos(
        [("g", "G", [])], abas))
    assert _recusa(lambda: nv.validar_grupos(
        [("g", "G", ["arquitetura"])], abas))  # faltantes


def test_selecionar_aba_propaga_grupo():
    e = nv.selecionar_aba(nv.estado_inicial(), "armadura-rt")
    assert e == {"grupo": "estrutura", "aba": "armadura-rt"}
    e2 = nv.selecionar_aba(e, "modelo-aberto")
    assert e2 == {"grupo": "projeto", "aba": "modelo-aberto"}


def test_selecionar_grupo_mantem_ou_primeira():
    e = nv.selecionar_aba(nv.estado_inicial(), "laje")
    # mesmo grupo: aba mantida
    assert nv.selecionar_grupo(e, "estrutura") == e
    # outro grupo: primeira aba do grupo, nunca orfa
    assert nv.selecionar_grupo(e, "orcamento") == {
        "grupo": "orcamento", "aba": "orcamento"}


def test_recusa_selecao_sem_alterar_estado():
    e = nv.estado_inicial()
    assert _recusa(lambda: nv.selecionar_aba(e, "inventada"))
    assert _recusa(lambda: nv.selecionar_grupo(e, "inventado"))
    assert e == {"grupo": "projeto", "aba": "arquitetura"}


def test_busca_sem_acento_e_recusa():
    assert nv.buscar("instalacoes")["aba"] == "instalacoes"
    assert nv.buscar("ARMADURA")["grupo"] == "estrutura"
    assert nv.buscar("orçamento")["aba"] == "orcamento"
    assert _recusa(lambda: nv.buscar(""))
    assert _recusa(lambda: nv.buscar("xyz-inexistente"))


def test_contraste_calculado_a_mao_sem_veredito():
    # preto sobre branco: razao maxima 21,00 pela formula
    assert nv.contraste("#000000", "#ffffff")["razao"] == 21.0
    assert nv.contraste("#ffffff", "#ffffff")["razao"] == 1.0
    c = nv.contraste("#23282e", "#ffffff")
    assert c["razao"] == 14.85
    assert c["limite_aplicavel"] == AUS
    assert c["estado"] == "calculado_sem_veredito"


def test_resumo_visiveis_e_ausencias():
    r = nv.resumo()
    assert r["total_grupos"] == 6 and r["total_abas"] == 32
    assert r["abas_visiveis_antes"] == 31
    assert r["abas_visiveis_agora_max"] == 11
    assert len(r["contrastes"]) == 4
    assert all(c["limite_aplicavel"] == AUS
               for c in r["contrastes"])
    assert any("usuario real" in a
               for a in r["ausencias_declaradas"])


def test_indice_r48_33_folhas_hash_e_bloqueio():
    modelo = _modelo()
    idx = nv.indice_r48(modelo, _conteudos(modelo))
    assert idx["total_folhas"] == 33
    codigos = [f["folha"] for f in idx["folhas"]]
    assert codigos[-2:] == ["INT-01", "INT-02"]
    assert "IFC-01" in codigos and "ORC-02" in codigos
    for f in idx["folhas"]:
        assert f["revisao_pacote"] == "R48"
        assert f["estado"] == "anteprojeto"
        assert f["executivo"] == \
            "bloqueado_sem_assinatura_rt_art_rrt"
        svg = (BASE / f["arquivo"]).read_text(encoding="utf-8")
        assert f["sha256"] == hashlib.sha256(
            svg.encode("utf-8")).hexdigest()


def test_indice_csv_33_linhas():
    modelo = _modelo()
    texto = pr48.indice_csv(modelo, _conteudos(modelo))
    linhas = list(csv.reader(io.StringIO(texto)))
    assert len(linhas) == 34  # cabecalho + 33 folhas
    assert linhas[-1][0] == "INT-02"
    assert (BASE / "indice-navegacao.csv").read_text(
        encoding="utf-8") == texto


def test_pranchas_int_selo_e_campo_vazio():
    modelo = _modelo()
    folhas = pr48.pranchas_rodada48(modelo)
    assert set(folhas) == {
        "INT-01-agrupamento-disciplinas.svg",
        "INT-02-mapa-navegacao-contraste.svg"}
    for nome, svg in folhas.items():
        assert "Rev. R48" in svg and "1:20" in svg
        assert "anteprojeto" in svg.lower()
        assert "____" in svg  # campo vazio nomeado
        assert (BASE / "pranchas" / nome).read_text(
            encoding="utf-8") == svg
    assert "32" in folhas["INT-01-agrupamento-disciplinas.svg"]
    assert "14.85" in \
        folhas["INT-02-mapa-navegacao-contraste.svg"]


def test_guids_normas_ausencias_proxy():
    mem = nv.memoria(_modelo())
    assert mem["guids"]["navegacao-disciplinas"]
    assert mem["guids"]["ifc-exportacao-viewer"]
    assert mem["triangulos_modelo_leve"] == 220
    assert mem["triangulos_render"] == 16000
    assert any("9241-11" in n for n in mem["normas_citadas"])
    assert any("WCAG" in n for n in mem["normas_citadas"])
    assert "anteprojeto" in mem["selo"]
    assert "projetista" in mem["selo"]


def test_consolidados_r45_r46_intactos():
    mem = nv.memoria(_modelo())
    assert mem["consolidado_r45"]["campos_rt_declarados"] == 0
    assert mem["consolidado_r45"]["campos_rt_total"] == 21
    assert mem["orcamento_r46"]["precificados"] == 0
    assert mem["orcamento_r46"]["total_parcial"] == AUS
    assert mem["orcamento_r46"]["bdi"] == AUS


def test_matriz_par_a_par_no_modelo():
    pares = nv.matriz_par_a_par(_modelo())
    assert len(pares) == 4
    assert all(p["no_modelo"] for p in pares)


def test_memoria_md_json_gerados():
    md = (BASE / "memoria-navegacao.md").read_text(
        encoding="utf-8")
    assert "33 folhas" in md and "32 abas" in md
    dados = json.loads((BASE / "memoria-navegacao.json")
                       .read_text(encoding="utf-8"))
    assert dados["indice_r48"]["total_folhas"] == 33
    assert dados["navegacao"]["navegacao"]["total_abas"] == 32


def test_viewport_barra_agrupada_sem_bastidor():
    html = (BASE / "index.html").read_text(encoding="utf-8")
    for g, _r, _m in nv.GRUPOS:
        assert f'data-grupo-btn="{g}"' in html
    for aba, _r in nv.ABAS:
        assert f'data-aba="{aba}"' in html
        assert f'data-grupo="{nv.grupo_da_aba(aba)}"' in html
    assert "Navegação — disciplinas agrupadas" in html
    assert "33 folhas" in html and "INT-01" in html
    assert 'id="busca-disciplina"' in html
    assert "overflow-x:auto" not in html  # barra nao rola mais
    for bastidor in ("SINAPI", "Cartografia", "Instagram"):
        assert bastidor not in html


def test_lavras_regua_e_selo():
    mem = nv.memoria(_modelo())
    assert "10x20" in mem["projeto_tipo"]
    assert "300 m2/12 m" in mem["lavras"]
    assert "anteprojeto" in mem["selo"]
    assert "projetista" in mem["selo"]
