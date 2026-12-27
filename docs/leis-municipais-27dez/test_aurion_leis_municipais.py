import copy
from aurion_leis_municipais import (DocumentoLei, PerfilJurisdicao, Recusa,
    aplicar, citacao_para_prancha, detectar_conflitos, extrair_regras,
    perfil_lavras, prova, LEI_FICTICIA, _hash)

def doc(paginas=LEI_FICTICIA, **kw):
    base = dict(municipio="Vale Exemplo", uf="MG",
                titulo="Lei ficticia de ensaio declarada",
                fonte_oficial="fonte_ficticia_declarada",
                data_publicacao="2026-01-01", data_carga="2026-12-27",
                paginas=paginas, hash_arquivo=_hash(paginas))
    base.update(kw); return DocumentoLei(**base)

PROJ = {"frente": 12, "fundo": 25, "uso": "kitnets", "area_construida": 360,
        "projecao": 150, "recuos": {"frontal": 3, "lateral": 1.5, "fundos": 2},
        "vagas": 4, "permeavel_m2": 75, "altura_m": 9}

def perfil_confirmado():
    p = PerfilJurisdicao("Vale Exemplo", "MG").adicionar_rascunhos(extrair_regras(doc()))
    for r in list(p.regras):
        p.confirmar(r.campo, r.valor, "usuario_ensaio", "2026-12-27", uso=r.uso)
    return p

def espera_recusa(fn, trecho):
    try: fn()
    except Recusa as e:
        assert trecho in str(e), str(e); return
    raise AssertionError("devia recusar " + trecho)

def test_intake_quarentena():
    espera_recusa(lambda: extrair_regras(doc(fonte_oficial="")), "DOC_SEM_FONTE_OFICIAL")
    espera_recusa(lambda: extrair_regras(doc(uf="XX")), "DOC_UF_INVALIDA")
    espera_recusa(lambda: extrair_regras(doc(hash_arquivo="")), "DOC_SEM_HASH")
    espera_recusa(lambda: extrair_regras(doc(paginas=["  "])), "DOC_TEXTO_VAZIO")

def test_extracao_rascunho_com_citacao():
    regras = extrair_regras(doc())
    campos = {r.campo: r for r in regras}
    assert campos["lote_minimo_m2"].valor == 250
    assert campos["to_max"].valor == 0.60 and campos["ca_max"].valor == 1.5
    assert campos["permeavel_min"].valor == 0.20
    assert campos["vagas_min"].valor == 4 and campos["altura_max_m"].valor == 12
    assert all(r.status == "RASCUNHO" for r in regras)
    assert campos["to_max"].citacao["artigo"] == "11"
    assert campos["to_max"].citacao["pagina"] == 1
    assert "kitnets" in campos["usos_permitidos"].valor

def test_sem_confirmacao_sem_veredito():
    p = PerfilJurisdicao("Vale Exemplo", "MG").adicionar_rascunhos(extrair_regras(doc()))
    r = aplicar(p, PROJ)
    assert r["veredito"] == "PARCIAL_AUSENCIAS_DECLARADAS_RT_CONFIRMA"
    assert r["checks"]["TO"]["resultado"] == "REGRA_NAO_CONFIRMADA_SEM_VEREDITO"

def test_confirmado_aplica_com_citacao():
    r = aplicar(perfil_confirmado(), PROJ)
    assert r["veredito"] == "ATENDE_LEI_CONFIRMADA_RT_CONFIRMA"
    assert r["checks"]["TO"]["projeto"] == 0.5 and r["checks"]["TO"]["limite"] == 0.6
    assert r["checks"]["USO"]["resultado"] == "ATENDE"
    assert r["prefeitura"] == "NÃO APROVADO" and r["rt"] == ""

def test_nao_atende_nomeado():
    proj = dict(PROJ, projecao=240, altura_m=15)
    r = aplicar(perfil_confirmado(), proj)
    assert r["checks"]["TO"]["resultado"] == "NAO_ATENDE"
    assert r["checks"]["ALTURA"]["resultado"] == "NAO_ATENDE"
    assert r["veredito"] == "NAO_ATENDE_LEI_CONFIRMADA"

def test_conflito_nao_escolhe_sozinho():
    outro = doc(paginas=["Art. 5. A taxa de ocupacao maxima e de 50%."],
                titulo="Lei ficticia B de ensaio")
    regras = extrair_regras(doc()) + extrair_regras(outro)
    conflitos = detectar_conflitos(regras)
    assert [c["campo"] for c in conflitos] == ["to_max"]
    assert conflitos[0]["resolucao"].startswith("USUARIO_RT_CONFIRMA")

def test_confirmacao_exige_quem_data_e_rascunho():
    p = PerfilJurisdicao("Vale Exemplo", "MG").adicionar_rascunhos(extrair_regras(doc()))
    espera_recusa(lambda: p.confirmar("to_max", 0.6, "", "2026-12-27"), "SEM_QUEM_DATA")
    espera_recusa(lambda: p.confirmar("to_max", 0.99, "u", "2026-12-27"), "NAO_ENCONTRADA")

def test_regra_outro_municipio_recusa():
    p = PerfilJurisdicao("Outra Cidade", "SP")
    espera_recusa(lambda: p.adicionar_rascunhos(extrair_regras(doc())),
                  "REGRA_DE_OUTRO_MUNICIPIO_UF")

def test_revogacao_volta_ausencia():
    p = perfil_confirmado(); p.revogar("to_max", "rt_ensaio", "2026-12-27")
    r = aplicar(p, PROJ)
    assert r["checks"]["TO"]["resultado"] == "AUSENCIA_DECLARADA_SEM_VEREDITO"

def test_lavras_exemplo_dentro_da_lei():
    lavras = perfil_lavras()
    r = aplicar(lavras, {"frente": 10, "fundo": 20, "uso": "kitnets",
        "area_construida": 200, "projecao": 100,
        "recuos": {"frontal": 3, "lateral": 1.5, "fundos": 2}, "vagas": 2})
    assert r["checks"]["LOTE_MINIMO"]["resultado"] == "NAO_ATENDE"
    assert r["checks"]["LOTE_MINIMO"]["limite"] == 300
    assert r["checks"]["TO"]["resultado"] == "AUSENCIA_DECLARADA_SEM_VEREDITO"
    ok = aplicar(lavras, {"frente": 10, "fundo": 20, "uso": "residencial_unifamiliar",
        "area_construida": 120, "projecao": 90,
        "recuos": {"frontal": 3, "lateral": 1.5, "fundos": 2}, "vagas": 1})
    assert ok["checks"]["LOTE_MINIMO"]["resultado"] == "ATENDE"

def test_citacao_prancha_e_resumo():
    p = perfil_confirmado()
    c = citacao_para_prancha(p)
    assert c["jurisdicao"] == "Vale Exemplo/MG" and c["ausentes"] == []
    assert p.resumo()["conflitos"] == []

def test_prova_completa():
    r = prova()
    assert r["antes_confirmacao"].startswith("PARCIAL")
    assert r["depois_confirmacao"]["veredito"].startswith("ATENDE")
    assert r["lavras_kitnets_10x20"]["lote"]["resultado"] == "NAO_ATENDE"

if __name__ == "__main__":
    testes = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in testes: t(); print("OK", t.__name__)
    print(f"{len(testes)}/{len(testes)} testes OK")
